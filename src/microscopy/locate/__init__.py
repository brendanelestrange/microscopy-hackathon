"""Module 3 - Locate: find the challenge's target and centre it.

Every challenge says "the target may be outside the initial field". Read the TargetSpec
(microscopy.challenges.spec_for) to know what to look for.

Public API:
    solve(inst, briefing) -> Result          answer {"x": m, "y": m} = stage position that centres the target.
                                             Leaves the stage THERE so measure can image it.
    find_candidates(img, ro, spec, k) -> [Candidate]   detector on one frame (also an agent tool)
Pixel -> stage at srot=0, rot=0, tilt=0: dX = -(u-512)*pixel, dY = -(v-384)*pixel (docs/COMPETITION.md).
"""

from microscopy import trace
from microscopy.challenges import spec_for
from microscopy.instrument import Instrument
from microscopy.locate.detect import Candidate, find_candidates
from microscopy.locate.search import raster_search
from microscopy.types import Briefing, Result

__all__ = ["Candidate", "find_candidates", "raster_search", "solve"]


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Answer: {"x": metres, "y": metres}. BASELINE: raster search, most structured spot."""
    best = raster_search(inst, spec_for(briefing))
    if best is None:
        st = inst.readouts().get("stage") or {}
        res = Result({"x": float(st.get("x", 0.0)), "y": float(st.get("y", 0.0))}, 0.0, "raster found nothing")
    else:
        res = Result({"x": best.stage_x, "y": best.stage_y}, 0.0,
                     f"raster baseline: most structured spot (score {best.score:.3g}); uncalibrated",
                     debug={"candidate": best.to_dict()})
    trace.result("locate", res)
    return res
