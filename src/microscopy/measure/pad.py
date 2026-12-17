"""ASIC bond pad: full side length, INCLUDING the metal under the passivation.

WHAT THE PAD LOOKS LIKE (live, backscatter detector at 7.5 kV, seed 3): a bright square opening with dark
contamination blotches inside it, and around it a faint frame about 3 um wide, a little brighter than the
background. The frame is the pad metal still covered by passivation. The brief asks for the whole metal, so the
answer is the frame's OUTER edge, about 9 % larger than the opening.

HOW:
1. Average columns over the rows the pad spans. Charging streaks run along rows, so they add the same to every
   column and do not move an edge; the blotches sit inside the opening, so they do not touch the outer edge.
2. Find the opening: halfway between the background and the bright opening.
3. Just outside each opening edge, look for the background -> frame step and take its halfway point, to a fraction
   of a pixel. If there is no frame (the simulator draws none), the opening edge is the pad edge.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

FRAME_SEARCH_M = 10e-6  # the frame is about 3 um wide; look this far out from the opening
MIN_FRAME_SNR = 4.0  # frame step / noise of the averaged profile
FRAME_MIN_M, FRAME_MAX_M = 1.0e-6, 8.0e-6  # frame width on each side (live: 3.6 to 5.6 um, seeds 3 and 4)
FRAME_MAX_DIFF_M = 2.5e-6  # left and right frame widths may differ by this much (seed 4: 1.4 um)


def crossing(p: np.ndarray, lo_idx: int, hi_idx: int, level: float) -> float:
    """Sub-pixel position where p crosses `level` between lo_idx and hi_idx (either order), first from lo_idx."""
    step = 1 if hi_idx >= lo_idx else -1
    for i in range(lo_idx, hi_idx, step):
        a, b = p[i], p[i + step]
        if (a - level) * (b - level) <= 0 and a != b:
            return i + step * (level - a) / (b - a)
    return float("nan")


def _side(p: np.ndarray, edge: float, outward: int, pixel_m: float, noise: float) -> tuple[float, bool]:
    """Outer metal edge beyond the opening edge `edge`, on the side `outward` (-1 left, +1 right).

    Live profile going outward: opening, a dark notch (the passivation step), the frame (~3 um), background.
    So come IN from the background, and stop at the first halfway crossing towards the frame level.
    Returns (position in px, frame found).
    """
    n = len(p)
    def px(m: float) -> int:
        return max(round(m / pixel_m), 1)

    e = round(edge)
    far = e + outward * px(FRAME_SEARCH_M)
    if not 0 <= far + outward * px(4e-6) < n:
        return edge, False
    s = ndimage.gaussian_filter1d(p, 1.0)
    bg_idx = np.arange(far, far + outward * px(4e-6), outward)
    background = float(np.median(s[bg_idx]))  # 10 to 14 um outside the opening
    frame_idx = np.arange(e + outward * px(6e-6), e + outward * px(0.7e-6), -outward)
    vals = s[frame_idx]
    frame = float(np.median(vals[vals >= np.median(vals)]))  # brighter half: the frame, not the notch
    if frame - background < MIN_FRAME_SNR * noise:
        return edge, False
    pos = crossing(s, far, e, (frame + background) / 2)
    return (pos, True) if np.isfinite(pos) else (edge, False)


def measure_pad(img: np.ndarray, pixel_m: float) -> tuple[float, dict]:
    """(side in metres, details). NaN if no pad is in view."""
    a = ndimage.median_filter(np.asarray(img, dtype=np.float64), size=(1, 5))
    bright_rows = np.percentile(a, 80, axis=1)
    lo, hi = np.percentile(bright_rows, (10, 95))
    rows = np.flatnonzero(bright_rows > (lo + hi) / 2)
    if len(rows) < 20:
        return float("nan"), {"why": "no bright pad rows"}
    top, bottom = rows[0], rows[-1]
    span = bottom - top
    p = a[top + span // 4: bottom - span // 4].mean(axis=0)  # middle half of the pad
    n = len(p)
    # The field beside the pad. Take the brighter edge: an off-sample strip (live seed 4, rotated scan) is black.
    edge_bg = max(float(np.median(p[: n // 20])), float(np.median(p[-n // 20:])))
    opening = float(np.percentile(p, 90))
    half = (edge_bg + opening) / 2
    inside = np.flatnonzero(ndimage.gaussian_filter1d(p, 2.0) > half)
    if len(inside) < 10 or inside[0] < 3 or inside[-1] > n - 4:
        return float("nan"), {"why": "pad not wholly in view"}
    left_open = crossing(p, inside[0] - 3, inside[0] + 3, half)
    right_open = crossing(p, inside[-1] + 3, inside[-1] - 3, half)
    noise = 1.4826 * float(np.median(np.abs(np.diff(p[: n // 10])))) / np.sqrt(2)
    left, lf = _side(p, left_open, -1, pixel_m, noise)
    right, rf = _side(p, right_open, +1, pixel_m, noise)
    frames_m = [(left_open - left) * pixel_m, (right - right_open) * pixel_m]
    details = {"opening_m": (right_open - left_open) * pixel_m, "frame_found": [lf, rf], "frame_m": frames_m,
               "rows": [int(top), int(bottom)], "edges_px": [left, right]}
    if lf != rf:  # one side saw a frame, the other not: the two sides are not measuring the same thing
        details["why"] = "frame seen on one side only"
        return float("nan"), details
    # A real frame is a narrow band of equal width on both sides (live: 3.6 to 5.6 um). Anything else is a wire,
    # a neighbour or shading, and must not be added to the pad.
    if lf and not (all(FRAME_MIN_M <= f <= FRAME_MAX_M for f in frames_m)
                   and abs(frames_m[0] - frames_m[1]) <= FRAME_MAX_DIFF_M):
        details["why"] = "frame widths not plausible"
        return float("nan"), details
    return (right - left) * pixel_m, details
