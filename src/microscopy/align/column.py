"""Column alignment: steer the electron beam straight down the microscope column.

WHY: a challenge starts with the beam badly off-axis. Only ~4 % of the electrons reach the sample, so the
image is mostly noise, and autofocus, locate and measure cannot work on noise. This has to run first.

WHAT we fix, in order (each one has a meter that says how wrong it is):

    part              knobs                  meter (from readouts)                     goal
    gun               gtX gtY gsX gsY        gunTransmission: share of beam arriving   1.0
    aperture          apX apY                wobble_px: image swing while wobbling     0
    stigmator centre  scX scY                stig_shift_px: image shift on stigmating  0

HOW: each meter follows a simple curve, so a few readings are enough to calculate where the best setting is
and jump there, instead of scanning. Every reading costs one write (budget: 180 per run) and wall-clock time
(which lowers the score), so fewer readings is better. Meters need no image, which keeps this cheap.

The auto procedures (autoSource, autoLens, ...) are LOCKED in scored runs, so they are never used here.
Not done here: stigX/stigY (astigmatism). They have no meter; they need a sharpness search after autofocus.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np

from microscopy import config, trace
from microscopy.instrument import Instrument
from microscopy.instrument.panel import parse_panel

GUN_KNOBS = ("gtX", "gtY", "gsX", "gsY")  # source tilt x/y, source shift x/y
APERTURE_KNOBS = ("apX", "apY")
STIG_CENTRE_KNOBS = ("scX", "scY")

KNOB_LIM = 1.0  # all these knobs run from -1 to 1 (no physical unit)
MIN_TRANSMISSION = 1e-6  # floor so that log() never sees zero


# ---- reading the meters ---------------------------------------------------
def gun_transmission(ro: dict) -> float | None:
    """Share of the beam that arrives, 0 to 1. None if this session does not report it."""
    if ro.get("gunTransmission") is not None:
        return float(ro["gunTransmission"])
    pct = parse_panel(ro)["gun_pct"]  # fallback: the same number, but rounded to whole percent
    return None if pct is None else pct / 100.0


def _gun_or_zero(ro: dict) -> float:
    """Same, but a missing reading counts as "no beam", so the maths never sees a NaN."""
    return gun_transmission(ro) or 0.0


def settled_readouts(inst: Instrument, frame_time_s: float) -> dict:
    """Readouts after one full frame of instrument time.

    WHY: the panel texts (wobble, stig shift) are not recomputed when a knob changes. In the sandbox they stayed
    at one value for 9 different settings and changed only after the microscope's clock had moved on. The clock
    only moves when we wait. A wait is free (not a write) and returns the readouts, so this costs one request,
    like a plain read. gunTransmission updates at once and does not need it.
    """
    out = inst.wait(frame_time_s + config.PANEL_SETTLE_MARGIN_S)
    return out["readouts"] if "readouts" in out else inst.readouts()


def _server_busy(e: Exception) -> bool:
    """True for "try again later" errors (429 rate limit, 503 busy). Anything else is a real problem."""
    return getattr(e, "status", None) in (429, 503)


class _Search:
    """Tries knob settings, logs every reading, and remembers the best setting so we can always go back to it."""

    def __init__(self, inst: Instrument, knobs: tuple[str, ...], read: Callable[[dict], float | None],
                 start: tuple[np.ndarray, float], meter: str, highest_wins: bool, settle_s: float | None = None):
        self.inst, self.knobs, self.read, self.meter = inst, knobs, read, meter
        self.settle_s = settle_s  # frame time to wait before reading; None = this meter updates at once
        self.sign = 1.0 if highest_wins else -1.0
        self.best_p, self.best = start
        self.last: np.ndarray | None = self.best_p  # where the knobs are now; None = a write failed, so unknown

    def _set(self, p: np.ndarray) -> None:
        self.last = None
        self.inst.set(**{k: float(v) for k, v in zip(self.knobs, p, strict=True)})
        self.last = p

    def probe(self, p: np.ndarray) -> float:
        """Set the knobs to `p` and read the meter there (1 write + 1 read). A missing reading becomes NaN."""
        self._set(p)
        ro = self.inst.readouts() if self.settle_s is None else settled_readouts(self.inst, self.settle_s)
        value = self.read(ro)
        value = math.nan if value is None else value
        # Every reading goes in the trace: plotting them shows whether the real meter has the shape we assume.
        trace.emit("align", "probe", params={"meter": self.meter, "reading": value,
                                             **dict(zip(self.knobs, map(float, p), strict=True))})
        if self.sign * value > self.sign * self.best:  # never true for NaN
            self.best_p, self.best = p, value
        return value

    def go_to_best(self) -> None:
        """Leave the knobs on the best setting measured. Skips the write if they are already there."""
        if self.last is None or not np.array_equal(self.best_p, self.last):
            self._set(self.best_p)

    def recover(self, e: Exception) -> None:
        """After an outage: go back to the best setting, ready for another round. Re-raises other errors.

        The client has already retried 5 times by now. If the server is still down, go_to_best() raises too and
        the stage ends, as it did before.
        """
        if not _server_busy(e):
            raise e
        self.go_to_best()
        trace.emit("align", "outage", params={"meter": self.meter, "best": self.best},
                   why=f"{self.meter}: server was busy; back on the best setting, trying again")


def _start(inst: Instrument, knobs: tuple[str, ...], read: Callable[[dict], float | None]
           ) -> tuple[np.ndarray, float] | None:
    """Current knob positions and meter value (one request), or None if either is unavailable."""
    state = inst.state()
    value = read(state["readouts"])
    if value is None or any(state["controls"].get(k) is None for k in knobs):
        return None
    return np.array([float(state["controls"][k]) for k in knobs]), value


# ---- the maths (no microscope needed, so easy to test) --------------------
def parabola_peak_offset(left: float, mid: float, right: float, step: float) -> float:
    """How far from `mid` the peak is, given three values spaced `step` apart.

    Three points define one parabola, and its top has a closed formula. If the points do not curve downwards
    there is no peak between them, so just step towards the higher side.
    """
    curvature = left - 2.0 * mid + right
    if curvature >= -1e-9:
        return 0.0 if left == right else math.copysign(step, right - left)
    return step * (left - right) / (2.0 * curvature)


def zero_of_distance_meter(points: np.ndarray, values: np.ndarray) -> np.ndarray | None:
    """Find the (x, y) where a "distance from the target" meter would read zero.

    The meter gives a distance but no direction. Like GPS: distances measured from several known points
    pin down one location. With an unknown meter scale s and target (tx, ty):

        m^2 = s^2 * ((x - tx)^2 + (y - ty)^2)  =  a*(x^2 + y^2) + bx*x + by*y + c

    The right-hand side is linear in a, bx, by, c, so least squares solves it from 4 or more points.
    The target is then (-bx / 2a, -by / 2a). Returns None if the readings do not fit that shape.
    """
    x, y = points[:, 0], points[:, 1]
    design = np.column_stack([x**2 + y**2, x, y, np.ones_like(x)])
    (a, bx, by, _), _, rank, _ = np.linalg.lstsq(design, values**2, rcond=None)
    if rank < 4 or a <= 1e-9:
        return None
    return np.array([-bx / (2 * a), -by / (2 * a)])


# ---- aligning one part ----------------------------------------------------
def align_gun(inst: Instrument) -> float | None:
    """Maximise the transmitted beam with the 4 gun knobs. Returns the final transmission (None: no meter).

    Transmission falls off like a bell curve around the best setting. The log of a bell curve is a parabola,
    so for each knob we read one step left and one step right, then calculate the top. All four knobs are
    probed around the same point and then moved together: 9 writes per round.
    """
    start = _start(inst, GUN_KNOBS, gun_transmission)
    if start is None:
        return None
    search = _Search(inst, GUN_KNOBS, _gun_or_zero, start, "gun_transmission", highest_wins=True)
    step = config.GUN_STEP
    for round_ in range(config.GUN_MAX_ROUNDS):
        if search.best >= config.GUN_GOOD_ENOUGH:
            break
        before = search.best
        try:
            _gun_round(search, step)
        except Exception as e:  # noqa: BLE001 - recover() re-raises everything except a busy server
            search.recover(e)
            continue
        trace.emit("align", "gun_round", params={"round": round_, "before": before, "after": search.best},
                   why=f"gun: beam current {before:.0%} -> {search.best:.0%}")
        if search.best - before < config.GUN_MIN_GAIN:
            step /= 2  # no real progress: look closer around the best point
    search.go_to_best()
    return search.best


def _gun_round(search: _Search, step: float) -> None:
    """Probe each knob one step left and right of the best point, then jump to the calculated peak."""
    # Stay one step away from the knob limits so both neighbours can be read.
    base = np.clip(search.best_p, -KNOB_LIM + step, KNOB_LIM - step)
    mid = search.best if np.array_equal(base, search.best_p) else search.probe(base)
    jump = np.zeros(len(GUN_KNOBS))
    for i in range(len(GUN_KNOBS)):
        logs = []
        for side in (-step, step):
            p = base.copy()
            p[i] += side
            logs.append(math.log(max(search.probe(p), MIN_TRANSMISSION)))
        left, right = logs
        jump[i] = parabola_peak_offset(left, math.log(max(mid, MIN_TRANSMISSION)), right, step)
    # Far-off readings can overshoot, so limit the jump; the next round corrects what is left.
    jump = np.clip(jump, -config.GUN_MAX_JUMP, config.GUN_MAX_JUMP)
    search.probe(np.clip(base + jump, -KNOB_LIM, KNOB_LIM))


def align_to_zero(inst: Instrument, knobs: tuple[str, str], meter: str, good_enough: float) -> float | None:
    """Drive a distance-like panel meter to zero with two knobs. Returns the final reading (None: no meter).

    Used for both the aperture and the stigmator centre: same maths, different knobs and meter.
    Cost: 4 writes per round, normally 1 or 2 rounds.
    """
    def read(ro: dict) -> float | None:
        return parse_panel(ro)[meter]

    start = _start(inst, knobs, read)
    if start is None:
        return None
    # The meter may still show an old value, so read it again once it has settled.
    frame_s = float(inst.readouts().get("frameTime") or 1.0)
    fresh = read(settled_readouts(inst, frame_s))
    if fresh is not None:
        start = (start[0], fresh)
    search = _Search(inst, knobs, read, start, meter, highest_wins=False, settle_s=frame_s)
    step = config.METER_STEP
    for round_ in range(config.METER_MAX_ROUNDS):
        if search.best <= good_enough:
            break
        before = search.best
        try:
            responds = _zero_round(search, step)
        except Exception as e:  # noqa: BLE001 - recover() re-raises everything except a busy server
            search.recover(e)
            continue
        trace.emit("align", "meter_round",
                   params={"meter": meter, "round": round_, "before": before, "after": search.best},
                   why=f"{meter}: {before:.1f} -> {search.best:.1f} px")
        if not responds:  # more rounds would only waste writes
            trace.emit("align", "meter_frozen", params={"meter": meter, "reading": before},
                       why=f"{meter} stayed at {before:.1f} px whatever the knobs did: cannot align with it")
            break
        step /= 2  # closer to the target now, so probe closer together
    search.go_to_best()
    return search.best


def _zero_round(search: _Search, step: float) -> bool:
    """Read 4 points around the best one, then jump to where the meter should be zero.

    Returns False if all 4 readings are the same: the meter does not respond to the knobs.
    """
    here_p, here = search.best_p, search.best
    base = np.clip(here_p, -KNOB_LIM + step, KNOB_LIM - step)
    # 4 unknowns need 4 readings: here, right, left and up.
    points = [base + np.array(d) for d in ((0.0, 0.0), (step, 0.0), (-step, 0.0), (0.0, step))]
    values = np.array([here if np.array_equal(p, here_p) else search.probe(p) for p in points])
    if not np.isfinite(values).all():
        return True
    if np.ptp(values) == 0:
        return False
    target = zero_of_distance_meter(np.array(points), values)
    if target is not None:
        search.probe(np.clip(target, -KNOB_LIM, KNOB_LIM))
    return True


# ---- public entry point ---------------------------------------------------
def align_column(inst: Instrument) -> dict:
    """Align gun, aperture and stigmator centre. Returns the panel meters afterwards (also an agent tool).

    The gun goes first: it brings the signal back. A part whose meter is missing is left untouched.
    """
    align_gun(inst)
    align_to_zero(inst, APERTURE_KNOBS, "wobble_px", config.WOBBLE_GOOD_ENOUGH_PX)
    align_to_zero(inst, STIG_CENTRE_KNOBS, "stig_shift_px", config.STIG_SHIFT_GOOD_ENOUGH_PX)
    frame_s = inst.readouts().get("frameTime")
    meters = parse_panel(settled_readouts(inst, float(frame_s or 1.0)))
    trace.emit("align", "align_column", params=meters,
               why=f"column aligned: gun {meters['gun_pct']} %, wobble {meters['wobble_px']} px, "
                   f"stig shift {meters['stig_shift_px']} px")
    return meters
