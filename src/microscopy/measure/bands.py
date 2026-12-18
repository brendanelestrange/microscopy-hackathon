"""Band-width challenges on one row profile: um-pic-cladding (ratio) and um-tilt-height (sidewall projection).

Both read widths across straight bands. The profile is taken across the band direction (opm.line_angle), so the
bands need not be upright.

um-pic-cladding (strategy um-pic-cladding.md, package 11): the cladding window shows the oxide wall and the nitride
  block side by side, both standing on the buried oxide; the ratio is wall height / block height. Each band is fitted
  with the shared rim-box model (edges.fit_box). The nitride is the brighter band.
  Live, the window is a tilted cross-section and the heights need the tilt projection; the ratio of two heights at the
  same tilt cancels it, so the solver reports the ratio of projected sizes.

um-tilt-height (strategy um-tilt-height.md, package 10): at stage tilt t a vertical sidewall of height h projects
  to a band of width h sin t beside the finger's top edge. The solver sets t = START_TILT (the instrument's start tilt,
  a tilt it is known to reach without a touch alarm), finds a finger edge with a sidewall band whose far end shows
  against the background, fits both ends (edges.fit_halfrim_step) and reports h = band / sin t. The strategy's tilt series
  (several t, slope of band vs sin t) is not built: the fake draws the band at the start tilt only.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.measure import edges, opm, sharpen
from microscopy.types import Result

START_TILT = 0.502395556013  # rad, the start state's tilt (docs/COMPETITION.md: "tilt ~0.5 rad")


def _api():
    from microscopy import measure as m

    return m


def _profile(img: np.ndarray) -> tuple[float, np.ndarray]:
    a = opm.as_float(img)
    phi, _ = opm.line_angle(a, 6, 600)
    return phi, opm.sheared_profile(a, phi, reducer=np.median)


def _runs(on: np.ndarray, min_len: int = 4) -> list[tuple[int, int]]:
    d = np.diff(np.r_[0, on.astype(int), 0])
    return [(int(a), int(b)) for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1), strict=True)
            if b - a >= min_len]


# ---- um-pic-cladding ------------------------------------------------------------------------------------------------

def cladding_frame(img: np.ndarray, pixel: float) -> dict:
    phi, f = _profile(img)
    g = ndimage.gaussian_filter1d(f, 2.0)
    bg, top = np.percentile(g, 5), np.percentile(g, 99.5)
    runs = sorted(_runs(g > bg + 0.3 * (top - bg)), key=lambda r: r[1] - r[0], reverse=True)[:2]
    if len(runs) < 2:
        return {"ok": False, "why": f"{len(runs)} bands"}
    runs.sort()
    gap = runs[1][0] - runs[0][1]
    fits, levels = [], []
    for k, (a, b) in enumerate(runs):
        m = 0.45 * gap
        lo = int(max(0, (a - m) if k == 1 else a - max(m, 0.3 * (b - a))))
        hi = int(min(f.size, (b + m) if k == 0 else b + max(m, 0.3 * (b - a))))
        fit = edges.fit_box(np.arange(lo, hi, dtype=float), f[lo:hi], float(a), float(b))
        if not fit.ok:
            return {"ok": False, "why": f"band {k} fit failed"}
        fits.append(fit)
        mid = (a + b) // 2
        q = max((b - a) // 4, 1)
        levels.append(float(np.median(f[mid - q:mid + q + 1])))
    cos = math.cos(phi)
    ni = int(np.argmax(levels))  # nitride = brighter band
    ox = 1 - ni
    w_ox, w_ni = fits[ox].width * cos, fits[ni].width * cos
    return {"ok": True, "ratio": w_ox / w_ni, "oxide_px": w_ox, "nitride_px": w_ni, "W_px": w_ni,
            "sigma_px": float(max(fits[0].sigma, fits[1].sigma)), "level_ratio": min(levels) / max(levels),
            "centre_px": (runs[0][0] + runs[1][1]) / 2, "span_px": runs[1][1] - runs[0][0], "phi_deg": math.degrees(phi),
            "pixel": pixel}


def solve_cladding(inst: Instrument) -> Result:
    m = _api()
    g = m.Gates()
    tol = 0.04
    hfw = m.FOV_M["um-pic-cladding"]
    m._set(inst, "20 um view", mag=0.127 / hfw, res=m.RES, dwell=1e-6)
    img, ro = m._frame(inst, "cladding find frame")
    f0 = cladding_frame(img, m._pixel(ro))
    if not f0.get("ok"):
        return Result({}, 0.0, f"cladding bands not found ({f0.get('why')})", debug={"find": f0})
    c = f0["centre_px"]
    box = (slice(380, 388), slice(int(c) - 4, int(c) + 4))
    if m._centre_on_box(inst, box, ro, "centre the two bands", dead_frac=0.0):
        img, ro = m._frame(inst, "centred band frame")
        fc = cladding_frame(img, m._pixel(ro))  # once (it was computed twice)
        f0 = fc if fc.get("ok") else f0
    # Tune at 20 um first: at the zoomed view align's leftover focus error (up to 65 um on the fake) is ~17 px of blur,
    # where a box fit's sigma no longer tracks blur (see duty.py).
    tuned, _ = sharpen.sharpen(inst, f0, cladding_frame, tol) if f0.get("ok") else ([], f0)
    span_m = f0["span_px"] * f0["pixel"]
    hfw = float(np.clip(1.6 * span_m, 4e-6, 20e-6))
    m._set(inst, "band view", mag=0.127 / hfw, dwell=1.5e-6)
    img, ro = m._frame(inst, "frame A")
    fa = cladding_frame(img, m._pixel(ro))
    t2, fa = sharpen.sharpen(inst, fa, cladding_frame, tol)
    frames = [fa]
    if not sharpen.spent(t2):  # budget spent while tuning: answer from fa alone
        img, ro = m._frame(inst, "frame B")
        frames.append(cladding_frame(img, m._pixel(ro)))
    good = [f for f in frames if f.get("ok")]
    if not good:
        return Result({}, 0.0, f"band fits failed ({frames[0].get('why')})", debug={"frames": frames})
    vals = [f["ratio"] for f in good]
    value = float(np.mean(vals))
    f1 = good[0]
    g.check("G4 sampling", f1["nitride_px"] >= 40)
    g.check("G5 blur", f1["sigma_px"] <= max(3.0, 2 * tol * f1["W_px"]))
    g.check("G6 A/B", len(vals) == 2 and abs(vals[0] - vals[1]) / value <= tol / 4)
    g.check("identity: levels differ", f1["level_ratio"] <= 0.85)
    g.check("G9 plausible", 0.5 <= value <= 10)
    trace.emit("measure", "cladding", params={"hfw_um": hfw * 1e6, "tuned": tuned + t2})
    why = (f"oxide {f1['oxide_px']:.1f} px / nitride {f1['nitride_px']:.1f} px (brighter band = nitride), rim-box fits "
           f"at {hfw * 1e6:.1f} um; gates failed: {g.failed() or 'none'}")
    return Result({"value": value}, g.confidence, why, debug={"frames": frames, "tuned": tuned + t2,
                                                              "gates": g.passed})


# ---- um-tilt-height -------------------------------------------------------------------------------------------------

def sidewall_frame(img: np.ndarray, pixel: float) -> dict:
    """Bands of mid level that start at a finger's edge; keep those whose far end meets background, not a finger."""
    phi, f = _profile(img)
    g = ndimage.gaussian_filter1d(f, 2.0)
    bg, top = np.percentile(g, 2), np.percentile(g, 99)
    lvl = np.where(g > bg + 0.8 * (top - bg), 2, np.where(g > bg + 0.3 * (top - bg), 1, 0))
    # run-length encode the 3-level profile
    cuts = np.flatnonzero(np.diff(lvl)) + 1
    segs = [(int(a), int(b), int(lvl[a])) for a, b in zip(np.r_[0, cuts], np.r_[cuts, lvl.size], strict=True)]
    # A finger's edge to background passes through the middle level over a blur ramp of a few px: drop middle runs
    # shorter than 12 px (fake: ramps 3-8 px, sidewall bands >= 98 px at 49 nm/px) and merge what touches.
    segs = [s for s in segs if s[2] != 1 or s[1] - s[0] >= 12]
    merged: list[tuple[int, int, int]] = []
    for a, b, lv in segs:
        if merged and merged[-1][2] == lv:
            merged[-1] = (merged[-1][0], b, lv)
        elif merged:
            merged[-1] = (merged[-1][0], a, merged[-1][2])
            merged.append((a, b, lv))
        else:
            merged.append((a, b, lv))
    segs = merged
    bands, hidden = [], 0
    for i in range(2, len(segs) - 1):
        # background, a finger, then the band, rightwards. A finger that the band itself passes over (band on its
        # left) is not an origin: counting from it gave a partial band (fake: -26 to -33 %).
        if segs[i - 2][2] != 0 or segs[i - 1][2] != 2 or segs[i][2] != 1:
            continue
        j = i
        while j + 1 < len(segs) and segs[j + 1][2] != 0:
            j += 1
        if j + 1 >= len(segs):
            continue  # band runs out of the frame
        if segs[j][2] != 1:
            hidden += 1  # the band's far end lies under the next finger: not visible
            continue
        start, end = float(segs[i][0]), float(segs[j][1])
        w0, w1 = int(max(0, start - 12)), int(min(f.size, start + 12))
        es, ss, _, oks = edges.fit_halfrim_step(np.arange(w0, w1, dtype=float), f[w0:w1], start)
        gap = segs[j + 1]
        if gap[1] - gap[0] < 24 and j + 2 < len(segs) and segs[j + 2][2] == 2:
            # band ends in a narrow gap just before the next finger: fit band | gap | finger together
            w0, w1 = int(max(0, end - 12)), int(min(f.size, gap[1] + 12))
            ee, se, oke = _fit_gap(np.arange(w0, w1, dtype=float), f[w0:w1], end, float(gap[1]))
        else:
            w0, w1 = int(max(0, end - 12)), int(min(f.size, end + 12))
            ee, se, _, oke = edges.fit_halfrim_step(np.arange(w0, w1, dtype=float), f[w0:w1], end)
        if oks and oke:
            bands.append({"start": es, "end": ee, "width": (ee - es) * math.cos(phi), "sigma": max(ss, se)})
    if not bands:
        return {"ok": False, "why": f"no band with a visible end ({hidden} hidden)"}
    w = np.array([b["width"] for b in bands])
    W = float(np.median(w))
    return {"ok": True, "band_px": W, "W_px": W, "n_bands": len(bands), "hidden": hidden,
            "spread": float(np.std(w) / W), "sigma_px": float(np.median([b["sigma"] for b in bands])),
            "phi_deg": math.degrees(phi), "pixel": pixel, "bands": bands}


