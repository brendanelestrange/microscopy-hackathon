"""Module 5 - Orchestrator.

Read the briefing, run modules in order, gate submission on confidence.
Wrong answers cost 100 pts each: never submit below SUBMIT_CONFIDENCE.
Time is wall clock and counts from run start: do slow setup BEFORE c.start(id).
"""

from microscopy import align, locate, measure
from microscopy.instrument import Instrument
from microscopy.types import Briefing, Result

SUBMIT_CONFIDENCE = 0.9  # tune with harness data

SOLVERS = {"align": align.solve, "locate": locate.solve, "measure": measure.solve}


def run(inst: Instrument, briefing: Briefing, dry_run: bool = True) -> Result:
    result = SOLVERS[briefing.kind](inst, briefing)
    inst.ledger.log("result", kind=briefing.kind, confidence=result.confidence, why=result.why)
    if dry_run or result.confidence < SUBMIT_CONFIDENCE:
        return result
    inst.submit(**result.answer)
    return result
