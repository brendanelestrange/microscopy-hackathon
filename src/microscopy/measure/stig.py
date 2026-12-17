"""Stigmator (stigY) from a wide sweep, read as two line foci when there are two peaks.

Live, seed 4 (runs/stigexp, sandbox autoStig as reference, stigY 0.285): out of focus, an astigmatic beam has two
line foci, and each lands on the image plane at one stigY. So at a fixed focus the edge score peaks twice, at
stigY values symmetric about the right one: pillar lattice 0.0 and 0.6 (both 30 and 8 um views, both scan
rotations). align.autostig climbs to one of the two and stays there (pillars -0.01, M2 -0.16, M4 0.68). Near focus
the two merge into one peak (grating coupler: one peak at 0.30). Rule: two clear peaks -> their midpoint; one -> it.
"""
from __future__ import annotations

import numpy as np

from microscopy import trace
from microscopy.align.focus import edge_score
from microscopy.instrument import Instrument
from microscopy.outage import keep_trying

SWEEP = np.round(np.linspace(-0.6, 0.9, 16), 3)  # 0.1 steps; a peak is ~0.2 wide (score / 5 at +-0.1)
SECOND_PEAK = 0.25  # a second peak counts if at least this share of the highest
DIP = 0.6  # ... and the score between them falls below this share of the lower peak
MIN_CONTRAST = 3.0  # best / median score below this: stig does not show at this view (live, 30 um: M4 1.2,
# pillars 4.5 and 6, grating 28)


def _refine(x: np.ndarray, y: np.ndarray, i: int) -> float:
    if 0 < i < len(y) - 1:
        den = y[i - 1] - 2 * y[i] + y[i + 1]
        if den < 0:
            return float(x[i] + 0.5 * (y[i - 1] - y[i + 1]) / den * (x[1] - x[0]))
    return float(x[i])


def best_stig(x: np.ndarray, y: np.ndarray) -> tuple[float, dict]:
    """stigY from a sweep (x ascending, evenly spaced; y = edge score)."""
    y = np.maximum(np.asarray(y, dtype=float), 0.0)
    peaks = [i for i in range(len(y)) if (i == 0 or y[i] > y[i - 1]) and (i == len(y) - 1 or y[i] >= y[i + 1])]
    top = max(peaks, key=lambda i: y[i])
    pairs = []
    for j in peaks:
        if j == top or y[j] < SECOND_PEAK * y[top]:
            continue
        lo, hi = sorted((j, top))
        if hi - lo >= 2 and y[lo:hi + 1].min() < DIP * min(y[j], y[top]):
            pairs.append(j)
    if not pairs:
        return _refine(x, y, top), {"peaks": [float(x[top])], "two": False}
    other = max(pairs, key=lambda j: y[j])
    a, b = _refine(x, y, top), _refine(x, y, other)
    return (a + b) / 2, {"peaks": sorted([a, b]), "two": True}


def sweep_stig(inst: Instrument) -> float | None:
    """Sweep stigY at the current view and focus; set and return the estimate. If stig does not show at this view,
    put the stigmator back and return None."""
    start = float(keep_trying(inst.controls, "reading the stigmator")["stigY"])
    scores = []
    for v in SWEEP:
        keep_trying(lambda v=v: inst.set(stigY=float(v)), "setting the stigmator")
        img, _ = keep_trying(inst.acquire, "stigmator sweep")
        scores.append(edge_score(img)[0])
    y = np.maximum(np.array(scores), 0.0)
    contrast = float(y.max() / max(np.median(y), 1e-9))
    if contrast < MIN_CONTRAST:
        keep_trying(lambda: inst.set(stigY=start), "setting the stigmator back")
        trace.emit("measure", "stig_sweep", params={"stigY": start, "contrast": contrast,
                                                    "scores": [round(v) for v in scores]},
                   why="stig does not show at this view: stigmator left as it was")
        return None
    value, det = best_stig(SWEEP, np.array(scores))
    value = float(np.clip(value, -1.0, 1.0))
    keep_trying(lambda: inst.set(stigY=value), "setting the stigmator")
    trace.emit("measure", "stig_sweep", params={"stigY": value, **det, "contrast": contrast,
                                                "scores": [round(v) for v in scores]},
               why="midpoint of the two line foci" if det["two"] else "single peak")
    return value
