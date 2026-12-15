"""Module 4 - Measure: ONE value in SI units for the challenge's TargetSpec.

Quantities: width, pitch, gap, diameter (m); duty, ratio (dimensionless); height (m, tilt-corrected).
Tolerance is 1-4 % relative. Pixel size from readouts["pixel"] (see imaging/).

Public API:
    solve(inst, briefing) -> Result                 answer {"value": float}. This is what gets submitted.
    measure_feature(img, ro, spec) -> Measurement   one-frame measurement (also an agent tool)
"""

import math

from microscopy import trace
from microscopy.challenges import spec_for
from microscopy.instrument import Instrument
from microscopy.measure.edges import Measurement, measure_feature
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


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Answer: {"value": float in SI}. BASELINE: zoom to a fixed FOV, one frame, threshold-edge runs."""
    spec = spec_for(briefing)
    inst.set(mag=0.127 / FOV_M.get(spec.challenge_id, 40e-6))
    img, ro = inst.acquire()
    m = measure_feature(img, ro, spec)
    value = m.value if math.isfinite(m.value) and m.value > 0 else FALLBACK_VALUE
    res = Result({"value": float(value)}, 0.0,
                 f"threshold-edge baseline: {spec.quantity} from {m.n_samples} samples, spread {m.spread:.2f}",
                 debug={"measurement": m.to_dict()})
    trace.result("measure", res)
    return res
