"""Autofocus. BASELINE: coarse-to-fine focus sweep maximising a sharpness metric.

Cost: about 2 x `steps` writes + acquisitions (the challenge budget is 180 actions).
Owner: beat this on time and writes (e.g. golden-section, fewer frames at reduced res, or
predict focus from wd), and on accuracy (focus error vs sandbox autoFocus truth).
"""

from __future__ import annotations

import numpy as np

from microscopy import trace
from microscopy.imaging import sharpness
from microscopy.instrument import Instrument

FOCUS_MIN, FOCUS_MAX = 0.0015, 0.04  # control range [m]


def sweep(inst: Instrument, centre: float, span: float, steps: int, metric: str = "tenengrad") -> tuple[float, float]:
    """Try `steps` focus values in centre +/- span; leave focus at the best one. Returns (focus, score)."""
    best_f, best_s = centre, -np.inf
    for f in np.linspace(centre - span, centre + span, steps):
        f = float(np.clip(f, FOCUS_MIN, FOCUS_MAX))
        inst.set(focus=f)
        img, _ = inst.acquire()
        s = sharpness(img, metric)
        trace.emit("align", "focus_step", params={"focus": f, "score": s})
        if s > best_s:
            best_f, best_s = f, s
    inst.set(focus=best_f)
    return best_f, float(best_s)


def autofocus(inst: Instrument, span: float = 1e-3, steps: int = 9, refine: int = 1,
              metric: str = "tenengrad") -> float:
    """Set the sharpest focus; return its sharpness score (public API, used by locate/measure)."""
    f0 = float(inst.readouts()["focus"])
    f, s = sweep(inst, f0, span, steps, metric)
    for _ in range(refine):
        span = 2 * span / (steps - 1)
        f, s = sweep(inst, f, span, steps, metric)
    trace.emit("align", "autofocus", params={"focus": f, "score": s, "start": f0}, why=f"best {metric} in sweep")
    return s
