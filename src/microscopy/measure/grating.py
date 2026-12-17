"""Grating coupler duty cycle: raised (unetched) tooth width / pitch, from one image with upright teeth.

WHAT A PERIOD LOOKS LIKE (live, 1.5 kV, standard detector, seed 3, averaged down the teeth):
    steep rise -> bright peak -> plateau that brightens again towards -> bright peak -> steep fall
    -> dark dip -> plateau that darkens again towards -> dark dip -> steep rise (next tooth)
Brightening towards an edge happens on an upper surface (electrons escape through the nearby wall); darkening
towards a wall happens on a lower surface (the wall catches them). So the stretch between two bright peaks is the
raised tooth, the stretch between two dips the etched trench, and each WALL is the steep change between a dip and a
peak. Brightness levels are not used: tooth tops and trench floors are almost equally bright.

HOW: average rows into a profile (median: survives charging streaks and mid-frame tears), find the steep rises
(tooth left walls) and steep falls (tooth right walls) to a fraction of a pixel, pair each rise with the next fall.
duty = median tooth width / pitch, pitch = median rise-to-rise distance (the same walls, so no scale error).
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage, signal

SKIP_TOP = 0.08  # the first rows can still show the previous settings
STEEP = 0.4  # a wall's slope is at least this share of the steepest one in view
MIN_TEETH = 3
MAX_SPREAD = 0.03  # live: 0.2 to 0.3 % between teeth


def _subpixel(d: np.ndarray, i: int) -> float:
    a, b, c = d[i - 1], d[i], d[i + 1]
    bend = a - 2 * b + c
    return float(i + (0.5 * (a - c) / bend if bend != 0 else 0.0))


def walls(profile: np.ndarray, pixel_m: float) -> tuple[np.ndarray, np.ndarray]:
    """(rises, falls) in sub-pixel positions: the steepest points of every wall."""
    s = ndimage.gaussian_filter1d(profile, max(0.008e-6 / pixel_m, 1.0))
    d = np.gradient(s)
    top = float(np.max(np.abs(d)))
    gap = max(round(0.08e-6 / pixel_m), 2)  # two walls are never closer than this
    up, _ = signal.find_peaks(d, height=STEEP * top, distance=gap)
    down, _ = signal.find_peaks(-d, height=STEEP * top, distance=gap)
    up = up[(up > 0) & (up < len(d) - 1)]
    down = down[(down > 0) & (down < len(d) - 1)]
    return np.array([_subpixel(d, i) for i in up]), np.array([_subpixel(d, i) for i in down])


def raised_stripes(img: np.ndarray, pixel_m: float) -> dict:
    """Upright raised stripes (grating teeth, metal tracks): width and pitch in pixels from their steep walls.

    Returns {"width_px", "pitch_px", "count", "spread"} or {"why": ...} if fewer than MIN_TEETH regular stripes.
    """
    a = np.asarray(img, dtype=np.float64)
    a = a[int(SKIP_TOP * len(a)):]
    profile = np.median(ndimage.median_filter(a, size=(3, 1)), axis=0)
    rises, falls = walls(profile, pixel_m)
    widths, starts = [], []
    for r in rises:
        nxt_fall = falls[falls > r]
        nxt_rise = rises[rises > r]
        if len(nxt_fall) and (not len(nxt_rise) or nxt_fall[0] < nxt_rise[0]):  # rise, fall, then the next rise
            widths.append(nxt_fall[0] - r)
            starts.append(r)
    if len(widths) < MIN_TEETH:
        return {"why": "too few whole stripes", "count": len(widths)}
    w, st = np.array(widths), np.array(starts)
    spacing = np.diff(st)
    pitch = float(np.median(spacing))
    regular = np.abs(spacing / pitch - 1) < 0.1
    if regular.mean() < 0.7:  # a missed or extra wall would pair the wrong edges
        return {"why": "irregular walls", "count": len(w)}
    # Keep stripes that sit in the regular stretch (the slab edge before the grating has its own walls).
    keep = np.r_[regular, regular[-1]] | np.r_[regular[0], regular]
    w = w[keep]
    width = float(np.median(w))
    return {"width_px": width, "pitch_px": pitch, "count": len(w),
            "spread": float(1.4826 * np.median(np.abs(w - width)) / width)}


def measure_duty(img: np.ndarray, pixel_m: float) -> tuple[float, dict]:
    """(duty, details). NaN if fewer than MIN_TEETH whole teeth are in view."""
    r = raised_stripes(img, pixel_m)
    if "why" in r:
        return float("nan"), {**r, "teeth": r["count"]}
    duty = r["width_px"] / r["pitch_px"]
    if r["spread"] > MAX_SPREAD or not 0.2 < duty < 0.8:  # live 4 um view, seed 4: fine marks taken for teeth, 0.07
        return float("nan"), {"why": "teeth disagree or duty implausible", "teeth": r["count"], "spread": r["spread"]}
    return duty, {"teeth": r["count"], "width_m": r["width_px"] * pixel_m,
                                           "pitch_m": r["pitch_px"] * pixel_m, "spread": r["spread"]}
