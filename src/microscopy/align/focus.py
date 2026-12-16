"""Autofocus: find the focus setting that gives the sharpest edges, ignoring noise.

WHY the old version failed: it swept 18 focus values and kept the highest "sharpness", but that score counted
noise as detail. On real images, empty static scored 0.18 and a sharp bond pad 0.06, so it chased static.

HOW this one works:
1. `edge_score` counts only detail that shows up twice. See its docstring.
2. The score against focus has one peak, so a coarse sweep brackets it and two finer rounds home in.
3. If the view has no detail at all, it says so and leaves the focus alone instead of guessing.

It needs something to focus ON, so run it on a target (locate does), not on an empty view.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from microscopy import config, trace
from microscopy.instrument import Instrument
from microscopy.outage import keep_trying

FOCUS_MIN, FOCUS_MAX = 0.0015, 0.04  # control range [m]
EDGE_SIGMA_PX = 2.0  # smoothing along each line before taking the slope


def edge_score(img: np.ndarray) -> tuple[float, float]:
    """(score, significance): how sharp the real edges are, and how sure we are that there are any.

    Split the image into two "twins" made from different scan lines, and multiply their slopes. A real edge has
    the same slope in both, so it adds up. Noise differs between them, so it averages to zero.

    Only left-right slopes are used: charging paints whole rows bright, which looks like a top-bottom edge but
    changes nothing along the row. The cost is that purely horizontal lines are invisible to this score.
    significance = score / its own random error; pure noise gives about 0 +/- 1.
    """
    a = np.asarray(img, dtype=np.float32)
    lo, hi = np.percentile(a, (0.5, 99.5))
    a = np.clip(a, lo, hi)  # single hot pixels must not dominate
    # Groups of 4 rows: first 2 to one twin, last 2 to the other. At res 512x384 the server doubles every row,
    # so neighbouring rows can be the same scan line; pairs keep the twins independent. (Not valid below 512.)
    rows = a[: a.shape[0] // 4 * 4].reshape(-1, 4, a.shape[1])
    slopes = [ndimage.gaussian_filter1d(twin.mean(axis=1), EDGE_SIGMA_PX, axis=1, order=1)
              for twin in (rows[:, :2], rows[:, 2:])]
    product = slopes[0] * slopes[1]
    score = float(product.mean())
    independent = product.size / (2 * np.sqrt(np.pi) * EDGE_SIGMA_PX)  # smoothing makes neighbours correlated
    return score, score / max(float(product.std()) / np.sqrt(independent), 1e-12)


def _peak(focuses: list[float], scores: list[float]) -> float:
    """Focus at the peak, calculated from the best reading so far and its two neighbours.

    Pass EVERY reading, not only the last round. Live on photonic, surface charge changed the image between
    rounds, one round went the wrong way, and the search never returned to its better earlier reading.

    Blur grows with the distance from focus, and an edge's score falls as 1 / blur. So 1 / score^2 is a parabola
    in focus; its lowest point is the answer, even when that lies between the readings.
    """
    order = np.argsort(focuses)
    f, s = np.asarray(focuses)[order], np.asarray(scores)[order]
    i = int(np.clip(np.argmax(s), 1, len(s) - 2))
    floor = max(scores) * 1e-3  # far from focus the score can be zero or negative
    near = slice(i - 1, i + 2)
    x, y = (f[near] - f[i]) * 1e6, (max(scores) / np.maximum(s[near], floor)) ** 2  # um, so the fit is well scaled
    curve, slope, _ = np.polyfit(x, y, 2)
    if curve <= 0:  # no dip: keep the best reading
        return float(f[np.argmax(s)])
    return float(f[i] + np.clip(-slope / (2 * curve), x[0], x[-1]) * 1e-6)


def autofocus(inst: Instrument, span: float = 1e-3, steps: int = 5, refine: int = 2) -> float:
    """Focus on the current view; returns the edge score (public API, used by locate and the agent).

    Tries `steps` values over start +/- span, then `refine` rounds of 3 around the peak, each 4x finer.
    Default: 11 images. Leaves the focus where it was if there is nothing to focus on.
    """
    start = float(keep_trying(inst.readouts, "reading the focus")["focus"])

    def look(f: float) -> tuple[float, float]:
        def set_and_image() -> np.ndarray:
            inst.set(focus=f)
            return inst.acquire()[0]

        img = keep_trying(set_and_image, "focus image")
        score, sure = edge_score(img)
        trace.emit("align", "focus_step", params={"focus": f, "score": score, "significance": sure})
        return score, sure

    centre, half = start, span
    best_sure = -np.inf
    tried: list[float] = []
    scores: list[float] = []
    for round_ in range(refine + 1):
        n = max(steps, 3) if round_ == 0 else 3
        focuses = [float(f) for f in np.clip(np.linspace(centre - half, centre + half, n), FOCUS_MIN, FOCUS_MAX)]
        looks = [look(f) for f in focuses]
        tried += focuses
        scores += [s for s, _ in looks]
        best_sure = max(best_sure, *(sure for _, sure in looks))
        if best_sure < config.FOCUS_MIN_SIGNIFICANCE:
            keep_trying(lambda: inst.set(focus=start), "restoring the focus")
            trace.emit("align", "autofocus", params={"focus": start, "significance": best_sure},
                       why="nothing in view to focus on: left the focus unchanged")
            return 0.0
        centre = _peak(tried, scores)
        half = (focuses[1] - focuses[0]) / 4
    keep_trying(lambda: inst.set(focus=centre), "setting the focus")
    trace.emit("align", "autofocus", params={"focus": centre, "score": max(scores), "start": start},
               why=f"moved {(centre - start) * 1e6:+.0f} um to the sharpest edges")
    return float(max(scores))


def autostig(inst: Instrument, span: float = 0.5) -> float:
    """Remove the astigmatism that refocusing cannot: returns the stigY setting (8 images). Needs UPRIGHT edges.

    Astigmatism gives different directions a different focus. With upright edges only, stigX just moves the best focus,
    which autofocus handles. stigY smears them diagonally at every focus, so it is searched here: the same peak search
    as focus, because blur grows with the distance from the right setting in the same way. Refocus afterwards.
    """
    start = float(keep_trying(inst.controls, "reading the stigmator")["stigY"])

    def look(v: float) -> tuple[float, float]:
        def set_and_image() -> np.ndarray:
            inst.set(stigY=v)
            return inst.acquire()[0]

        return edge_score(keep_trying(set_and_image, "stigmator image"))

    tried, scores, best_sure = [], [], -np.inf
    centre, half = start, span
    for n in (5, 3):
        for v in (float(v) for v in np.clip(np.linspace(centre - half, centre + half, n), -1, 1)):
            score, sure = look(v)
            tried.append(v)
            scores.append(score)
            best_sure = max(best_sure, sure)
        if best_sure < config.FOCUS_MIN_SIGNIFICANCE:
            centre = start
            break
        centre, half = _peak(tried, scores), span / 5
    keep_trying(lambda: inst.set(stigY=centre), "setting the stigmator")
    trace.emit("align", "autostig", params={"stigY": centre, "start": start, "significance": best_sure})
    return centre
