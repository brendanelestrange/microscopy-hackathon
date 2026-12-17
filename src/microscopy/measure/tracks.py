"""Width of periodic metal tracks from one frame, robust to live-frame drift, scan glitches and clipping.

Built from the live scored ASIC frames of 2026-12-17 (docs/LIVE_CALIBRATION.md), where the old estimator failed:

- Drift. The specimen drifts ~0.1-0.2 um/s, so successive lines of one frame are shifted sideways and the frame
  can jump by several px between row blocks (scan glitches). A whole-frame mean profile smears the edges and a
  fitted "line angle" is mostly shear, not rotation. Here the frame is cut into row blocks, each block's profile is
  aligned to a reference block by cross-correlation, and only then averaged. No cos(angle) correction is applied
  for tilts under MAX_TILT_DEG: at srot 0 / pi/2 the tracks are axis-aligned and any small apparent tilt is drift.
- Clipping. Live frames clip at 65535 on the bright plateau (50-65 % of pixels in the M2/M3 runs) and a clipped
  ramp fakes a step. The share of clipped samples is returned; the solver gates on it and fixes the exposure.
- Measurand. Width of one bright track (metal, raised: the spaces show a shadow ramp) between the steepest
  points of its two sharp steps (step_edges); the frame value is the median over tracks. A rim-box fit on the
  late, contaminated frames agreed with the steps to <1 %, but the steps also work on clipped and rimmed frames.
- Dose. The apparent width shrinks with accumulated beam dose at the site (zero_dose). Measure on a fresh site.

Tracks must run along image columns (vertical): the caller turns the scan (srot) so the width lies along the fast
scan axis, where drift within one line (~1.5 ms) is negligible. Horizontal tracks are transposed here as a fallback,
but their widths then carry the slow-scan drift scale error (up to a few % at a 6 um view).
"""

from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

CLIP = 65535.0
BLOCK_ROWS = 48  # rows per aligned block: long enough to beat shot noise, short enough that drift shear < 1 px
MAX_TILT_DEG = 3.0


def orientation(a: np.ndarray) -> str:
    """'V' if the tracks run along columns (intensity varies along x), else 'H'."""
    g = ndimage.gaussian_filter(np.asarray(a, np.float64), 1.5)
    gy, gx = np.gradient(g)
    return "V" if float(np.mean(gx * gx)) >= float(np.mean(gy * gy)) else "H"


def _shift(ref: np.ndarray, p: np.ndarray, max_shift: int) -> float:
    """Sub-pixel shift s such that p(x) ~ ref(x - s), from the circular cross-correlation peak (parabolic)."""
    a = ref - ref.mean()
    b = p - p.mean()
    c = np.fft.irfft(np.fft.rfft(b) * np.conj(np.fft.rfft(a)), n=len(a))
    lags = np.r_[0:max_shift + 1, -max_shift:0]
    k = int(lags[np.argmax(c[lags])])
    y0, y1, y2 = c[(k - 1) % len(c)], c[k % len(c)], c[(k + 1) % len(c)]
    den = y0 - 2 * y1 + y2
    return k + (0.5 * (y0 - y2) / den if den < 0 else 0.0)


