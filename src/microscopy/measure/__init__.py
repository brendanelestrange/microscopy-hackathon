"""Module 4 - Measure (`measure` challenges).

Measure one feature (width, diameter, ...) and return ONE value in SI units (metres).
Planned files: edges.py (edge detection + sub-pixel fit), calibrate.py (px -> m via readouts["pixel"])
"""

from microscopy.instrument import Instrument
from microscopy.types import Briefing, Result


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Answer: {"value": float in SI}."""
    raise NotImplementedError
