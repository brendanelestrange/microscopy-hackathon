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
    "um-pic-grating-duty": ("duty", "grating coupler: raised (unetched) tooth width / pitch", "dimensionless. The teeth fill only the wide end of the taper (about 22 um long, pitch near 0.9 um) and vanish under astigmatism: on the sandbox the first measure found no teeth until refocus (focus + stigmation) had run on the toothed end. If measure finds no teeth: look at a ~100 um view at srot 0, centre the toothed end, call refocus there, then run_stage('measure') again. You have only 3 measure stages and 1 refocus, so centre first"),
    "um-pic-spiral-pitch": ("pitch", "adjacent turns of the buried spiral waveguide", "under the metal heater"),
    "um-pic-cladding": ("ratio", "cladding window: oxide wall height / SiN block height", "both from buried oxide. Layout seen on the sandbox: a recessed rectangular window about 120 um wide (its rim is the oxide wall) with a bright rectangular SiN block about 40 um wide in the middle; there can be dust on the block. Top-down (tilt 0) a height cannot be seen, and zooming into the middle of the block shows nothing. A height shows only under stage tilt: at tilt t a vertical wall of height H appears as a band of width H*sin(t) along the edges that run parallel to the tilt axis, and the ratio of the two band widths at the SAME tilt is the answer (sin t cancels). Suggested: set tilt=0.50 rad (the start tilt, safe for the touch alarm), find the window again in a wide view, then image one window-rim edge and one block edge at the same magnification, high enough that each band is 30+ px wide, focused, and read both band widths (band = from the top edge line to the foot line on the floor). Use the same edge definition for both. If run_stage('measure') gives an implausible ratio (outside about 0.5 to 4), trust your own two band readings"),
    "um-asic-pad": ("width", "full side of one square Al bond pad", "include metal under the passivation: the pad is the bright opening PLUS the fainter metal ring around it (ring outer side about 1.14x the opening on the sandbox); the answer is the ring's OUTER side. run_stage('measure') reports that outer side; keep it unless the view is clearly wrong"),
    "um-asic-m1-width": ("width", "M1 track in the stepped passivation window", "1st band from left at zero rotation"),
    "um-asic-m2-width": ("width", "M2 track in the stepped passivation window", "2nd band from left at zero rotation"),
    "um-asic-m3-width": ("width", "M3 track in the stepped passivation window", "3rd band from left at zero rotation. The window is about 4 bands side by side, each ~48 um wide and filled with fine parallel tracks (one band per metal layer; neighbouring bands can run in perpendicular directions, pitch grows from M1 to M4). The answer is the width of ONE track (one line) inside the right band, not the band. Before measuring, check the band: srot=0, mag ~800, find the window's LEFT edge and count bands from it. Seen on earlier scored runs (verify by image, positions can differ per run): counted from the window's left edge the bands were fine horizontal lines, fine vertical lines, horizontal lines (~1 um pitch), coarse vertical lines (~2.6 um pitch, about 19 lines, blank beyond its right edge). You have only 3 measure stages and 1 refocus: check the band and refocus BEFORE spending another measure stage. Then turn srot so the tracks stand upright, zoom until one track is 30+ px wide, focus, and measure."),
    "um-asic-m4-width": ("width", "M4 track in the stepped passivation window", "4th band from left at zero rotation. The window is about 4 bands side by side, each ~48 um wide and filled with fine parallel tracks (one band per metal layer; neighbouring bands can run in perpendicular directions, pitch grows from M1 to M4). The answer is the width of ONE track (one line) inside the right band, not the band. Before measuring, check the band: srot=0, mag ~800, find the window's LEFT edge and count bands from it. Seen on earlier scored runs (verify by image, positions can differ per run): counted from the window's left edge the bands were fine horizontal lines, fine vertical lines, horizontal lines (~1 um pitch), coarse vertical lines (~2.6 um pitch, about 19 lines, blank beyond its right edge). You have only 3 measure stages and 1 refocus: check the band and refocus BEFORE spending another measure stage. Then turn srot so the tracks stand upright, zoom until one track is 30+ px wide, focus, and measure."),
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
