"""Module 4 - Measure: ONE value in SI units for the challenge's TargetSpec.

Quantities: width, pitch, gap, diameter (m); duty, ratio (dimensionless); height (m, tilt-corrected).
Tolerance is 1-4 % relative. Pixel size from readouts["pixel"] (see imaging/).

Public API:
    solve(inst, briefing) -> Result                 answer {"value": float}. This is what gets submitted.
    measure_feature(img, ro, spec) -> Measurement   one-frame measurement (also an agent tool)
"""

import math

import numpy as np

from microscopy import align, config, trace
from microscopy.challenges import TargetSpec, spec_for
from microscopy.imaging import stage_for_pixel
from microscopy.instrument import Instrument
from microscopy.measure.comb import measure_comb
from microscopy.measure.disc import measure_lens, measure_pillars
from microscopy.measure.edges import Measurement
from microscopy.measure.edges import measure_feature as generic_measure_feature
from microscopy.measure.exposure import unclipped_frame
from microscopy.measure.grating import measure_duty
from microscopy.measure.pad import measure_pad
from microscopy.measure.periodic import measure_period
from microscopy.measure.stig import sweep_stig
from microscopy.measure.tracks import band_column, find_window, measure_tracks, tracks_across
from microscopy.outage import keep_trying
from microscopy.types import Briefing, Result

__all__ = ["FOV_M", "Measurement", "measure_feature", "refocus", "solve"]

# Field of view to measure in, per challenge (guess from the briefs; the owner should tune on fixtures).
FOV_M = {
    "um-mems-width": 40e-6, "um-mems-pitch": 60e-6, "um-mems-gap": 40e-6, "um-tilt-height": 60e-6,
    "um-pic-grating-pitch": 10e-6, "um-pic-grating-duty": 10e-6, "um-pic-spiral-pitch": 40e-6,
    "um-pic-cladding": 15e-6, "um-asic-pad": 150e-6, "um-asic-m1-width": 30e-6, "um-asic-m2-width": 30e-6,
    "um-asic-m3-width": 30e-6, "um-asic-m4-width": 30e-6, "um-lens-diameter": 150e-6, "um-lens-period": 8e-6,
    "um-lens-pillar-diameter": 8e-6,
}
FALLBACK_VALUE = 1e-6  # submitted if nothing is found: a valid but almost surely wrong answer


COMB_FOV_M = {"pitch": 60e-6, "width": 30e-6, "gap": 30e-6}  # pitch needs several fingers, width and gap fine pixels


def _focus_beside(inst: Instrument) -> None:
    """Focus and stigmate on a neighbouring part of the comb, then come back to the untouched spot.

    Live, fingers looked up to 25 % wider after many images of the same spot. On fresh spots the first image was good.
    """
    y = keep_trying(inst.controls, "reading the stage").get("stageY")
    if y is None:  # can't promise to come back, so focus right here
        align.autofocus(inst, span=8e-5, steps=5, refine=1)
        return
    keep_trying(lambda: inst.set(stageY=y + config.COMB_FOCUS_OFFSET_M), "moving beside the target")
    if align.autofocus(inst, span=8e-5, steps=5, refine=1):
        align.autostig(inst)
        align.autofocus(inst, span=2e-5, steps=3, refine=0)
    keep_trying(lambda: inst.set(stageY=y), "moving back to the target")


def _solve_comb(inst: Instrument, quantity: str) -> Result | None:
    """MEMS pitch, width, gap: turn the scan so the fingers stand upright, then measure their edges."""
    keep_trying(lambda: inst.set(srot=math.pi / 2, mag=0.127 / COMB_FOV_M[quantity]), "view for measuring")
    if quantity != "pitch":  # spacing survives blur, edge positions don't
        _focus_beside(inst)
    img, ro = keep_trying(inst.acquire, "measuring image")
    value, spread, n = measure_comb(img, float(ro["pixel"]), quantity)
    if not math.isfinite(value):
        return None
    # Only the agreement inside one image: it cannot see a wrong focus or a wrong idea of where an edge is.
    confidence = (0.9 if quantity == "pitch" else 0.6) if spread < 0.005 else 0.3
    return Result({"value": value}, confidence, f"comb {quantity} from finger edges: {n} strips agree to {spread:.2%}",
                  debug={"spread": spread, "strips": n})


PERIOD_FOV_M = {"um-lens-period": 15e-6, "um-pic-grating-pitch": 15e-6}  # 15 to 30 rows in view, 15 nm pixels


