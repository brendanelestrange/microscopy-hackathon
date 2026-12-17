"""Round things: the metalens's outside diameter and the test field's pillar top diameter.

HOW (both): find each disc roughly, then read its edge along many rays from its centre, to a fraction of a pixel,
and fit a circle to those edge points. Rays that disagree with the circle (dust, a neighbouring feature) are dropped
and the circle is fitted again.

Lens: the pillars are far below a pixel at the view that holds the whole lens, so the lens is a bright disc on a
darker floor and its edge is the halfway point between the two. The outermost pillars sit within about one lattice
period (~0.5 um) of that point: under 0.2 % of a ~300 um lens.

Pillars (live, 4 um view): a grey centre, a bright ring, then a dark halo on the floor. The grey centre is the flat
top, the bright ring is the sloped sidewall (a tilted surface gives off more electrons), the halo is floor shadowed by
the pillar. The brief asks for the TOP diameter, so the edge is where the grey top turns into the bright ring.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from microscopy.measure.pad import crossing

RAYS = 180
MIN_RAYS_IN_VIEW = 0.6  # rays reaching the floor outside the lens; the rest are dropped
MAX_RMS_REL = 0.01  # live lens: 0.001; a wrong object or a cut-off lens: 0.04
PILLAR_R_GUESS_M = 0.1e-6  # live seed 3: the bright ring peaks 0.10 um from the centre
PILLAR_REACH_M = 0.25e-6  # rays reach this far: past the edge (~0.125 um), short of the next pillar
MIN_PILLARS = 5


def fit_circle(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """Least-squares circle (cx, cy, r) through points (algebraic fit, then good enough for edge points)."""
    a = np.c_[2 * x, 2 * y, np.ones_like(x)]
    b = x**2 + y**2
    (cx, cy, c), *_ = np.linalg.lstsq(a, b, rcond=None)
    return float(cx), float(cy), float(np.sqrt(c + cx**2 + cy**2))


def robust_circle(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float, float, int]:
    """(cx, cy, r, rms residual / r, points kept): fit, drop points off by more than 3 robust sigmas, fit again."""
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 8:
        return (float("nan"),) * 4 + (0,)
    cx, cy, r = fit_circle(x, y)
    for _ in range(2):
        res = np.hypot(x - cx, y - cy) - r
        s = 1.4826 * np.median(np.abs(res - np.median(res))) + 1e-9
        keep = np.abs(res - np.median(res)) < 3 * s
        if keep.sum() < 8:
            break
        x, y = x[keep], y[keep]
        cx, cy, r = fit_circle(x, y)
    res = np.hypot(x - cx, y - cy) - r
    return cx, cy, r, float(np.sqrt(np.mean(res**2)) / r), len(x)


def _rays(a: np.ndarray, cx: float, cy: float, r_in: float, r_out: float, step: float = 0.5,
          rays: int = RAYS, wedge: int = 3) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Radial profiles: (angles, radii, profiles[rays, radii]). Each ray averages `wedge` rays a little apart."""
    radii = np.arange(r_in, r_out, step)
    th = np.linspace(0, 2 * np.pi, rays, endpoint=False)
    d = (th[1] - th[0]) / wedge
    prof = np.zeros((rays, len(radii)))
    for k in range(wedge):
        t = th + (k - (wedge - 1) / 2) * d
        xs = cx + np.cos(t)[:, None] * radii[None]
        ys = cy + np.sin(t)[:, None] * radii[None]
        prof += ndimage.map_coordinates(a, [ys, xs], order=1, mode="nearest")
    return th, radii, prof / wedge


