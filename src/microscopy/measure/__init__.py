"""Module 4 - Measure: ONE value in SI units for the challenge's TargetSpec.

Quantities: width, pitch, gap, diameter (m); duty, ratio (dimensionless); height (m, tilt-corrected).
Tolerance is 1-4 % relative. Pixel size from readouts["pixel"] (see imaging/).

Public API:
    solve(inst, briefing) -> Result   answer {"value": float}. This is what gets submitted.
"""

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.types import Briefing, Result


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Answer: {"value": float in SI}. Must always be finite (the server rejects NaN)."""
    res = Result(answer={"value": 1e-6}, confidence=0.0, why="measure stub: fixed junk value 1 um")
    trace.result("measure", res)
    return res