def _solve_period(inst: Instrument, challenge_id: str) -> Result | None:
    """Lens pillar rows and grating teeth. Both already stand upright, so no scan rotation.

    Focus again first: locate focuses on a 120 um view and ends up to 110 um off, which blurs these patterns away.
    Focusing on the spot is fine here, because blur and beam marks do not change a spacing.
    """
    keep_trying(lambda: inst.set(mag=0.127 / PERIOD_FOV_M[challenge_id]), "view for measuring")
    if align.autofocus(inst, span=1.6e-4, steps=9, refine=1):
        align.autostig(inst)
        align.autofocus(inst, span=2e-5, steps=3, refine=0)
    img, ro = keep_trying(inst.acquire, "measuring image")
    value, spread, n = measure_period(img, float(ro["pixel"]))
    if not math.isfinite(value):
        return None
    return Result({"value": value}, 0.9 if spread < 0.002 else 0.4,
                  f"spacing of the repeating pattern: {n} strips agree to {spread:.2%}", debug={"spread": spread, "strips": n})


# Stigmate at a 30 um view before zooming in. Live, seed 4: the start stigY was 0.3 off. At an 8 um view that blurs
# fine detail away completely (grating duty: no teeth at any focus), so searches there see nothing. At 30 um a wide
# sweep read as two line foci (measure/stig.py) gives 0.28-0.30 on the grating and the pillar lattice (sandbox
# autoStig: 0.285). The hill-climbing align.autostig locked onto one line focus instead (pillars -0.01, M2 -0.16,
# M4 0.68), so it is only used for the last +-0.1 at the measuring view, once focus is close.
STIG_FOV_M = 30e-6
PILLARS_ENOUGH = 20  # fewer clean pillars than this at full resolution: try the frame binned 2x2


def refocus(inst: Instrument) -> None:
    """Focus and stigmate: wide stigY sweep at STIG_FOV_M (or here, if the view is that large), then refine here.
    Locate focuses on a 120 um view and can end up ~100 um off (entry 9 of docs/LANGA_LOG.md)."""
    mag = float(keep_trying(inst.controls, "reading the view")["mag"])
    small = 0.127 / mag < STIG_FOV_M
    if small:
        keep_trying(lambda: inst.set(mag=0.127 / STIG_FOV_M), "view for stigmating")
    align.autofocus(inst, span=1.6e-4, steps=9, refine=1)
    found = sweep_stig(inst) is not None
    align.autofocus(inst, span=4e-5, steps=5, refine=1)
    if small:
        keep_trying(lambda: inst.set(mag=mag), "back to the measuring view")
        if not found:  # coarse tracks (M4) look the same at every stig at 30 um: sweep where the blur shows
            align.autofocus(inst, span=4e-5, steps=5, refine=1)
            sweep_stig(inst)
            align.autofocus(inst, span=1e-5, steps=3, refine=0)
        elif align.autofocus(inst, span=2e-5, steps=5, refine=1):
            align.autostig(inst, span=0.1)
            align.autofocus(inst, span=1e-5, steps=3, refine=0)


# Views chosen on live sandbox frames (seed 3, scripts/collect_closeups.py):
# pad: ~82 um with its frame, so 150 um keeps it whole top to bottom (768 rows x 146 nm = 112 um);
# lens: 311 um (seed 3) and 377 um (seed 4), so 600 um (450 um tall) leaves floor all round; pillars: 254 nm at a 4 um view, 256 nm at 8 um, 261 nm at 15 um,
# so 5 um (5 nm pixels, ~30 pillars); duty: 0.529 at 4 um, 0.524 at 8 um, 0.518 at 15 um, so 8 um (~9 teeth).
SHAPE_FOV_M = {"um-asic-pad": 150e-6, "um-lens-diameter": 600e-6, "um-lens-pillar-diameter": 5e-6,
               "um-pic-grating-duty": 8e-6}


def _solve_pad(inst: Instrument) -> Result | None:
    """Pad side across the scan, then down it (scan turned 90 degrees): two independent edges pairs of a square."""
    sides = []
    for srot in (0.0, math.pi / 2):
        keep_trying(lambda srot=srot: inst.set(srot=srot, mag=0.127 / SHAPE_FOV_M["um-asic-pad"]), "view for measuring")
        img, ro = unclipped_frame(inst)
        v, det = measure_pad(img, float(ro["pixel"]))
        trace.emit("measure", "pad_side", params={"srot": srot, "value": v, **det})
        if math.isfinite(v):
            sides.append(v)
    keep_trying(lambda: inst.set(srot=0.0), "undoing the scan rotation")
    if not sides:
        return None
    value = float(np.mean(sides))
    agree = abs(sides[0] - sides[-1]) / value if len(sides) == 2 else 1.0
    confidence = 0.8 if agree < 0.005 else (0.5 if agree < 0.015 else 0.2)
    return Result({"value": value}, confidence,
                  f"pad side to the outer edge of the buried metal frame; {len(sides)} directions agree to {agree:.2%}",
                  debug={"sides": sides})


