"""One-frame measurement at the current view (the agent's measure_feature tool) and the agent's refocus tool.

measure_feature runs the same per-frame function the challenge's solver uses, on the frame it is given: no stage
moves, no zoom. It is only as good as the view the agent has set; solve() chooses the view itself. If that method
finds nothing, it falls back to main's generic run-length edges (generic.py, main's old edges.py, unchanged), as main
did, with details.good = False.
refocus is main's focus + stigmator routine, kept unchanged for the agent (align.autofocus + stig.sweep_stig).
"""

from __future__ import annotations

import math

import numpy as np

from microscopy import align
from microscopy.challenges import TargetSpec
from microscopy.instrument import Instrument
from microscopy.measure import asic, bands, comb, duty, opm, pillar, plausible, spiral
from microscopy.measure import disc as discmod
from microscopy.measure.generic import Measurement
from microscopy.measure.generic import measure_feature as generic_measure_feature
from microscopy.measure.lattice import measure_lattice
from microscopy.measure.stig import sweep_stig
from microscopy.outage import keep_trying


def _px(m: float, pixel: float, lo: float = 4.0) -> float:
    return max(m / pixel, lo)


def _frame_value(cid: str, img: np.ndarray, ro: dict, pixel: float) -> tuple[float, float, int, float, dict]:
    """(value SI, value px, n, spread, details) from the challenge's own frame function; NaN value if it failed."""
    from microscopy import measure as m

    nan = math.nan
    if cid == "um-mems-pitch":
        f = m._mems_pitch_frame(img, pixel)
        if f.get("ok"):
            f = {**f, "motif4_px": f["motif"].get(4, math.inf)}  # a scalar for plausible.check (details keep scalars)
        return (f["P_px"] * pixel, f["P_px"], f.get("n_edges", 0), nan, f) if f.get("ok") else (nan, nan, 0, nan, f)
    if cid == "um-pic-grating-pitch":
        f = m._grating_frame(img, pixel, _px(0.26e-6, pixel, 6.0), _px(3.1e-6, pixel))
        return (f["P1_px"] * pixel, f["P1_px"], f.get("n_edges", 0), nan, f) if f.get("ok") else (nan, nan, 0, nan, f)
    if cid == "um-lens-period":
        lat = measure_lattice(img, _px(0.135e-6, pixel, 5.0), _px(1.4e-6, pixel))
        if lat is None:
            return nan, nan, 0, nan, {"why": "no lattice"}
        a = (lat.a_x + lat.a_y) / 2
        return a * pixel, a, 0, abs(lat.a_x - lat.a_y) / a, {"a_x": lat.a_x, "a_y": lat.a_y, "snr": lat.snr}
    if cid == "um-lens-diameter":
        d = discmod.measure_disc(img)
        if d is None:
            return nan, nan, 0, nan, {"why": "no disc"}
        return 2 * d.r * pixel, 2 * d.r, d.rays, d.rms / d.r, {"rms_px": d.rms, "sigma_px": d.sigma_px}
    if cid == "um-asic-pad":
        f = asic.pad_frame(img, pixel)
        if not f.get("ok"):
            return nan, nan, 0, nan, f
        s = np.asarray(f["sides_px"])
        return f["side_px"] * pixel, f["side_px"], len(s), float(np.std(s) / np.mean(s)), f
    if cid.startswith("um-asic-m"):
        tracks = asic.find_tracks(img)
        if not tracks:
            return nan, nan, 0, nan, {"why": "no tracks"}
        t = min(tracks, key=lambda q: math.hypot(q.cx - 512, q.cy - 384))  # the one the agent centred
        f = asic.track_frame(img, pixel, t.width)
        return (f["W_px"] * pixel, f["W_px"], 1, nan, f) if f.get("ok") else (nan, nan, 0, nan, f)
    if cid in ("um-mems-width", "um-mems-gap"):
        q = cid.removeprefix("um-mems-")
        f = comb.comb_frame(img, pixel, q)
        if not f.get("ok"):
            return nan, nan, 0, nan, f
        v = f["width_px"] if q == "width" else f["gap_px"]
        return v * pixel, v, f["n_fingers"], f["width_spread"] if q == "width" else f["gap_spread"], f
    if cid == "um-pic-grating-duty":
        f = duty.duty_frame(img, pixel)
        return (f["duty"], f["duty"], f["n_fingers"], f["width_spread"], f) if f.get("ok") else (nan, nan, 0, nan, f)
    if cid == "um-pic-cladding":
        f = bands.cladding_frame(img, pixel)
        return (f["ratio"], f["ratio"], 2, nan, f) if f.get("ok") else (nan, nan, 0, nan, f)
    if cid == "um-tilt-height":
        f = bands.sidewall_frame(img, pixel)
        # Readouts carry the tilt under "stage" (instrument and fake alike); live, ro.get("tilt") was always absent and
        # the start tilt was assumed: the 47.5 um reading was taken at tilt 0.9 rad, not 0.502.
        t = ro.get("tilt", (ro.get("stage") or {}).get("tilt"))
        if t is None:
            return nan, nan, 0, nan, {**f, "ok": False, "why": "stage tilt unknown"}
        t = float(t)
        if not f.get("ok") or abs(math.sin(t)) < 0.1:
            return nan, nan, 0, nan, {**f, "tilt": t}
        return f["band_px"] * pixel / math.sin(t), f["band_px"], f["n_bands"], f["spread"], {**f, "tilt": t}
    if cid == "um-pic-spiral-pitch":
        f = spiral.spiral_frame(img, pixel, _px(0.5e-6, pixel), _px(20e-6, pixel))
        return (f["P_px"] * pixel, f["P_px"], f["n_rays"], f["spread"], f) if f.get("ok") else (nan, nan, 0, nan, f)
    if cid == "um-lens-pillar-diameter":
        f = pillar.fold_frame(img, pixel, _px(0.135e-6, pixel, 5.0), _px(1.4e-6, pixel))
        return (f["d_px"] * pixel, f["d_px"], 0, nan, f) if f.get("ok") else (nan, nan, 0, nan, f)
    return nan, nan, 0, nan, {"why": f"no frame method for {cid}"}


