"""Vacuum + beam: get from any start state to an image. Baseline (works on sandbox and fake)."""

from __future__ import annotations

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.outage import keep_trying

PUMP_TIMEOUT_S = 120.0  # instrument (simulated) seconds


def ensure_imaging(inst: Instrument) -> None:
    """Pump if vented, switch the beam on. Safe to call repeatedly (reads state first).

    One request when the chamber is pumped and the beam is on, which is how the challenges start.
    """
    ro = keep_trying(inst.readouts, "vacuum and beam check")
    if ro.get("vacuum") != "vac":
        if ro.get("vacuum") == "vented":
            inst.act("pump")
            trace.emit("align", "pump", why="chamber vented: pumping")
        waited = 0.0
        while inst.readouts().get("vacuum") != "vac" and waited < PUMP_TIMEOUT_S:
            inst.wait(10.0)  # wait is free (not a write)
            waited += 10.0
        ro = keep_trying(inst.readouts, "vacuum and beam check")
    if not ro.get("beam"):
        inst.act("beamOn")
        trace.emit("align", "beam_on", why="beam was off")