def frame_measure(challenge_id: str, img: np.ndarray, pixel: float) -> tuple[float, dict, str, bool] | None:
    """The challenge's own one-frame method: (value, details, why, good), or None if it has none.

    Shared by solve() and the agent's measure_feature tool, so both read a frame the same way."""
    if challenge_id == "um-asic-pad":
        value, det = measure_pad(img, pixel)
        return value, det, "pad side to the outer edge of the buried metal frame", all(det.get("frame_found", []))
    if challenge_id == "um-lens-diameter":
        value, det = measure_lens(img, pixel)
        return (value, det, (f"circle through {det.get('rays_kept', 0)} edge points, off the circle by "
                f"{det.get('rms_rel', 1.0):.2%}"), det.get("rms_rel", 1.0) < 0.003)
    if challenge_id == "um-lens-pillar-diameter":
        value, det = measure_pillars(img, pixel)
        if det.get("pillars", 0) < PILLARS_ENOUGH:  # live seed 4, 5 um view: 8 clean at full res, 39 binned 2x2
            h, w = (np.asarray(img).shape[0] // 2) * 2, (np.asarray(img).shape[1] // 2) * 2
            binned = np.asarray(img, dtype=np.float64)[:h, :w].reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3))
            v2, d2 = measure_pillars(binned, 2 * pixel)
            if d2.get("pillars", 0) > det.get("pillars", 0):
                value, det = v2, {**d2, "binned": 2}
        return (value, det, (f"median of {det.get('pillars', 0)} pillars (outer edge of the bright rim), spread "
                f"{det.get('spread', 1.0):.1%}"), det.get("spread", 1.0) < 0.03)
    if challenge_id == "um-pic-grating-duty":
        value, det = measure_duty(img, pixel)
        return (value, det, (f"tooth width / pitch from the steep walls of {det.get('teeth', 0)} teeth, spread "
                f"{det.get('spread', 1.0):.1%}"), det.get("spread", 1.0) < 0.02)
    if challenge_id in TRACK_BAND:
        value, det = measure_tracks(img, pixel)
        return (value, det, (f"median width of {det.get('tracks', 0)} grainy metal tracks (tracks must run up and down "
                f"the frame), spread {det.get('spread', 1.0):.1%}"), det.get("spread", 1.0) < 0.03)
    return None


def measure_feature(img: np.ndarray, ro: dict, spec: TargetSpec) -> Measurement:
    """One-frame measurement (agent tool): the challenge's own method if it has one, else the generic edges."""
    got = frame_measure(spec.challenge_id, img, float(ro["pixel"]))
    if got is None:
        return generic_measure_feature(img, ro, spec)
    value, det, why, good = got
    if not math.isfinite(value):  # same order as solve(): the generic edges are the last resort
        m = generic_measure_feature(img, ro, spec)
        m.details = {**m.details, "dedicated_method_failed": det.get("why", why)}
        return m
    return Measurement(value=float(value), value_px=float(value) if spec.quantity in ("duty", "ratio") else float(value) / float(ro["pixel"]), n_samples=int(
        det.get("pillars", det.get("teeth", det.get("tracks", det.get("rays_kept", 1))))),
        spread=float(det.get("spread", det.get("rms_rel", math.nan))), method=spec.challenge_id,
        details={"why": why, "good": bool(good), **det})


def _solve_shape(inst: Instrument, challenge_id: str) -> Result | None:
    """Lens diameter, pillar diameter, grating duty: one view, (re)focus for the small ones, one frame."""
    keep_trying(lambda: inst.set(srot=0.0, mag=0.127 / SHAPE_FOV_M[challenge_id]), "view for measuring")
    if challenge_id != "um-lens-diameter":  # at 600 um the depth of field is far larger than locate's focus error
        refocus(inst)
    img, ro = unclipped_frame(inst)
    value, det, why, good = frame_measure(challenge_id, img, float(ro["pixel"]))
    trace.emit("measure", "shape", params={"challenge": challenge_id, "value": value, **det})
    if not math.isfinite(value):
        return None
    # Agreement inside one frame cannot see a wrong edge definition, so confidence stays moderate.
    return Result({"value": float(value)}, 0.7 if good else 0.3, why, debug=det)


