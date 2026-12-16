"""Spacing of a repeating pattern (grating teeth, pillar rows) whose lines stand upright in the image.

HOW:
1. Average strips of rows into brightness profiles, as in comb.py. Left-right spacing is immune to slow drift.
2. A repeating pattern is a sum of waves: the true spacing plus overtones at 1/2, 1/3, ... of it. Sharp edges can make an
   overtone stronger than the true spacing (live, the grating's third was). So take the strongest wave, then look for a
   longer one that it would be an overtone of.
3. Fine-tune the spacing until it and its overtones together match best. Dozens of periods are in view, so this is far
   finer than a pixel.
4. Strips measured separately give the error estimate.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

STRIPS = 8
SKIP_TOP = 0.08  # the first rows can still show the previous settings (a visible tear on live images)
MIN_PERIOD_M, MAX_PERIOD_M = 0.25e-6, 1.6e-6  # live: pillars 0.45 to 0.47 um, grating 0.87 to 1.03 um
OVERTONES = 5
MIN_CONTRAST = 6.0  # the strongest wave must stand this far above the typical background wave
FAMILY_CONTRAST = 4.0  # its relatives: live, real ones gave 4 to 43 and false ones mostly under 2.5


def _waves(profiles: np.ndarray, pixel_m: float, freqs: np.ndarray) -> np.ndarray:
    """(strips, freqs) strength of the wave at each frequency [1/m]."""
    x = np.arange(profiles.shape[1]) * pixel_m
    return np.abs(profiles @ np.exp(-2j * np.pi * np.outer(x, freqs)))


def _fine_tune(profiles: np.ndarray, pixel_m: float, f: float) -> float:
    """Frequency near `f` where the wave and its overtones are strongest together."""
    length = profiles.shape[1] * pixel_m
    orders = [k for k in range(1, OVERTONES + 1) if k * f < 0.4 / pixel_m]
    half = 0.5 / length
    for _ in range(3):
        grid = np.linspace(f - half, f + half, 41)
        power = sum((_waves(profiles, pixel_m, k * grid) ** 2).sum(axis=0) for k in orders)
        f = float(grid[np.argmax(power)])
        half /= 10
    return f


def _true_wave(freqs: np.ndarray, contrast: np.ndarray, strongest: float) -> float:
    """The frequency that `strongest` is an overtone of, or `strongest` itself.

    If the true spacing is m times longer, it has a whole family of overtones, also between those of `strongest`. Half
    of those in-between ones must be visible (a pattern of equal bars and gaps has no even ones). The longest wave itself
    is not checked: live, contamination marks of about the same size can drown it.
    """
    def visible(f: float) -> bool:
        near = np.abs(freqs - f) < 4 * (freqs[1] - freqs[0])
        return bool(near.any() and contrast[near].max() > FAMILY_CONTRAST)

    for m in range(OVERTONES, 1, -1):
        low = strongest / m
        between = [k for k in range(2, 2 * m + 2) if k % m and k * low < freqs[-1]]
        if low >= freqs[0] and between and np.mean([visible(k * low) for k in between]) >= 0.5:
            return low
    return strongest


def measure_period(img: np.ndarray, pixel_m: float) -> tuple[float, float, int]:
    """(spacing in metres, relative spread, strips used). NaN if no repeating pattern is visible."""
    a = np.asarray(img, dtype=np.float32)
    a = ndimage.median_filter(a[int(SKIP_TOP * len(a)):], size=(3, 1))
    profiles = np.array([rows.mean(axis=0) for rows in np.array_split(a, STRIPS)], dtype=float)
    profiles -= ndimage.gaussian_filter1d(profiles, 0.8e-6 / pixel_m, axis=1)  # slow shading is not the pattern
    profiles *= np.hanning(profiles.shape[1])

    step = 0.25 / (profiles.shape[1] * pixel_m)
    freqs = np.arange(1 / MAX_PERIOD_M, 0.4 / pixel_m, step)
    strength = np.sqrt((_waves(profiles, pixel_m, freqs) ** 2).mean(axis=0))
    contrast = strength / ndimage.median_filter(strength, 201)  # against other waves of about the same length
    short = freqs < OVERTONES / MIN_PERIOD_M
    best = int(np.argmax(np.where(short, strength, 0)))
    if contrast[best] < MIN_CONTRAST:
        return float("nan"), 1.0, 0
    f = _true_wave(freqs, contrast, float(freqs[best]))
    if f > 1 / MIN_PERIOD_M:
        return float("nan"), 1.0, 0
    f = _fine_tune(profiles, pixel_m, f)

    single = [1 / _fine_tune(p[None], pixel_m, f) for p in profiles]
    good = [s for s in single if abs(s * f - 1) < 0.02]  # a strip beside the pattern has nothing to lock on to
    if len(good) < STRIPS // 2:
        return float("nan"), 1.0, len(good)
    middle = float(np.median(good))
    return middle, 1.4826 * float(np.median(np.abs(np.array(good) - middle))) / middle, len(good)
