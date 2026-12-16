"""MEMS comb: finger pitch, width and gap from one image, best taken with UPRIGHT fingers (scan rotated 90 degrees).

WHY upright: the beam scans left to right, so each row crosses every finger within a fraction of a millisecond and
slow drift cannot stretch the spacing. The autofocus also needs upright edges.

HOW:
1. Average a strip of rows into one brightness profile: noise drops, the edges stay.
2. Find the thin bright line along every finger edge. Brightness inside fingers and gaps is NOT used (see _from_rims).
3. Moving and fixed fingers alternate, so the same edge of the next finger of one kind is four lines further on:
   that distance is the pitch. Fingers are the evenly wide intervals, gaps the uneven ones.
4. Repeat for several strips. Their median is the answer, and how well they agree is the error estimate.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage, signal

STRIPS = 8
MIN_BAR_M, MAX_BAR_M = 1.0e-6, 8.0e-6  # fingers are about 3.4 um wide; margins for other layouts


def _edge(slope: np.ndarray, near: float, reach: int, rising: bool) -> float:
    """Sub-pixel position of the steepest change of the wanted direction within `reach` of `near`."""
    s = slope if rising else -slope
    lo, hi = max(int(near) - reach, 1), min(int(near) + reach + 1, len(s) - 1)
    if hi <= lo:
        return float("nan")
    i = lo + int(np.argmax(s[lo:hi]))
    a, b, c = s[i - 1], s[i], s[i + 1]
    bend = a - 2 * b + c
    return float(i + (0.5 * (a - c) / bend if bend < 0 else 0.0))


def bars(profile: np.ndarray, pixel_m: float) -> np.ndarray:
    """(n, 2) left and right edge in pixels of every complete bright bar."""
    wide = ndimage.gaussian_filter1d(profile, max(0.35e-6 / pixel_m, 1.0))  # hides the bright rims: solid bars
    dark, bright = np.percentile(wide, (5, 95))
    on = np.r_[0, (wide > (dark + bright) / 2).astype(int), 0]
    starts, ends = np.flatnonzero(np.diff(on) == 1), np.flatnonzero(np.diff(on) == -1)
    slope = ndimage.gaussian_filter1d(profile, max(0.04e-6 / pixel_m, 1.0), order=1)
    reach = max(round(0.5e-6 / pixel_m), 2)
    out = [(_edge(slope, s, reach, True), _edge(slope, e, reach, False)) for s, e in zip(starts, ends, strict=True)
           if s > reach and e < len(profile) - reach and MIN_BAR_M < (e - s) * pixel_m < MAX_BAR_M]
    return np.array(out, float).reshape(-1, 2)


def rims(profile: np.ndarray, pixel_m: float) -> np.ndarray:
    """Positions (px) of the thin bright lines that mark every finger edge on real images."""
    fine = ndimage.gaussian_filter1d(profile, max(0.06e-6 / pixel_m, 1.0))
    ridge = fine - ndimage.median_filter(fine, round(1.2e-6 / pixel_m) | 1)  # keeps thin lines, drops wide bars
    noise = 1.4826 * float(np.median(np.abs(ridge - np.median(ridge))))
    top = float(np.percentile(ridge, 99))
    peaks, _ = signal.find_peaks(ridge, height=max(0.3 * top, 5 * noise), distance=max(round(0.5e-6 / pixel_m), 1))
    return np.array([i + 0.5 * (ridge[i - 1] - ridge[i + 1]) / (ridge[i - 1] - 2 * ridge[i] + ridge[i + 1]) for i in peaks])


def _from_rims(profile: np.ndarray, pixel_m: float) -> dict[str, float]:
    """Measure from the edge lines alone. Brightness cannot tell a finger from a gap: live, every image darkened the
    fingers a little, until they were darker than the gaps. The spacing can: all fingers are equally wide, while the
    gaps alternate between narrow and wide.
    """
    r = rims(profile, pixel_m)
    out: dict[str, float] = {}
    if len(r) < 5:  # finger, gap, finger, gap: the shortest stretch that shows the pattern
        return out
    periods = r[4:] - r[:-4]  # four lines further on is the same edge of the next finger of the same kind
    out["pitch"] = float(np.median(periods))
    if len(periods) > 1 and np.ptp(periods) > 0.03 * out["pitch"]:
        return {}  # a line was missed or invented: the counting below would be wrong
    d = np.diff(r)
    uneven = [abs(np.median(d[k::4]) - np.median(d[k + 2 :: 4])) / out["pitch"] for k in (0, 1)]
    first = int(np.argmin(uneven))  # intervals first, first + 2, ... are fingers
    if abs(uneven[0] - uneven[1]) < 0.03:
        return out  # both kinds look even: not safe to say which are the fingers
    # The line itself is part of the finger, so the edge is its OUTER side.
    slope = ndimage.gaussian_filter1d(profile, max(0.04e-6 / pixel_m, 1.0), order=1)
    reach = max(round(0.2e-6 / pixel_m), 2)
    fingers = np.array([(_edge(slope, r[i] - reach, reach, True), _edge(slope, r[i + 1] + reach, reach, False))
                        for i in range(first, len(r) - 1, 2)])
    out["width"] = float(np.median(fingers[:, 1] - fingers[:, 0]))
    gaps = fingers[1:, 0] - fingers[:-1, 1]
    if len(gaps) >= 2:
        out["gap"] = float(min(np.median(gaps[::2]), np.median(gaps[1::2])))
    return out


def _from_bars(profile: np.ndarray, pixel_m: float) -> dict[str, float]:
    """Measure from bright bars: for images without edge lines (the simulator)."""
    b = bars(profile, pixel_m)
    out = {}
    if len(b) >= 1:
        out["width"] = float(np.median(b[:, 1] - b[:, 0]))
    if len(b) >= 2:
        gaps = b[1:, 0] - b[:-1, 1]
        out["gap"] = float(min(np.median(gaps[::2]), np.median(gaps[1::2]) if len(gaps) > 1 else np.inf))
    if len(b) >= 3:
        centres = b.mean(axis=1)
        # Straight line through all centres: same spacing for both kinds, separate starting points.
        n = np.arange(len(b))
        a = np.c_[n / 2, n % 2 == 0, n % 2 == 1].astype(float)
        out["pitch"] = float(np.linalg.lstsq(a, centres, rcond=None)[0][0])
    return out


def _one_strip(profile: np.ndarray, pixel_m: float) -> dict[str, float]:
    return _from_rims(profile, pixel_m) or _from_bars(profile, pixel_m)


def measure_comb(img: np.ndarray, pixel_m: float, quantity: str) -> tuple[float, float, int]:
    """(value in metres, relative spread, strips used) for "pitch", "width" or "gap". NaN if not measurable."""
    a = ndimage.median_filter(np.asarray(img, dtype=np.float32), size=(3, 1))  # removes charging streaks
    # Lying fingers (the simulator's comb runs the other way from the real one): turn the image instead.
    if np.std(ndimage.gaussian_filter1d(a.mean(axis=1), 2)) > np.std(ndimage.gaussian_filter1d(a.mean(axis=0), 2)):
        a = a.T
    found = [s[quantity] for rows in np.array_split(a, STRIPS) if quantity in (s := _one_strip(rows.mean(axis=0), pixel_m))]
    if len(found) < STRIPS // 2:
        return float("nan"), 1.0, len(found)
    middle = float(np.median(found))
    spread = 1.4826 * float(np.median(np.abs(np.array(found) - middle))) / middle
    return middle * pixel_m, spread, len(found)