TRACK_BAND = {"um-asic-m1-width": 1, "um-asic-m2-width": 2, "um-asic-m3-width": 3, "um-asic-m4-width": 4}
WINDOW_FOV_M = 400e-6  # live window ~195 um: whole from anywhere inside it
TRACK_FOV_M = 15e-6  # live seed 4 M2: 279.2 nm at 30 um, 279.9 nm at 15 um; 8 um views charged and broke up


def _solve_tracks(inst: Instrument, challenge_id: str) -> Result | None:
    """M1..M4: find band N in the whole window, go to its middle, turn the tracks upright, focus, measure."""
    band = TRACK_BAND[challenge_id]
    keep_trying(lambda: inst.set(srot=0.0, rot=0.0, tilt=0.0, mag=0.127 / WINDOW_FOV_M), "view of the whole window")
    img, ro = keep_trying(inst.acquire, "window frame")
    window = find_window(img, float(ro["pixel"]))
    moved = window is not None
    if moved:
        x, y = stage_for_pixel(band_column(window, band), 383.5, ro)
        keep_trying(lambda: inst.set(stageX=float(x), stageY=float(y)), "moving to the band")
    trace.emit("measure", "band", params={"band": band, "window_px": window, "moved": moved},
               why=f"band {band} of the window found in a 400 um view" if moved else "window not found: staying where locate left us")
    keep_trying(lambda: inst.set(mag=0.127 / TRACK_FOV_M), "view for measuring")
    img, ro = keep_trying(inst.acquire, "track direction")
    across = tracks_across(img, float(ro["pixel"]))
    if across:  # scan lines must cross the tracks: streaks run along scan lines, and autofocus needs upright edges
        keep_trying(lambda: inst.set(srot=math.pi / 2), "turning the tracks upright")
    refocus(inst)
    img, ro = unclipped_frame(inst)
    if across:
        keep_trying(lambda: inst.set(srot=0.0), "undoing the scan rotation")
    value, det = measure_tracks(img, float(ro["pixel"]))
    trace.emit("measure", "tracks", params={"value": value, "across": across, **det})
    if not math.isfinite(value):
        return None
    good = moved and det.get("spread", 1.0) < 0.03
    return Result({"value": float(value)}, 0.6 if good else 0.25,
                  f"band {band}: median width of {det.get('tracks', 0)} grainy metal tracks between smooth dielectric, "
                  f"spread {det.get('spread', 1.0):.1%}" + ("" if moved else "; band not confirmed"), debug=det)


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Answer: {"value": float in SI}. MEMS pitch, width and gap use comb.py, lens period and
    grating pitch use periodic.py, the pad pad.py, lens and pillar diameters disc.py, grating duty grating.py;
    the rest is still the BASELINE: zoom to a fixed FOV, one frame, threshold-edge runs."""
    spec = spec_for(briefing)
    if spec.challenge_id in TRACK_BAND:
        res = _solve_tracks(inst, spec.challenge_id)
        if res is not None:
            trace.result("measure", res)
            return res
    if spec.challenge_id in SHAPE_FOV_M:
        res = _solve_pad(inst) if spec.challenge_id == "um-asic-pad" else _solve_shape(inst, spec.challenge_id)
        if res is not None:
            trace.result("measure", res)
            return res
    if spec.specimen == "soimems" and spec.quantity in COMB_FOV_M:
        res = _solve_comb(inst, spec.quantity)
        if res is not None:
            trace.result("measure", res)
            return res
        keep_trying(lambda: inst.set(srot=0.0), "undoing the scan rotation")  # the baseline expects an unrotated view
    if spec.challenge_id in PERIOD_FOV_M:
        res = _solve_period(inst, spec.challenge_id)
        if res is not None:
            trace.result("measure", res)
            return res
    inst.set(mag=0.127 / FOV_M.get(spec.challenge_id, 40e-6))
    img, ro = inst.acquire()
    m = generic_measure_feature(img, ro, spec)  # the dedicated methods already had their turn above
    value = m.value if math.isfinite(m.value) and m.value > 0 else FALLBACK_VALUE
    res = Result({"value": float(value)}, 0.0,
                 f"threshold-edge baseline: {spec.quantity} from {m.n_samples} samples, spread {m.spread:.2f}",
                 debug={"measurement": m.to_dict()})
    trace.result("measure", res)
    return res
