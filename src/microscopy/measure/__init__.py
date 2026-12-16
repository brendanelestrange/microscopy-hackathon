"""Module 4 - Measure: ONE value in SI units for the challenge's TargetSpec.

Quantities: width, pitch, gap, diameter (m); duty, ratio (dimensionless); height (m, tilt-corrected).
Tolerance is 1-4 % relative. Pixel size from readouts["pixel"] (see imaging/).

Public API:
    solve(inst, briefing) -> Result                 answer {"value": float}. This is what gets submitted.
    measure_feature(img, ro, spec) -> Measurement   one-frame measurement (also an agent tool)
"""

import math

from microscopy import align, config, trace
from microscopy.challenges import spec_for
from microscopy.instrument import Instrument
from microscopy.measure.comb import measure_comb
from microscopy.measure.edges import Measurement, measure_feature
from microscopy.measure.periodic import measure_period
from microscopy.outage import keep_trying
from microscopy.types import Briefing, Result

__all__ = ["FOV_M", "Measurement", "measure_feature", "solve"]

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


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Answer: {"value": float in SI}. MEMS pitch, width and gap use comb.py, lens period and
    grating pitch use periodic.py; the rest is still the BASELINE:
    zoom to a fixed FOV, one frame, threshold-edge runs."""
    spec = spec_for(briefing)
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
    m = measure_feature(img, ro, spec)
    value = m.value if math.isfinite(m.value) and m.value > 0 else FALLBACK_VALUE
    res = Result({"value": float(value)}, 0.0,
                 f"threshold-edge baseline: {spec.quantity} from {m.n_samples} samples, spread {m.spread:.2f}",
                 debug={"measurement": m.to_dict()})
    trace.result("measure", res)
    return res
