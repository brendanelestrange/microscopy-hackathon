"""Module 2 - Align: get from the challenge start state to a sharp, aligned image.

Every challenge starts with severe column misalignment, defocus, tilt and scan rotation, and
autoFocus/autoStig/autoSource/autoLens/autoStigCentre are LOCKED. In the sandbox they are
unlocked: use them as ground truth (see TASK.md).

Public API (locate, measure and the agent call these: keep the signatures):
    ensure_imaging(inst) -> None        vacuum + beam on + usable image
    autofocus(inst) -> float            sharpest focus, returns the sharpness score
    align_column(inst) -> dict          source/aperture/stig-centre; returns panel meters
    solve(inst, briefing) -> Result     whole align stage; answer is always {}
"""

from microscopy import trace
from microscopy.align.column import align_column
from microscopy.align.focus import autofocus
from microscopy.align.startup import ensure_imaging
from microscopy.instrument import Instrument
from microscopy.types import Briefing, Result

__all__ = ["align_column", "autofocus", "ensure_imaging", "solve"]


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Align the column. Answer is {} (never submitted). Column by its meters, then a coarse focus sweep."""
    ensure_imaging(inst)
    meters = align_column(inst)
    score = autofocus(inst)
    res = Result(answer={}, confidence=0.0, why=f"column: gun {meters['gun_pct']} %, wobble {meters['wobble_px']} px; "
                     f"coarse focus sweep (sharpness {score:.3g}); stigmation not done; uncalibrated",
                 debug={"panel": meters, "sharpness": score})
    trace.result("align", res)
    return res
