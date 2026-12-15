"""Module 3 - Locate: find the challenge's target and centre it.

Every challenge says "the target may be outside the initial field". Read the
TargetSpec (microscopy.challenges.spec_for) to know what to look for.

Public API:
    solve(inst, briefing) -> Result   answer {"x": m, "y": m} = stage position that centres the target.
                                      Leaves the stage THERE so measure can image it.
Pixel -> stage at srot=0, rot=0, tilt=0: dX = -(u-512)*pixel, dY = -(v-384)*pixel (docs/COMPETITION.md).
"""

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.types import Briefing, Result


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Answer: {"x": metres, "y": metres}."""
    ro = inst.readouts()
    st = ro.get("stage") or {}
    x, y = float(st.get("x", 0.0)), float(st.get("y", 0.0))
    res = Result(answer={"x": x, "y": y}, confidence=0.0, why="locate stub: returns current stage position")
    trace.result("locate", res)
    return res
