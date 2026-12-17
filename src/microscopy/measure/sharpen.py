"""Conditional fine focus + stigmator (strategy L2 + stig), shared by every edge-fit solver.

A Gaussian blur's sigma grows linearly with focus error and with stigY error (the fake and the playbook's blur
model), so sigma^2 is a parabola in each control: three frames at x0 and x0 +- step find its vertex. The caller
passes a frame function that returns the fitted blur, so the score is the measurement's own edge fit.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from microscopy.instrument import Instrument

FrameFn = Callable[[np.ndarray, float], dict]  # (image, pixel) -> {"ok", "sigma_px", "W_px", ...}


def _api():
    from microscopy import measure as m

    return m


def tune(inst: Instrument, control: str, step: float, sigma0: float, frame_fn: FrameFn) -> dict:
    """Probe one control at +-step; fit a parabola to sigma^2 and set its vertex (within +-2 steps)."""
    m = _api()
    x0 = float(m._controls(inst)[control])
    pts = {x0: sigma0}
    for x in (x0 - step, x0 + step):
        m._set(inst, f"{control} step", **{control: x})
        im, r = m._frame(inst, f"{control} frame")
        fr = frame_fn(im, m._pixel(r))
        if fr.get("ok"):
            pts[x] = fr["sigma_px"]
    best = min(pts, key=pts.get)
    if len(pts) == 3:
        z = np.array(sorted(pts))
        c = np.polyfit(z - x0, np.array([pts[q] ** 2 for q in z]), 2)
        if c[0] > 0:
            best = float(np.clip(x0 - c[1] / (2 * c[0]), z[0] - step, z[-1] + step))
    m._set(inst, control, **{control: best})
    return {"control": control, "start": x0, "set": best, "sigma_px": [round(pts[q], 2) for q in sorted(pts)]}


def sharpen(inst: Instrument, fa: dict, frame_fn: FrameFn, tol: float) -> tuple[list[dict], dict]:
    """Focus (+-40 um), then stigY (+-0.2), each only while the fitted blur exceeds max(3 px, 2 x tol x W).

    The bar ties blur to the error budget: a box fit with edge rims stays within ~0.5 px while blur is at most the
    rim width and drifts ~1.5 % at twice it (tests/test_measure.py). On the fake, main's align leaves focus up to
    65 um and stigY up to 0.34 off: 7-11 px of blur at a track view, half of it from stigY, which focus cannot fix.
    """
    m = _api()
    log = []
    for control, step in (("focus", 40e-6), ("stigY", 0.2)):
        if not fa.get("ok") or fa["sigma_px"] <= max(3.0, 2 * tol * fa["W_px"]):
            break
        log.append(tune(inst, control, step, fa["sigma_px"], frame_fn))
        img, ro = m._frame(inst, f"frame after {control}")
        fa = frame_fn(img, m._pixel(ro))
    return log, fa
