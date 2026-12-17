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


def orientation(a: np.ndarray, block: int = 48) -> str:
    """'V' if the tracks run along columns (stripes vary along x), else 'H'.

    Stripe contrast of profiles, not gradient energy: at short dwell, pixel noise and single-row scan streaks
    outweigh the stripes in |grad|^2 (sandbox M1 at 16k x, dwell 5e-7, read 'H' on upright tracks). V = column-mean
    contrast within row blocks (drift shear cannot cancel it); H = row-mean contrast after a 3-row median
    (removes the streaks).
    """
    a = np.asarray(a, np.float64)
    h = a.shape[0]
    v = [np.var(a[r:r + block].mean(axis=0)) for r in range(0, h - block + 1, block)] or [np.var(a.mean(axis=0))]
    rows = ndimage.median_filter(a, size=(3, 1)).mean(axis=1)
    hh = np.var(rows - ndimage.uniform_filter1d(rows, 64))
    noise = np.var(a[:, ::2] - a[:, 1::2]) / 2 / max(block, 1)  # what a column mean of `block` rows keeps of noise
    return "V" if float(np.median(v)) - noise >= hh else "H"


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


def fft_period(f: np.ndarray, min_px: float = 4.0) -> float:
    """Period (px) of the strongest component of a profile, parabolic peak refinement; nan if none."""
    g = np.asarray(f, np.float64)
    g = g - g.mean()
    p = np.abs(np.fft.rfft(g * np.hanning(g.size))) ** 2
    k0 = max(2, int(g.size / (g.size / 2)))
    kmax = int(g.size / min_px)
    if kmax <= k0 + 1:
        return math.nan
    k = k0 + int(np.argmax(p[k0:kmax]))
    # sharp steps and rims put strong power in harmonics (live M4 fresh frame: 5th harmonic won): if a sub-multiple
    # of the peak frequency has real power, it is the fundamental. Largest divisor first.
    for div in (6, 5, 4, 3, 2):
        kk = k / div
        if kk < k0:
            continue
        j0, j1 = max(k0, int(kk) - 1), int(kk) + 2
        if p[j0:j1].max() >= 0.1 * p[k]:
            k = j0 + int(np.argmax(p[j0:j1]))
            break
    if 1 <= k < p.size - 1 and p[k - 1] > 0 and p[k + 1] > 0:
        y0, y1, y2 = np.log(p[k - 1:k + 2])
        den = y0 - 2 * y1 + y2
        k = k + (0.5 * (y0 - y2) / den if den < 0 else 0.0)
    return g.size / k


def _peaks(d: np.ndarray, sign: float, rel: float, min_sep: float = 2.0) -> list[float]:
    """Sub-pixel local extrema of sign*d above rel * its 99.5th percentile (parabolic refinement)."""
    e = sign * d
    thr = rel * float(np.nanpercentile(e, 99.5))
    out = []
    for k in range(2, len(e) - 2):
        if e[k] >= thr and e[k] == np.max(e[k - 2:k + 3]):
            y0, y1, y2 = e[k - 1], e[k], e[k + 1]
            den = y0 - 2 * y1 + y2
            out.append((k + (0.5 * (y0 - y2) / den if den < 0 else 0.0), e[k]))
    keep: list[tuple[float, float]] = []  # of steps closer than min_sep, keep the stronger (noise doublets)
    for x, v in out:
        if keep and x - keep[-1][0] < min_sep:
            if v > keep[-1][1]:
                keep[-1] = (x, v)
        else:
            keep.append((x, v))
    return [x for x, _ in keep]


def step_edges(f: np.ndarray, smooth: float = 0.8, rel: float = 0.35, period: float = math.nan) -> dict:
    """Bright-track widths between sharp rising and falling steps (derivative extrema).

    Live track profiles are a flat-topped plateau with sharp steps, flanked by a slow halo ramp in the space and
    sometimes a thin rim just inside each step. The steepest point of each step is the edge; ramps and rims are
    too shallow or too short to move it. Clipping is NOT handled here: a ramp that runs into the clip level
    makes a false step there (live M3 at 4233x read 438 nm against ~245 nm unclipped), and a real step into a
    clipped plateau looks the same. The caller must measure unclipped frames; "clipped" is returned for its gate.
    """
    f = np.asarray(f, np.float64)
    d = np.gradient(ndimage.gaussian_filter1d(f, smooth))
    sep = 0.2 * period if math.isfinite(period) else 2.0
    up, dn = _peaks(d, 1.0, rel, sep), _peaks(d, -1.0, rel, sep)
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


def track_frame(img: np.ndarray, pixel: float, min_tracks: int = 3, orient: str | None = None) -> dict:
    """Bright-track width (median over tracks) of one frame. Keys: ok, W_px, G_px, P_px, n, W_m, orient, ...

    orient: "V" or "H" when the caller knows it (the M solver turns the scan so tracks are "V"); None guesses.
    """
    a = np.asarray(img, np.float64)
    orient = orient or orientation(a)
    if orient == "H":
        a = a.T
    prof, clip, info = aligned_profile(a)
    valid = np.isfinite(prof)
    if valid.sum() < 64:
        return {"ok": False, "why": "profile too short after alignment", "orient": orient}
    x0 = int(np.argmax(valid))
    x1 = len(valid) - int(np.argmax(valid[::-1]))
    f = prof[x0:x1]
    P = fft_period(f)
    # Smoothing that suits the frame: rimmed, sharp live frames need little (sigma 3 turns a rim into the track),
    # noisy short-dwell frames need more (noise splits tracks). A right edge set tiles the period, W + G = P, so
    # keep the sigma whose result tiles it best (then the lower spread).
    best = None
    for smooth in (0.8, 1.5, 3.0):
        cand = step_edges(f, smooth=smooth, period=P)
        if cand["W"].size < min_tracks or cand["G"].size == 0:
            continue
        wg = (float(np.median(cand["W"])) + float(np.median(cand["G"]))) / P if math.isfinite(P) else 1.0
        key = (round(abs(wg - 1), 2), float(np.std(cand["W"]) / np.median(cand["W"])))
        if best is None or key < best[0]:
            best = (key, cand, smooth)
    st = best[1] if best else step_edges(f, period=P)
    W, G = st["W"], st["G"]
    if W.size < min_tracks:
        return {"ok": False, "why": f"{W.size} tracks with two clean steps", "orient": orient,
                "clipped": float(np.mean(clip[x0:x1] >= 0.5))}
    Wm = float(np.median(W))
    Gm = float(np.median(G)) if G.size else math.nan
    if not math.isfinite(P):
        P = Wm + Gm
    return {"ok": True, "orient": orient, "W_px": Wm, "G_px": Gm, "P_px": P, "n": int(W.size),
            "WG_over_P": (Wm + Gm) / P, "smooth": best[2] if best else 0.8,
            "W_spread": float(np.std(W) / Wm), "clipped": float(np.mean(clip[x0:x1] >= 0.5)), "pixel": pixel,
            "W_m": Wm * pixel, "P_m": P * pixel, **info}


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
