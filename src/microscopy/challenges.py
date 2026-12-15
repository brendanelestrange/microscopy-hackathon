"""The 16 Universal SEM Metrology challenges as machine-readable target specs.

Source of truth for the briefs: docs/challenges.json (snapshot of GET /v1/challenges/{id}).
Every challenge is type `measure`; align and locate are stages inside each run.

`TargetSpec` is what locate and measure read to know WHAT to look for. It is an
add-on to `Briefing` (types.py is unchanged): `spec_for(briefing)`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

from microscopy import config
from microscopy.types import Briefing

Quantity = Literal["width", "pitch", "gap", "diameter", "duty", "height", "ratio"]


@dataclass(frozen=True)
class TargetSpec:
    challenge_id: str
    specimen: str  # sandbox specimen key (same names as the challenge `specimen`)
    quantity: Quantity
    feature: str  # what to find, in words
    unit: str  # "m" or "1" (dimensionless ratio)
    tolerance: float  # relative, e.g. 0.02
    hint: str = ""  # extra geometry from the brief that locate/measure can use


# quantity, feature, hint. Tolerance/specimen come from the snapshot.
_TABLE: dict[str, tuple[Quantity, str, str]] = {
    "um-mems-width": ("width", "one electrode finger on the MEMS comb", ""),
    "um-mems-pitch": ("pitch", "adjacent MOVING MEMS fingers, centre to centre", "skip the fixed finger between them"),
    "um-mems-gap": ("gap", "the narrower of the two gaps beside a moving finger", ""),
    "um-tilt-height": ("height", "MEMS electrode finger, base to top", "true height: correct for tilt projection"),
    "um-pic-grating-pitch": ("pitch", "teeth of the photonic grating coupler, centre to centre", ""),
    "um-pic-grating-duty": ("duty", "grating coupler: raised (unetched) tooth width / pitch", "dimensionless"),
    "um-pic-spiral-pitch": ("pitch", "adjacent turns of the buried spiral waveguide", "under the metal heater"),
    "um-pic-cladding": ("ratio", "cladding window: oxide wall height / SiN block height", "both from buried oxide"),
    "um-asic-pad": ("width", "full side of one square Al bond pad", "include metal under the passivation"),
    "um-asic-m1-width": ("width", "M1 track in the stepped passivation window", "1st band from left at zero rotation"),
    "um-asic-m2-width": ("width", "M2 track in the stepped passivation window", "2nd band from left at zero rotation"),
    "um-asic-m3-width": ("width", "M3 track in the stepped passivation window", "3rd band from left at zero rotation"),
    "um-asic-m4-width": ("width", "M4 track in the stepped passivation window", "4th band from left at zero rotation"),
    "um-lens-diameter": ("diameter", "outside diameter of the circular metalens", ""),
    "um-lens-period": ("pitch", "row spacing of the uniform square test lattice", "beside the metalens; principal axis"),
    "um-lens-pillar-diameter": ("diameter", "top diameter of one pillar in the uniform test field", ""),
}


@lru_cache(maxsize=1)
def snapshot() -> dict[str, dict]:
    """Challenge descriptions by id (offline copy, no API call)."""
    data = json.loads(config.CHALLENGES_JSON.read_text())
    return {c["id"]: c for c in data["challenges"]}


def challenge_ids() -> list[str]:
    return list(snapshot())


def spec(challenge_id: str) -> TargetSpec:
    ch = snapshot()[challenge_id]
    quantity, feature, hint = _TABLE[challenge_id]
    return TargetSpec(
        challenge_id=challenge_id,
        specimen=ch["specimen"],
        quantity=quantity,
        feature=feature,
        unit="1" if quantity in ("duty", "ratio") else "m",
        tolerance=float(ch["answer_format"]["tolerance"]),
        hint=hint,
    )


def spec_for(briefing: Briefing) -> TargetSpec:
    """TargetSpec for a briefing (scored run or sandbox stand-in)."""
    return spec(briefing.id)


def briefing(challenge_id: str) -> Briefing:
    """A Briefing built from the offline snapshot: use it for sandbox / fake runs."""
    return Briefing.from_challenge(snapshot()[challenge_id])


def challenges_for(specimen: str) -> list[str]:
    return [cid for cid, ch in snapshot().items() if ch["specimen"] == specimen]


CHALLENGE_SPECIMENS = ("soimems", "photonic", "asic", "metalens")


def apply_challenge_start(inst, challenge_id: str) -> None:
    """Make a SANDBOX session look like the challenge's start state.

    Sets the challenge's public `start.controls`, then presses `misalign` (sandbox
    only; locked in scored runs) for the hidden column misalignment. Never call on
    a scored run.
    """
    ch = snapshot()[challenge_id]
    inst.set(**ch["start"]["controls"])
    inst.act("misalign")
