"""Vacuum + beam: get from any start state to an image. Baseline (works on sandbox and fake)."""

from __future__ import annotations

from microscopy import trace
from microscopy.instrument import Instrument

PUMP_TIMEOUT_S = 120.0  # instrument (simulated) seconds


def ensure_imaging(inst: Instrument) -> None:
    """Pump if vented, switch the beam on. Safe to call repeatedly (reads state first)."""
    ro = inst.readouts()
    if ro.get("vacuum") != "vac":
        if ro.get("vacuum") == "vented":
            inst.act("pump")
            trace.emit("align", "pump", why="chamber vented: pumping")
        waited = 0.0
        while inst.readouts().get("vacuum") != "vac" and waited < PUMP_TIMEOUT_S:
            inst.wait(10.0)  # wait is free (not a write)
            waited += 10.0
    if not inst.readouts().get("beam"):
        inst.act("beamOn")
        trace.emit("align", "beam_on", why="beam was off")
