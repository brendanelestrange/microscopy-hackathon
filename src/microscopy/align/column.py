"""Column alignment: source (gun tilt/shift), aperture, stigmator centre, stigmation.

STUB. In scored runs every auto procedure is locked. Error signals you can read:
    parse_panel(readouts): gun_pct (target 100), wobble_px (target 0), stig_shift_px (target 0)
    image sharpness vs stigX/stigY
Sandbox truth: after `misalign`, autoSource/autoLens/autoStigCentre/autoStig restore the right values
(recorded in fixtures meta.json `truth_controls`).
"""

from __future__ import annotations

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.instrument.panel import parse_panel


def align_column(inst: Instrument) -> dict:
    """Align source, aperture, stig centre, stigmation. Returns the panel meters after. STUB: reads only."""
    meters = parse_panel(inst.readouts())
    trace.emit("align", "align_column", params=meters, why="stub: column alignment not implemented")
    return meters
