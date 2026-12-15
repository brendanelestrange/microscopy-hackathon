"""Module 2 - Align: get from the challenge start state to a sharp, aligned image.

Every challenge starts with severe column misalignment, defocus, tilt and scan
rotation, and autoFocus/autoStig/autoSource/autoLens/autoStigCentre are LOCKED.
In the sandbox they are unlocked: use them as ground truth (see TASK.md).

Public API (other modules and the agent call these, keep the signatures):
    ensure_imaging(inst) -> None      vacuum + beam on + usable image
    autofocus(inst) -> float          sharpest focus, returns the sharpness score
    solve(inst, briefing) -> Result   whole align stage, answer is always {}
"""

from microscopy.instrument import Instrument
from microscopy.types import Briefing, Result


def ensure_imaging(inst: Instrument) -> None:
    """Get from any start state (vented / beam off) to a usable image."""
    return None  # stub: step 3 adds a naive baseline


def autofocus(inst: Instrument) -> float:
    """Set the sharpest focus; return the sharpness score."""
    return 0.0  # stub: step 3 adds a naive baseline


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Align the column. Answer is {} (never submitted in this competition)."""
    return Result(answer={}, confidence=0.0, why="align stub: nothing done yet")
