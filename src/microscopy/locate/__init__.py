"""Module 3 - Locate: find the challenge's target and centre it.

Every challenge says "the target may be outside the initial field". Read the TargetSpec
(microscopy.challenges.spec_for) to know what to look for.

Public API:
    solve(inst, briefing) -> Result          answer {"x": m, "y": m} = stage position that centres the target.
                                             Leaves the stage THERE so measure can image it.
    find_candidates(img, ro, spec, k) -> [Candidate]   detector on one frame (also an agent tool)
Pixel -> stage at srot=0, rot=0, tilt=0: dX = -(u-512)*pixel, dY = -(v-384)*pixel (docs/COMPETITION.md).
"""

import numpy as np

from microscopy import config, trace
from microscopy.align.focus import focus_target
from microscopy.challenges import spec_for
from microscopy.instrument import Instrument
from microscopy.locate.detect import Candidate, find_candidates
from microscopy.locate.overview import StageMap, take_overview
from microscopy.locate.recognise import find_target
from microscopy.locate.salient import salient_spot
from microscopy.locate.search import raster_search
from microscopy.outage import keep_trying
from microscopy.types import Briefing, Result

__all__ = ["Candidate", "StageMap", "find_candidates", "find_target", "raster_search", "solve", "take_overview"]

STAGE_LIM = 6e-4  # the stage control stops here


def _salient_spot(stage_map: StageMap) -> Candidate:
    """Fallback when no shape matches: the middle of whatever stands out from the background, dust ignored.

    A guess, but it costs no extra writes. See salient.py for why it is not simply the spot with the most edges.
    """
    row, col, score = salient_spot(stage_map)
    x, y = stage_map.to_stage(row, col)
    return Candidate(float(col), float(row), x, y, score, "fallback: most salient spot, dust ignored")


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Answer: {"x": metres, "y": metres}. Map the stage, recognise the target by shape, drive there, focus.

    Writes: 2 for the map (the beam settings ride on the first), then one per focus image (the move onto the target
    rides on the first) and one to set the focus: 10 when the focus window holds the peak (was 16). Focusing happens
    here because the target is the first place with edges to focus on.
    """
    spec = spec_for(briefing)
    beam = {} if spec.challenge_id in config.LOCATE_KEEP_BEAM else config.LOCATE_BEAM.get(spec.specimen, {})
    stage_map = take_overview(inst, first=beam)
    found = find_target(stage_map, spec)
    best = found or _salient_spot(stage_map)
    x, y = (float(np.clip(p, -STAGE_LIM, STAGE_LIM)) for p in (best.stage_x, best.stage_y))
    ro = stage_map.readouts
    if "focus" not in ro:
        ro = keep_trying(inst.readouts, "reading the focus")
    wd = (ro.get("stage") or {}).get("wd")
    focus_score = focus_target(inst, float(ro["focus"]), None if wd is None else float(wd),
                               first={"stageX": x, "stageY": y, "mag": 0.127 / config.FOCUS_FOV_M})
    if found:
        why = f"recognised {spec.feature} by shape (match {best.score:.2f}); position not refined, uncalibrated"
    else:
        why = f"nothing on the map looks like {spec.feature}: went to the most salient non-dust spot (a guess)"
    res = Result({"x": x, "y": y}, 0.0, why, debug={"candidate": best.to_dict(), "recognised": found is not None, "focus_score": focus_score})
    trace.result("locate", res)
    return res