def measure_lens(img: np.ndarray, pixel_m: float) -> tuple[float, dict]:
    """Outside diameter [m] of the largest bright disc in view. NaN if it is not wholly in view."""
    a = ndimage.median_filter(np.asarray(img, dtype=np.float64), 3)
    smooth = ndimage.gaussian_filter(a, max(2e-6 / pixel_m, 2.0))
    lo, hi = np.percentile(smooth, (5, 99))
    lab, n = ndimage.label(smooth > (lo + hi) / 2)
    if n == 0:
        return float("nan"), {"why": "no bright disc"}
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
    k = int(np.argmax(sizes)) + 1
    cy, cx = ndimage.center_of_mass(lab == k)
    r0 = float(np.sqrt(sizes[k - 1] / np.pi))
    h, w = a.shape
    edge_img = ndimage.gaussian_filter(a, 1.0)
    r_out = 1.12 * r0
    th, radii, prof = _rays(edge_img, cx, cy, 0.8 * r0, r_out)
    # A ray whose outer end leaves the frame has no floor to compare with: drop it.
    ends_x, ends_y = cx + np.cos(th) * r_out, cy + np.sin(th) * r_out
    inside = (ends_x >= 1) & (ends_x <= w - 2) & (ends_y >= 1) & (ends_y <= h - 2)
    if inside.mean() < MIN_RAYS_IN_VIEW:
        return float("nan"), {"why": "lens not wholly in view", "r0_px": r0, "rays_in_view": float(inside.mean())}
    inner = np.median(prof[:, radii < 0.92 * r0], axis=1)
    outer = np.median(prof[:, radii > 1.05 * r0], axis=1)
    r_edge = np.full(len(th), np.nan)
    for i in range(len(th)):
        if not inside[i] or inner[i] - outer[i] <= 0:
            continue
        j = crossing(prof[i], len(radii) - 1, 0, (inner[i] + outer[i]) / 2)  # come in from outside
        if np.isfinite(j):
            r_edge[i] = radii[0] + j * (radii[1] - radii[0])
    x, y = cx + np.cos(th) * r_edge, cy + np.sin(th) * r_edge
    fx, fy, r, rms, kept = robust_circle(x, y)
    details = {"centre_px": [fx, fy], "rms_rel": rms, "rays_kept": kept, "r0_px": r0}
    if not rms < MAX_RMS_REL:  # not a clean circle: something else, or the lens cut off
        return float("nan"), {**details, "why": "edge points do not lie on a circle"}
    return 2 * r * pixel_m, details


def _steepest_fall(ray: np.ndarray) -> float:
    """Sub-pixel index of the steepest fall AFTER the ray's brightest point (the pillar's outer edge), or NaN."""
    s = ndimage.gaussian_filter1d(ray, 1.0)
    top = int(np.argmax(s))
    d = np.gradient(s)
    if top >= len(s) - 3:
        return float("nan")
    i = top + int(np.argmin(d[top:]))
    if i <= 0 or i >= len(d) - 1:
        return float("nan")
    a, b, c = d[i - 1], d[i], d[i + 1]
    bend = a - 2 * b + c
    return float(i + (0.5 * (a - c) / bend if bend > 0 else 0.0))


def measure_pillars(img: np.ndarray, pixel_m: float) -> tuple[float, dict]:
    """Median top diameter [m] of the pillars in view, each from a circle fit to its outer edge. NaN if too few."""
    a = ndimage.median_filter(np.asarray(img, dtype=np.float64), 3)
    sigma = max(PILLAR_R_GUESS_M / pixel_m, 1.0)
    blob = ndimage.gaussian_filter(a, sigma)  # a bright ring smoothed by its own radius peaks at its centre
    peaks = (blob == ndimage.maximum_filter(blob, size=max(round(2 * sigma), 3))) & (blob > np.percentile(blob, 80))
    reach = PILLAR_REACH_M / pixel_m
    h, w = a.shape
    fine = ndimage.gaussian_filter(a, max(0.004e-6 / pixel_m, 0.5))
    diam, fits = [], []
    for cy, cx in zip(*np.nonzero(peaks), strict=True):
        if not (reach + 2 < cx < w - reach - 3 and reach + 2 < cy < h - reach - 3):
            continue
        th, _, prof = _rays(fine, float(cx), float(cy), 0.0, reach, step=0.5, rays=64, wedge=1)
        r_edge = np.array([_steepest_fall(p) for p in prof]) * 0.5
        _, _, r, rms, kept = robust_circle(cx + np.cos(th) * r_edge, cy + np.sin(th) * r_edge)
        if kept >= 32 and rms < 0.08:
            diam.append(2 * r)
            fits.append(rms)
    if len(diam) < MIN_PILLARS:
        return float("nan"), {"why": "too few clean pillars", "pillars": len(diam)}
    d = np.array(diam)
    mid = float(np.median(d))
    return mid * pixel_m, {"pillars": len(d), "spread": float(1.4826 * np.median(np.abs(d - mid)) / mid),
                           "fit_rms": float(np.median(fits))}
