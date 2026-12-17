"""ASIC metal tracks M1 to M4 in the stepped passivation window: find band N, then the width of its tracks.

WHAT IT LOOKS LIKE (live, seeds 3 and 4): the window is ~190 um wide and split into four equal bands of ~48 um, M1
leftmost. Neighbouring bands run their tracks at right angles (seed 3 and 4: M1 and M3 across, M2 and M4 up and
down). Locate finds the window on its stage map but not reliably the band: on one seed-3 map its M2 spot fell in M1.
So measure looks at the whole window again (400 um view, 390 nm pixels): tracks are too fine to see there, but
the window is textured and the floor around it is flat.

TRACK WIDTH: a track profile has the same shape as a grating tooth (grating.py): steep wall, bright rim fading into
the metal, bright rim, steep wall, then the lower dielectric. The width is wall to wall. Tracks running across the
scan are turned upright first: charging streaks run along scan lines and would swamp a profile down the image.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

BANDS = 4
WINDOW_MIN_M, WINDOW_MAX_M = 100e-6, 320e-6  # live: 191 um (seed 4)
GAP_CLOSE_M = 25e-6  # some bands are smoother than others: bridge dips in texture shorter than this
TEXTURE_LEVEL = 0.15  # share of the way from flat floor to the most textured columns
GRAIN_M = 80e-9  # high-pass scale along a track: keeps the metal grain, drops slow shading
MIN_TRACKS = 3


def find_window(img: np.ndarray, pixel_m: float) -> tuple[float, float] | None:
    """(left, right) column of the textured window, or None if it is not wholly in view."""
    a = np.asarray(img, dtype=np.float64)
    a = a[int(0.08 * len(a)):]
    a = a - np.median(a, axis=1, keepdims=True)  # charging streaks: whole scan lines brighter or darker
    tex = ndimage.median_filter(np.abs(ndimage.gaussian_laplace(a, 1.0)).mean(axis=0), 9)
    lo, hi = np.percentile(tex, (5, 95))
    on = tex > lo + TEXTURE_LEVEL * (hi - lo)
    on = ndimage.binary_closing(np.pad(on, 1), np.ones(max(round(GAP_CLOSE_M / pixel_m), 1)))[1:-1]
    lab, n = ndimage.label(on)
    if n == 0:
        return None
    sizes = ndimage.sum(on, lab, range(1, n + 1))
    k = int(np.argmax(sizes)) + 1
    cols = np.flatnonzero(lab == k)
    left, right = float(cols[0]), float(cols[-1] + 1)
    if left < 2 or right > len(tex) - 2:
        return None  # touches the frame edge: part of the window is out of view
    if not WINDOW_MIN_M <= (right - left) * pixel_m <= WINDOW_MAX_M:
        return None
    return left, right


def band_column(window: tuple[float, float], band: int) -> float:
    """Image column of the middle of band `band` (1 = leftmost)."""
    left, right = window
    return left + (band - 0.5) * (right - left) / BANDS


def tracks_across(img: np.ndarray, pixel_m: float) -> bool:
    """True if the tracks run left-right (horizontal). Compares how strongly each direction repeats."""
    a = ndimage.median_filter(np.asarray(img, dtype=np.float64), 3)

    def peak_contrast(profile: np.ndarray) -> float:
        p = profile - ndimage.uniform_filter1d(profile, max(round(3e-6 / pixel_m), 3))
        power = np.abs(np.fft.rfft(p * np.hanning(len(p)))) ** 2
        band = power[3: len(power) // 2]
        return float(band.max() / (np.median(band) + 1e-12))

    return peak_contrast(np.median(a, axis=1)) > peak_contrast(np.median(a, axis=0))


def texture_profile(img: np.ndarray, pixel_m: float) -> np.ndarray:
    """Grain strength of each column of a frame with upright tracks: metal is grainy, dielectric smooth.

    Scan-line streaks are removed first (each row minus its median); then each column is high-passed along the track
    and its robust spread taken.
    """
    a = np.asarray(img, dtype=np.float64)
    a = a[int(0.08 * len(a)):]
    a = a - np.median(a, axis=1, keepdims=True)
    hp = a - ndimage.gaussian_filter1d(a, max(GRAIN_M / pixel_m, 1.5), axis=0)
    return 1.4826 * np.median(np.abs(hp - np.median(hp, axis=0)), axis=0)


def measure_tracks(img: np.ndarray, pixel_m: float) -> tuple[float, dict]:
    """Track width [m] in a frame whose tracks stand upright. NaN if not measurable.

    Why texture and not brightness: the metal is darker than the dielectric in one band and brighter in the next,
    and the bright rims sit on different sides of the brightness steps (live seed 3, M2 against M1/M3). The grain
    is there in every band.
    """
    t = ndimage.gaussian_filter1d(texture_profile(img, pixel_m), 1.0)
    lo, hi = np.percentile(t, (10, 90))
    if hi < 1.5 * lo:
        return float("nan"), {"why": "no grainy tracks"}
    half = (lo + hi) / 2
    on = t > half
    d = np.diff(on.astype(int))
    starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    # Sub-pixel: linear interpolation of the half-way crossing.
    def at(i: int) -> float:
        return i + (half - t[i]) / (t[i + 1] - t[i])
    s_px = np.array([at(i) for i in starts])
    e_px = np.array([at(i) for i in ends])
    widths = [e - s for s in s_px for e in e_px[e_px > s][:1]]
    if len(s_px) < MIN_TRACKS or len(widths) < MIN_TRACKS:
        return float("nan"), {"why": "too few whole tracks", "tracks": len(widths)}
    w = np.array(widths[:-1] if len(widths) > len(s_px) - 1 else widths)
    pitch = float(np.median(np.diff(s_px)))
    width = float(np.median(w))
    return width * pixel_m, {"tracks": len(w), "pitch_m": pitch * pixel_m,
                             "spread": float(1.4826 * np.median(np.abs(w - width)) / width)}
