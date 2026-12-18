"""Column alignment: steer the electron beam straight down the microscope column.

WHY: a challenge starts with the beam badly off-axis. Only ~4 % of the electrons reach the sample, so the
image is mostly noise, and autofocus, locate and measure cannot work on noise. This has to run first.

WHAT we fix, in order (each one has a meter that says how wrong it is):

    part              knobs                  meter (from readouts)                     goal
    gun               gtX gtY gsX gsY        gunTransmission: share of beam arriving   1.0
    aperture          apX apY                wobble_px: image swing while wobbling     0
    stigmator centre  scX scY                stig_shift_px: image shift on stigmating  0

HOW: each meter follows a known formula, so a few readings are enough to calculate where the best setting is
and jump there, instead of scanning. Every reading costs one write (budget: 180 per run) and wall-clock time
(which lowers the score), so fewer readings is better. Meters need no image, which keeps this cheap.
The formulas were checked against every reading of the scored runs of 2026-12-17 (runs/live-traces):

    gun     T = exp(-((gtX-a)^2 + (gtY-b)^2) / 0.06 - ((gsX-c)^2 + (gsY-d)^2) / 0.10), peak exactly 1
            (17 of 17 rounds; the offline fake uses 0.05 for all four knobs)
    meters  reading = s * distance from the target setting, rounded to 0.1 px; s differs per challenge
            (wobble 21-30 px per knob unit, stig shift 4.5-9; 58 of 58 series fit within the rounding)

Cost on the real microscope: gun 5 writes, aperture and stigmator centre together about 3-4 writes.

The auto procedures (autoSource, autoLens, ...) are LOCKED in scored runs, so they are never used here.
Not done here: stigX/stigY (astigmatism). They have no meter; they need a sharpness search after autofocus.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import least_squares

from microscopy import config, trace
from microscopy.instrument import Instrument
from microscopy.instrument.panel import parse_panel
from microscopy.outage import keep_trying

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


def _frame_time(ro: dict) -> float:
    return float(ro.get("frameTime") or 1.0)


def _log_t(value: float) -> float:
    return math.log(max(value, MIN_TRANSMISSION))


class _Search:
    """Tries knob settings, logs every reading, and remembers the best setting so we can always go back to it."""

    def __init__(self, inst: Instrument, knobs: tuple[str, ...], read: Callable[[dict], float | None],
                 start: tuple[np.ndarray, float], meter: str, highest_wins: bool):
        self.inst, self.knobs, self.read, self.meter = inst, knobs, read, meter
        self.sign = 1.0 if highest_wins else -1.0
        self.best_p, self.best = start
        self.last = self.best_p  # where the knobs are now

    def _set(self, p: np.ndarray) -> None:
        self.inst.set(**{k: float(v) for k, v in zip(self.knobs, p, strict=True)})
        self.last = p

    def probe(self, p: np.ndarray) -> float:
        """Set the knobs to `p` and read the meter there (1 write + 1 read). A missing reading becomes NaN."""
        def set_and_read() -> dict:
            self._set(p)
            return self.inst.readouts()

        value = self.read(keep_trying(set_and_read, f"{self.meter} reading"))
        value = math.nan if value is None else value
        # Every reading goes in the trace: plotting them shows whether the real meter has the shape we assume.
        trace.emit("align", "probe", params={"meter": self.meter, "reading": value,
                                             **dict(zip(self.knobs, map(float, p), strict=True))})
        if self.sign * value > self.sign * self.best:  # never true for NaN
            self.best_p, self.best = p, value
        return value

    def go_to_best(self) -> None:
        """Leave the knobs on the best setting measured. Skips the write if they are already there."""
        if not np.array_equal(self.best_p, self.last):
            keep_trying(lambda: self._set(self.best_p), f"{self.meter} final setting")


def _knobs_at(controls: dict, knobs: tuple[str, ...]) -> np.ndarray | None:
    if any(controls.get(k) is None for k in knobs):
        return None
    return np.array([float(controls[k]) for k in knobs])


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


def gun_peak_offsets(mid_log: float, plus_logs: np.ndarray, step: float, widths: np.ndarray) -> np.ndarray:
    """How far each knob is from the peak, from ONE reading `step` above the current setting per knob.

    log T is a sum of parabolas -(x_i - t_i)^2 / w_i. If the widths w_i are known, one step along knob i
    changes log T by (2 * step * e_i - step^2) / w_i, where e_i = t_i - x_i is the distance to the peak, so
    e_i = (w_i * change / step + step) / 2. Two readings per knob are needed only when w_i is unknown.
    """
    return (widths * (np.asarray(plus_logs) - mid_log) / step + step) / 2.0


def gun_width(left_log: float, mid_log: float, right_log: float, step: float) -> float | None:
    """Width w of log T = -(x - t)^2 / w + const from three readings `step` apart; None if they do not curve down."""
    curvature = left_log - 2.0 * mid_log + right_log
    return None if curvature >= -1e-9 else -2.0 * step * step / curvature


def zero_of_distance_meter(points: np.ndarray, values: np.ndarray) -> np.ndarray | None:
    """Find the (x, y) where a "distance from the target" meter would read zero (linear, 4 or more readings).

    The meter gives a distance but no direction. Like GPS: distances measured from several known points
    pin down one location. With an unknown meter scale s and target (tx, ty):

        m^2 = s^2 * ((x - tx)^2 + (y - ty)^2)  =  a*(x^2 + y^2) + bx*x + by*y + c

    The right-hand side is linear in a, bx, by, c, so least squares solves it from 4 or more points.
    The target is then (-bx / 2a, -by / 2a). Returns None if the readings do not fit that shape.
    Squaring blows up the 0.1 px rounding, so this is only a starting point for `fit_distance_meter`.
    """
    x, y = points[:, 0], points[:, 1]
    design = np.column_stack([x**2 + y**2, x, y, np.ones_like(x)])
    (a, bx, by, _), _, rank, _ = np.linalg.lstsq(design, values**2, rcond=None)
    if rank < 4 or a <= 1e-9:
        return None
    return np.array([-bx / (2 * a), -by / (2 * a)])


def distance_meter_candidates(points: np.ndarray, values: np.ndarray) -> list[np.ndarray]:
    """Every target (x, y) that explains exactly three readings of a distance meter with unknown scale.

    Same equation as `zero_of_distance_meter`, but with 3 readings for its 4 unknowns (a, bx, by, c): they
    lie on a line, and c = (bx^2 + by^2) / 4a (the target really is a point) picks at most two of them.
    """
    x, y = points[:, 0], points[:, 1]
    design = np.column_stack([x**2 + y**2, x, y, np.ones_like(x)])
    if np.linalg.matrix_rank(design) < 3:
        return []
    base = np.linalg.lstsq(design, values**2, rcond=None)[0]
    line = np.linalg.svd(design)[2][-1]  # direction in (a, bx, by, c) that leaves all 3 readings unchanged

    def excess(v: np.ndarray) -> float:  # 4ac - bx^2 - by^2, zero when (a, bx, by, c) is a real point
        return 4 * v[0] * v[3] - v[1] ** 2 - v[2] ** 2

    # excess(base + l * line) is a quadratic in l; get its 3 coefficients from 3 evaluations
    e0, e1, em = excess(base), excess(base + line), excess(base - line)
    out = []
    for root in np.roots([(e1 + em) / 2 - e0, (e1 - em) / 2, e0]):
        if abs(root.imag) < 1e-9:
            a, bx, by, _ = base + root.real * line
            if a > 1e-9:
                out.append(np.array([-bx / (2 * a), -by / (2 * a)]))
    return out


def fit_distance_meter(points: np.ndarray, values: np.ndarray) -> np.ndarray | None:
    """Best target (x, y) for readings m = s * |p - target| (s unknown), or None if they do not fit.

    Fits m itself (not m^2), so the 0.1 px rounding weighs the same on every reading. On the 58 recorded real
    meter series this lands at 0.0-0.2 px after the first jump, where the old m^2 solution landed at up to 1.5 px.
    Three readings give two exact answers: the true target, and a spurious one inside the cluster of probe
    points (58 of 58 real series), so the one farther from the probes wins; the next reading settles it anyway.
    """
    ok = np.isfinite(values)
    points, values = points[ok], values[ok]
    if len(values) < 3:
        return None
    candidates = distance_meter_candidates(points[:3], values[:3])
    if len(values) == 3:
        centre = points.mean(axis=0)
        return max(candidates, key=lambda t: float(np.linalg.norm(t - centre)), default=None)

    def misfit(v: np.ndarray) -> np.ndarray:
        return v[0] * np.hypot(points[:, 0] - v[1], points[:, 1] - v[2]) - values

    starts = [*candidates, points[int(np.argmin(values))]]
    linear = zero_of_distance_meter(points, values)
    if linear is not None:
        starts.append(linear)
    best = None
    for t0 in starts:
        dist = np.hypot(points[:, 0] - t0[0], points[:, 1] - t0[1])
        s0 = max(float(values.max()), 0.1) / max(float(dist.max()), 1e-3)
        fit = least_squares(misfit, [s0, *t0])
        if fit.x[0] > 0 and (best is None or fit.cost < best.cost):
            best = fit
    return None if best is None else best.x[1:]


# ---- the gun --------------------------------------------------------------
def align_gun(inst: Instrument, state: dict | None = None) -> float | None:
    """Maximise the transmitted beam with the 4 gun knobs. Returns the final transmission (None: no meter).

    `state` is inst.state() if the caller already has it (saves a request).
    """
    state = state or keep_trying(inst.state, "reading the knobs")
    start_p, start = _knobs_at(state["controls"], GUN_KNOBS), gun_transmission(state["readouts"])
    if start_p is None or start is None:
        return None
    search = _Search(inst, GUN_KNOBS, _gun_or_zero, (start_p, start), "gun_transmission", highest_wins=True)
    if search.best < config.GUN_GOOD_ENOUGH:
        _gun_jump(search)
    step = config.GUN_STEP
    for round_ in range(config.GUN_MAX_ROUNDS):  # only if the formula did not hold
        if search.best >= config.GUN_GOOD_ENOUGH:
            break
        before = search.best
        _gun_round(search, step)
        trace.emit("align", "gun_round", params={"round": round_, "before": before, "after": search.best},
                   why=f"gun: beam current {before:.0%} -> {search.best:.0%}")
        if search.best - before < config.GUN_MIN_GAIN:
            step /= 2  # no real progress: look closer around the best point
    search.go_to_best()
    return search.best


def _gun_jump(search: _Search) -> None:
    """One step up on each knob, then jump to the peak the known widths give: 5 writes.

    If the jump misses (another microscope, e.g. the offline fake), measure one width per knob pair with two
    more steps down (tilt and shift each share a width on the real microscope and in the fake), and jump again.
    """
    step = config.GUN_STEP
    base = np.clip(search.best_p, -KNOB_LIM + step, KNOB_LIM - step)  # room for a step either way
    mid = _log_t(search.best if np.array_equal(base, search.best_p) else search.probe(base))
    unit = np.eye(len(GUN_KNOBS)) * step
    plus = np.array([_log_t(search.probe(base + unit[i])) for i in range(len(GUN_KNOBS))])

    def jump(widths: np.ndarray, model: str) -> None:
        before = search.best
        offsets = np.clip(gun_peak_offsets(mid, plus, step, widths), -config.GUN_MAX_JUMP, config.GUN_MAX_JUMP)
        search.probe(np.clip(base + offsets, -KNOB_LIM, KNOB_LIM))
        trace.emit("align", "gun_round", params={"round": model, "before": before, "after": search.best},
                   why=f"gun ({model}): beam current {before:.0%} -> {search.best:.0%}")

    jump(np.array([config.GUN_WIDTH_TILT] * 2 + [config.GUN_WIDTH_SHIFT] * 2), "known widths")
    if search.best >= config.GUN_GOOD_ENOUGH:
        return
    tilt, shift = (gun_width(_log_t(search.probe(base - unit[i])), mid, plus[i], step) for i in (0, 2))
    if tilt is not None and shift is not None:
        jump(np.array([tilt, tilt, shift, shift]), "measured widths")


def _gun_round(search: _Search, step: float) -> None:
    """Fallback: probe each knob one step left and right of the best point, then jump to the calculated peak."""
    # Stay one step away from the knob limits so both neighbours can be read.
    base = np.clip(search.best_p, -KNOB_LIM + step, KNOB_LIM - step)
    mid = search.best if np.array_equal(base, search.best_p) else search.probe(base)
    jump = np.zeros(len(GUN_KNOBS))
    for i in range(len(GUN_KNOBS)):
        logs = []
        for side in (-step, step):
            p = base.copy()
            p[i] += side
            logs.append(_log_t(search.probe(p)))
        left, right = logs
        jump[i] = parabola_peak_offset(left, _log_t(mid), right, step)
    # Far-off readings can overshoot, so limit the jump; the next round corrects what is left.
    jump = np.clip(jump, -config.GUN_MAX_JUMP, config.GUN_MAX_JUMP)
    search.probe(np.clip(base + jump, -KNOB_LIM, KNOB_LIM))


# ---- aperture and stigmator centre ----------------------------------------
@dataclass(eq=False)
class _Meter:
    """One distance-like panel meter, its two knobs, and every reading taken so far (the last one is "now")."""

    knobs: tuple[str, str]
    name: str  # key in parse_panel()
    good_enough: float
    points: list[np.ndarray] = field(default_factory=list)
    values: list[float] = field(default_factory=list)
    frozen: bool = False

    def best(self) -> tuple[np.ndarray, float]:
        v = np.array(self.values)
        i = int(np.nanargmin(v)) if np.isfinite(v).any() else 0
        return self.points[i], float(v[i])

    def done(self) -> bool:
        return self.frozen or self.best()[1] <= self.good_enough


def _probe_meters(inst: Instrument, settings: dict[_Meter, np.ndarray], frame_s: float) -> dict:
    """Set the knobs of several meters in ONE write, wait a frame, read them all. Returns those readouts."""
    values = {k: float(v) for m, p in settings.items() for k, v in zip(m.knobs, p, strict=True)}

    def set_and_read() -> dict:
        inst.set(**values)
        return settled_readouts(inst, frame_s)

    ro = keep_trying(set_and_read, "meter reading")
    panel = parse_panel(ro)
    for m, p in settings.items():
        reading = math.nan if panel[m.name] is None else float(panel[m.name])
        m.points.append(np.asarray(p, dtype=float))
        m.values.append(reading)
        trace.emit("align", "probe", params={"meter": m.name, "reading": reading,
                                             **dict(zip(m.knobs, map(float, p), strict=True))})
    return ro


def _align_meters(inst: Instrument, meters: list[_Meter], ro: dict, controls: dict, frame_s: float) -> dict:
    """Drive distance-like panel meters to zero, all of them in the same writes. Returns readouts for the end state.

    `ro` must be settled readouts for the knob settings in `controls`. Each meter gets two probes (one step on
    each knob; with the start reading that is 3 readings for 3 unknowns: target x, y and the meter's scale),
    then jumps to the fitted target, refitting with every reading so far, until it reads good enough.
    A meter that is missing is left untouched; one that never changes is put back where it was.
    """
    panel = parse_panel(ro)
    live = []
    for m in meters:
        p = _knobs_at(controls, m.knobs)
        if p is None or panel[m.name] is None:
            continue
        m.points, m.values = [p], [float(panel[m.name])]
        live.append(m)
    todo = [m for m in live if not m.done()]
    if not todo:
        return ro
    step = config.METER_STEP
    for axis in range(2):
        settings = {}
        for m in todo:
            p = m.points[0].copy()
            p[axis] += step if p[axis] + step <= KNOB_LIM else -step
            settings[m] = p
        ro = _probe_meters(inst, settings, frame_s)
    for m in todo:
        if np.ptp(m.values) == 0:  # more probes would only waste writes
            m.frozen = True
            trace.emit("align", "meter_frozen", params={"meter": m.name, "reading": m.values[0]},
                       why=f"{m.name} stayed at {m.values[0]:.1f} px whatever the knobs did: cannot align with it")
    for round_ in range(config.METER_MAX_JUMPS):
        settings, before = {}, {}
        for m in live:
            if m.done():
                continue
            target = fit_distance_meter(np.array(m.points), np.array(m.values))
            if target is None and len(m.points) == 3:  # rounding left no exact answer: read the other side too
                target = m.points[0] - (m.points[1] - m.points[0])
            if target is not None:
                settings[m], before[m] = np.clip(target, -KNOB_LIM, KNOB_LIM), m.best()[1]
        if not settings:
            break
        ro = _probe_meters(inst, settings, frame_s)
        for m in settings:
            trace.emit("align", "meter_round",
                       params={"meter": m.name, "round": round_, "before": before[m], "after": m.best()[1]},
                       why=f"{m.name}: {before[m]:.1f} -> {m.best()[1]:.1f} px")
    back = {m: m.best()[0] for m in live if not np.array_equal(m.best()[0], m.points[-1])}
    if back:  # leave every meter on its best reading; the readouts we have are for other settings, so re-read
        values = {k: float(v) for m, p in back.items() for k, v in zip(m.knobs, p, strict=True)}
        keep_trying(lambda: inst.set(**values), "meter final setting")
        for m, p in back.items():
            m.points.append(p)
            m.values.append(m.best()[1])
        ro = keep_trying(lambda: settled_readouts(inst, frame_s), "meters at the best setting")
    return ro


# ---- public entry point ---------------------------------------------------
def align_column(inst: Instrument) -> dict:
    """Align gun, aperture and stigmator centre. Returns the panel meters afterwards (also an agent tool).

    The gun goes first: it brings the signal back. A part whose meter is missing is left untouched.
    """
    state = keep_trying(inst.state, "reading the knobs")
    frame_s = _frame_time(state["readouts"])
    align_gun(inst, state)
    # The gun moves no aperture or stigmator-centre knob, so `controls` still holds theirs. One settled read
    # gives both meters (the panel may still show values from before).
    ro = keep_trying(lambda: settled_readouts(inst, frame_s), "panel meters")
    controls = state["controls"]
    meters = [_Meter(APERTURE_KNOBS, "wobble_px", config.WOBBLE_GOOD_ENOUGH_PX),
              _Meter(STIG_CENTRE_KNOBS, "stig_shift_px", config.STIG_SHIFT_GOOD_ENOUGH_PX)]
    ro = _align_meters(inst, meters, ro, controls, frame_s)
    for m in meters:
        # Both meters share writes, which assumes each one reads only its own knobs. If one still misses,
        # align it alone with the other one fixed.
        if m.points and not m.done():
            trace.emit("align", "meter_alone", params={"meter": m.name, "reading": m.best()[1]},
                       why=f"{m.name} still {m.best()[1]:.1f} px: aligning it on its own")
            here = {**controls, **{k: v for o in meters if o.points for k, v in zip(o.knobs, o.points[-1])}}
            ro = _align_meters(inst, [_Meter(m.knobs, m.name, m.good_enough)], ro, here, frame_s)
    meters_now = parse_panel(ro)
    trace.emit("align", "align_column", params=meters_now,
               why=f"column aligned: gun {meters_now['gun_pct']} %, wobble {meters_now['wobble_px']} px, "
                   f"stig shift {meters_now['stig_shift_px']} px")
    return meters_now