def _fit_gap(s: np.ndarray, v: np.ndarray, e1: float, e2: float) -> tuple[float, float, bool]:
    """Level L1 for s < e1, background B between, level L2 for s > e2, one blur sigma: returns (e1, sigma, ok)."""
    from scipy import optimize

    def model(q):
        B, L1, L2, a, b, sig = q
        return B + (L1 - B) * edges._phi((a - s) / sig) + (L2 - B) * edges._phi((s - b) / sig)

    p0 = [float(v.min()), float(v[: max(3, int(e1 - s[0]) - 2)].mean()), float(v[-6:].mean()), e1, e2, 1.5]
    lo = [-np.inf, -np.inf, -np.inf, e1 - 8, e2 - 8, 0.2]
    hi = [np.inf, np.inf, np.inf, e1 + 8, e2 + 8, 8.0]
    try:
        r = optimize.least_squares(lambda q: model(q) - v, p0, bounds=(lo, hi), x_scale="jac")
    except ValueError:
        return e1, math.nan, False
    B, L1, _, a, b, sig = r.x
    return float(a), float(sig), bool(r.success and L1 > B and b > a)


def solve_tilt_height(inst: Instrument) -> Result:
    m = _api()
    g = m.Gates()
    tol = 0.03
    hfw = m.FOV_M["um-tilt-height"]
    m._set(inst, "sidewall view", tilt=START_TILT, mag=0.127 / hfw, res=m.RES, dwell=1.5e-6)
    t = float(m._control(inst, "tilt"))  # as the set reported it (clamped to the range), else read
    frames = []
    for name in ("frame A", "frame B"):
        img, ro = m._frame(inst, name)
        frames.append(sidewall_frame(img, m._pixel(ro)))
    good = [f for f in frames if f.get("ok")]
    if not good or abs(math.sin(t)) < 0.1:
        return Result({}, 0.0, f"no sidewall band ({frames[0].get('why')}), tilt {t:.3f}", debug={"frames": frames})
    vals = [f["band_px"] * f["pixel"] / math.sin(t) for f in good]
    # Median over every band of both frames: one mis-paired band (fake seed 4 end to end: 193.5 px beside three at
    # 159-160 px) then cannot move the answer, as the mean of per-frame medians did (+7 %).
    pooled = [b["width"] * f["pixel"] / math.sin(t) for f in good for b in f["bands"]]
    value = float(np.median(pooled))
    f0 = good[0]
    g.check("G4 sampling", f0["band_px"] >= 40)
    g.check("G6 A/B", len(vals) == 2 and abs(vals[0] - vals[1]) / value <= tol / 4)
    g.check("G7 bands agree", f0["n_bands"] < 2 or f0["spread"] <= tol / 2)
    g.check("G9 plausible", 1e-6 <= value <= 60e-6)
    g.check("single tilt", False)  # no tilt series: h = band / sin t assumes a vertical sidewall
    trace.emit("measure", "tilt-height", params={"tilt": t, "bands": f0["n_bands"]})
    why = (f"sidewall band {f0['band_px']:.1f} px at tilt {t:.4f} rad on {f0['n_bands']} edge(s), h = band / sin t; "
           f"gates failed: {g.failed()}")
    return Result({"value": value}, g.confidence, why, debug={"frames": frames, "tilt": t, "gates": g.passed})
