"""Module 3 - Locate (`locate` challenges).

Find the target and return the stage (x, y) in metres that centres it.
Server also requires: target in view, >= 15 px, and SHARP at submit time.

Planned files: search.py (stage scan strategy), detect.py (detection model)
Pixel -> stage at srot=0: dX = -(u-512)*pixel, dY = -(v-384)*pixel (see docs/COMPETITION.md)
"""

from microscopy.instrument import Instrument
from microscopy.types import Briefing, Result


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Answer: {"x": metres, "y": metres}."""
    raise NotImplementedError