def measure_feature(img: np.ndarray, ro: dict, spec: TargetSpec, context: dict | None = None) -> Measurement:
    """One-frame measurement (agent tool) with the challenge's own frame method, at the view the agent set.

    details["good"] says whether the value may be submitted; when it is False, details["reject_reason"] says why
    (plausible.py: orientation, blur, pixels per feature, structure, range). context: what the scripted measure stage
    last returned for this run ({"value", "confidence", "debug"}), when the caller has it; its debug supplies the
    structure this frame must agree with (comb period, lattice P0, spiral P0, the identified ASIC band). None: those
    cross-checks are skipped, except for ASIC tracks, whose identity one zoomed frame cannot show."""
    from microscopy import measure as m

    cid = spec.challenge_id
    pixel = m._pixel(ro)
    a = opm.as_float(img)
    phi = plausible.line_tilt_deg(a, cid)
    if phi is not None and abs(phi) > plausible.MAX_LINE_TILT_DEG:
        return Measurement(value=math.nan, value_px=math.nan, n_samples=0, spread=math.nan, method=cid,
                           details={"good": False, "reject_reason": plausible.not_upright_reason(phi),
                                    "phi_deg": phi})
    value, vpx, n, spread, det = _frame_value(cid, a, ro, pixel)
    if not math.isfinite(value):  # as on main: the generic edges are the agent's last resort, flagged as such
        g = generic_measure_feature(img, ro, spec)
        why = str(det.get("why", ""))
        g.details = {**g.details, "good": False, "dedicated_method_failed": why,
                     "reject_reason": f"{cid} frame method failed ({why}); generic run-length fallback "
                                      f"{'gave no value' if not math.isfinite(g.value) else 'is not a measurement'}"}
        return g
    det = {k: v for k, v in det.items() if isinstance(v, (int, float, str, bool, type(None)))}
    reasons = plausible.check(cid, float(value), float(spread), det, pixel, spec.tolerance, context)
    details = {"good": not reasons, **det}
    if reasons:
        details["reject_reason"] = "; ".join(reasons)
    return Measurement(value=float(value), value_px=float(vpx), n_samples=int(n), spread=float(spread),
                       method=cid, details=details)


STIG_FOV_M = 30e-6


def refocus(inst: Instrument) -> None:
    """Focus and stigmate: wide stigY sweep at STIG_FOV_M (or here, if the view is that large), then refine here.
    Main's routine, unchanged; solve() does not use it (each solver tunes on its own measurement)."""
    mag = float(keep_trying(inst.controls, "reading the view")["mag"])
    small = 0.127 / mag < STIG_FOV_M
    if small:
        keep_trying(lambda: inst.set(mag=0.127 / STIG_FOV_M), "view for stigmating")
    align.autofocus(inst, span=1.6e-4, steps=9, refine=1)
    found = sweep_stig(inst) is not None
    align.autofocus(inst, span=4e-5, steps=5, refine=1)
    if small:
        keep_trying(lambda: inst.set(mag=mag), "back to the measuring view")
        if not found:
            align.autofocus(inst, span=4e-5, steps=5, refine=1)
            sweep_stig(inst)
            align.autofocus(inst, span=1e-5, steps=3, refine=0)
        elif align.autofocus(inst, span=2e-5, steps=5, refine=1):
            align.autostig(inst, span=0.1)
            align.autofocus(inst, span=1e-5, steps=3, refine=0)
