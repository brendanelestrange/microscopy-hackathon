"""Module 2 - Alignment (`align` challenges).

Off -> sharp image: vent/pump, beam on, focus, stigmation, brightness/contrast.
autoFocus / autoStig are LOCKED in scored runs: write our own (test with them
unlocked in the sandbox to get ground truth).

Planned files: startup.py, focus.py (sharpness metric + search), stigmation.py, contrast.py
"""

from microscopy.instrument import Instrument
from microscopy.types import Briefing, Result


def ensure_imaging(inst: Instrument) -> None:
    """Get from any start state (vented / beam off) to a usable image. Also used by locate/measure."""
    raise NotImplementedError


def autofocus(inst: Instrument) -> float:
    """Set the sharpest focus; return the sharpness score."""
    raise NotImplementedError


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Align the column. Answer is {} (server inspects the column on submit)."""
    raise NotImplementedError
