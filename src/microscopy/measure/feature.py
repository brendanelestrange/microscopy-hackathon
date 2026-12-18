"""One-frame measurement at the current view (the agent's measure_feature tool) and the agent's refocus tool.

measure_feature runs the same per-frame function the challenge's solver uses, on the frame it is given: no stage
moves, no zoom. It is only as good as the view the agent has set; solve() chooses the view itself. If that method
finds nothing, it falls back to main's generic run-length edges (generic.py, main's old edges.py, unchanged), as main
did, with details.good = False.
refocus (focus + stigmator, at most 30 writes) lives in refocus.py; re-exported here for measure.feature.refocus.
"""

from __future__ import annotations

import math

import numpy as np

from microscopy.challenges import TargetSpec
from microscopy.measure import asic, bands, comb, duty, opm, pillar, spiral
from microscopy.measure import disc as discmod
from microscopy.measure.generic import Measurement
from microscopy.measure.generic import measure_feature as generic_measure_feature
from microscopy.measure.lattice import measure_lattice


def _px(m: float, pixel: float, lo: float = 4.0) -> float:
    return max(m / pixel, lo)


def _frame_value(cid: str, img: np.ndarray, ro: dict, pixel: float) -> tuple[float, float, int, float, dict]:
    """(value SI, value px, n, spread, details) from the challenge's own frame function; NaN value if it failed."""
    from microscopy import measure as m

    nan = math.nan
    if cid == "um-mems-pitch":
        f = m._mems_pitch_frame(img, pixel)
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
        t = float(ro.get("tilt", bands.START_TILT))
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

    context: what the scripted measure stage last returned for this run ({"value", "confidence", "debug"}), when the
    caller has it. Used only to cross-check this frame's reading; None means no cross-check."""
    from microscopy import measure as m

    pixel = m._pixel(ro)
    value, vpx, n, spread, det = _frame_value(spec.challenge_id, opm.as_float(img), ro, pixel)
    if not math.isfinite(value):  # as on main: the generic edges are the agent's last resort, flagged as such
        g = generic_measure_feature(img, ro, spec)
        g.details = {**g.details, "good": False, "dedicated_method_failed": str(det.get("why", ""))}
        return g
    det = {k: v for k, v in det.items() if isinstance(v, (int, float, str, bool, type(None)))}
    good = math.isfinite(value) and (not math.isfinite(spread) or spread <= spec.tolerance)
    return Measurement(value=float(value), value_px=float(vpx), n_samples=int(n), spread=float(spread),
                       method=spec.challenge_id, details={"good": bool(good), **det})


from microscopy.measure.refocus import STIG_FOV_M, refocus  # noqa: F401  (agent tool, lives in refocus.py)