def aligned_profile(a: np.ndarray, max_shift: int = 64) -> tuple[np.ndarray, np.ndarray, dict]:
    """Mean profile across columns after aligning row blocks; also the clipped share per sample.

    a: float image with tracks along columns. Returns (profile, clipped_share, info).
    """
    h, w = a.shape
    nb = max(1, h // BLOCK_ROWS)
    blocks = [a[i * BLOCK_ROWS:(i + 1) * BLOCK_ROWS] for i in range(nb)]
    profs = [np.median(b, axis=0) for b in blocks]
    clips = [(b >= CLIP).mean(axis=0) for b in blocks]
    ref = profs[nb // 2]
    shifts = [_shift(ref, p, max_shift) for p in profs]
    x = np.arange(w, dtype=float)
    acc = np.zeros(w)
    cacc = np.zeros(w)
    cnt = np.zeros(w)
    for p, c, s in zip(profs, clips, shifts, strict=True):
        # p(x) ~ ref(x - s)  ->  ref(x) ~ p(x + s): resample onto the reference grid, drop what falls outside
        xs = x + s
        inside = (xs >= 0) & (xs <= w - 1)
        acc[inside] += np.interp(xs[inside], x, p)
        cacc[inside] += np.interp(xs[inside], x, c)
        cnt[inside] += 1
    ok = cnt >= max(1, 0.5 * nb)
    prof = np.where(ok, acc / np.maximum(cnt, 1), np.nan)
    clip = np.where(ok, cacc / np.maximum(cnt, 1), 1.0)
    sh = np.array(shifts)
    return prof, clip, {"n_blocks": nb, "shift_span_px": float(sh.max() - sh.min()), "shifts": sh.round(2).tolist()}


def _peaks(d: np.ndarray, sign: float, rel: float) -> list[float]:
    """Sub-pixel local extrema of sign*d above rel * its 99.5th percentile (parabolic refinement)."""
    e = sign * d
    thr = rel * float(np.nanpercentile(e, 99.5))
    out = []
    for k in range(2, len(e) - 2):
        if e[k] >= thr and e[k] == np.max(e[k - 2:k + 3]):
            y0, y1, y2 = e[k - 1], e[k], e[k + 1]
            den = y0 - 2 * y1 + y2
            out.append(k + (0.5 * (y0 - y2) / den if den < 0 else 0.0))
    return out


def step_edges(f: np.ndarray, smooth: float = 0.8, rel: float = 0.35) -> dict:
    """Bright-track widths between sharp rising and falling steps (derivative extrema).

    Live track profiles are a flat-topped plateau with sharp steps, flanked by a slow halo ramp in the space and
    sometimes a thin rim just inside each step. The steepest point of each step is the edge; ramps and rims are
    too shallow or too short to move it. Clipping is NOT handled here: a ramp that runs into the clip level
    makes a false step there (live M3 at 4233x read 438 nm against ~245 nm unclipped), and a real step into a
    clipped plateau looks the same. The caller must measure unclipped frames; "clipped" is returned for its gate.
    """
    f = np.asarray(f, np.float64)
    d = np.gradient(ndimage.gaussian_filter1d(f, smooth))
    up, dn = _peaks(d, 1.0, rel), _peaks(d, -1.0, rel)
    W, G = [], []
    for u in up:  # a track: rising step, then the next falling step before the next rising one
        nd = [x for x in dn if x > u]
        nu = [x for x in up if x > u]
        if nd and (not nu or nd[0] < nu[0]):
            W.append(nd[0] - u)
    for x in dn:
        nu = [u for u in up if u > x]
        nd = [y for y in dn if y > x]
        if nu and (not nd or nu[0] < nd[0]):
            G.append(nu[0] - x)
    W, G = np.array(W), np.array(G)
    if W.size:  # keep the dominant mode (drops a stray rim-to-step pair)
        W = W[np.abs(W - np.median(W)) <= 0.25 * np.median(W)]
    if G.size:
        G = G[np.abs(G - np.median(G)) <= 0.25 * np.median(G)]
    return {"W": W, "G": G, "n_up": len(up), "n_dn": len(dn)}


def track_frame(img: np.ndarray, pixel: float, min_tracks: int = 3) -> dict:
    """Bright-track width (median over tracks) of one frame. Keys: ok, W_px, G_px, P_px, n, W_m, orient, ..."""
    a = np.asarray(img, np.float64)
    orient = orientation(a)
    if orient == "H":
        a = a.T
    prof, clip, info = aligned_profile(a)
    valid = np.isfinite(prof)
    if valid.sum() < 64:
        return {"ok": False, "why": "profile too short after alignment", "orient": orient}
    x0 = int(np.argmax(valid))
    x1 = len(valid) - int(np.argmax(valid[::-1]))
    st = step_edges(prof[x0:x1])
    W, G = st["W"], st["G"]
    if W.size < min_tracks:
        return {"ok": False, "why": f"{W.size} tracks with two clean steps", "orient": orient,
                "clipped": float(np.mean(clip[x0:x1] >= 0.5))}
    Wm = float(np.median(W))
    Gm = float(np.median(G)) if G.size else math.nan
    return {"ok": True, "orient": orient, "W_px": Wm, "G_px": Gm, "P_px": Wm + Gm, "n": int(W.size),
            "W_spread": float(np.std(W) / Wm), "clipped": float(np.mean(clip[x0:x1] >= 0.5)), "pixel": pixel,
            "W_m": Wm * pixel, "P_m": (Wm + Gm) * pixel, **info}


def zero_dose(widths: list[float]) -> tuple[float, float]:
    """Width at zero prior dose from frames 1..n taken at one site (frame k has had k-1 frames of dose before it).

    Live widths shrink frame by frame under the beam (M4 at 7938x: 965, 908, 879, 842 nm). Frame 1 is the
    zero-prior-dose reading; later frames only estimate the shrink rate. Returns (w0, slope per frame): with one
    frame, (w1, nan); otherwise w1 plus nothing, because extrapolating backwards past frame 1 would assume the
    shrink during frame 1's own scan, which a frame cannot see. The slope is reported for the dose gate.
    """
    w = [x for x in widths if np.isfinite(x)]
    if not w:
        return math.nan, math.nan
    if len(w) == 1:
        return float(w[0]), math.nan
    k = np.arange(1, len(w) + 1, dtype=float)
    slope = float(np.polyfit(k, w, 1)[0])
    return float(w[0]), slope
