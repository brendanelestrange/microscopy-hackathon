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

from microscopy import trace
from microscopy.challenges import spec_for
from microscopy.instrument import Instrument
from microscopy.locate.detect import Candidate, find_candidates, structure_map
from microscopy.locate.overview import StageMap, take_overview
from microscopy.locate.recognise import find_target
from microscopy.locate.search import raster_search
from microscopy.types import Briefing, Result

__all__ = ["Candidate", "StageMap", "find_candidates", "find_target", "raster_search", "solve", "take_overview"]

STAGE_LIM = 6e-4  # the stage control stops here


def _busiest_spot(stage_map: StageMap) -> Candidate:
    """Fallback when no shape matches: the spot with the most edges. A guess, but it costs no extra writes."""
    k = 8
    busy = structure_map(stage_map.image, bin_k=k)
    r, c = np.unravel_index(int(np.argmax(busy)), busy.shape)
    row, col = (r + 0.5) * k, (c + 0.5) * k
    x, y = stage_map.to_stage(row, col)
    return Candidate(float(col), float(row), x, y, 0.0, "fallback: busiest spot")


def solve(inst: Instrument, briefing: Briefing) -> Result:
    """Answer: {"x": metres, "y": metres}. Map the stage, recognise the target by shape, drive there. 3 writes."""
    spec = spec_for(briefing)
    stage_map = take_overview(inst)
    found = find_target(stage_map, spec)
    best = found or _busiest_spot(stage_map)
    x, y = (float(np.clip(p, -STAGE_LIM, STAGE_LIM)) for p in (best.stage_x, best.stage_y))
    inst.move_to(x, y)
    if found:
        why = f"recognised {spec.feature} by shape (match {best.score:.2f}); position not refined, uncalibrated"
    else:
        why = f"nothing on the map looks like {spec.feature}: went to the busiest spot (a guess)"
    res = Result({"x": x, "y": y}, 0.0, why, debug={"candidate": best.to_dict(), "recognised": found is not None})
    trace.result("locate", res)
    return res
