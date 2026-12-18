"""Band-width challenges on one row profile: um-pic-cladding (ratio) and um-tilt-height (sidewall projection).

Both read widths across straight bands. The profile is taken across the band direction (opm.line_angle), so the
bands need not be upright.

um-pic-cladding (strategy um-pic-cladding.md, package 11): the cladding window shows the oxide wall and the nitride
  block side by side, both standing on the buried oxide; the ratio is wall height / block height. Each band is fitted
  with the shared rim-box model (edges.fit_box). The nitride is the brighter band.
  Live, the window is a tilted cross-section and the heights need the tilt projection; the ratio of two heights at the
  same tilt cancels it, so the solver reports the ratio of projected sizes.

um-tilt-height (strategy um-tilt-height.md, package 10): at stage tilt t a vertical sidewall of height h projects
  to a band of width h sin t beside the finger's top edge, as long as the next finger does not hide its foot
  (h sin t < gap cos t). solve_tilt_height reads the band at two or three tilts where the floor beside it is seen
  and fits band = h sin t. Where no such band is found (the fake draws the band at the start tilt only) it falls back
  to the one-tilt reading at START_TILT, which is never confident.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.measure import edges, opm, sharpen
from microscopy.measure import refocus as refocus_mod
from microscopy.types import Result

START_TILT = 0.502395556013  # rad, the start state's tilt (docs/COMPETITION.md: "tilt ~0.5 rad")
STREAK_BOX = (8, 3)  # px (along, across the streaks): 8 rows cut pixel noise ~2.8x; streaks are longer than the wall band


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
    """Live layout: two step heights from tilted views (cladding.py). The offline fake draws the two bands side by
    side at no tilt: there the tilted wide view shows no window, and the flat two-band reading below runs."""
    from microscopy.measure import cladding

    m = _api()
    tilted = cladding.solve_tilted(inst)
    if tilted is not None:
        return tilted
    m._set(inst, "flat view", tilt=0.0, srot=0.0)
    return _solve_cladding_flat(inst)


def _solve_cladding_flat(inst: Instrument) -> Result:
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


def texture_sidewall_frame(img: np.ndarray, pixel: float) -> dict:
    """Sidewall band by its texture, for real frames where sidewall_frame finds no band.

    Sandbox seed 1 at the start tilt (2026-12-17): under each finger top lies a dark band with vertical streaks (the
    etched sidewall, row-to-row std ~22 of 255) and then a smooth dark strip (the trench floor, std ~8). The band runs
    from the top's edge (half level) to where the streaks stop (half way between the two std levels). Narrow gaps
    show no floor and are skipped. Not checked against a truth. Works on the 16-bit sandbox frames too (106.4 px).
    """
    best: dict = {"ok": False, "why": "no streaky band with a smooth floor beside it"}
    for a in (opm.as_float(img), opm.as_float(img).T):
        p = ndimage.gaussian_filter1d(np.median(a, axis=1), 1.0)
        # Streaks run down the wall, so average along them before taking the row std: on the scored-run frames
        # (2026-12-17, frames 21-22) pixel noise alone gave a flat std (75-90 % of its peak on tops, wall and all);
        # after averaging the wall reads 85-99 % and the tops 57 %, and the sandbox floor 15 % against the wall's 80-95 %.
        sd = ndimage.gaussian_filter1d(ndimage.uniform_filter(a, STREAK_BOX).std(axis=1), 1.5)
        mid = (np.percentile(p, 80) + np.percentile(p, 10)) / 2
        dark = p < mid
        top_sd = float(np.median(sd[~dark])) if (~dark).any() else 0.0  # the smooth finger tops: noise only
        lab, n = ndimage.label(dark)
        bands = []
        for i in range(1, n + 1):
            idx = np.flatnonzero(lab == i)
            y0, y1 = int(idx[0]), int(idx[-1])
            if y0 < 2 or y1 > len(p) - 3 or y1 - y0 < 30:
                continue
            k = max((y1 - y0) // 4, 4)
            head, tail = float(np.median(sd[y0 + 2:y0 + k])), float(np.median(sd[y1 - k:y1 - 2]))
            flip = tail > head  # streaks at the far end: the sidewall faces the other way
            seg_p, seg_s = (p[y0 - 1:y1 + 2], sd[y0 - 1:y1 + 2]) if not flip else (p[y0 - 1:y1 + 2][::-1],
                                                                                 sd[y0 - 1:y1 + 2][::-1])
            hi_s, lo_s = max(head, tail), min(head, tail)
            if hi_s < 1.6 * lo_s:
                if lo_s > 1.3 * top_sd and len(best.get("bands", [])) == 0:
                    # Streaks from one top to the next (scored run: 128 px, no smooth strip): the wall hides the floor,
                    # the band is the gap's projection g cos t and only bounds the height from below. 1.3: the scored
                    # run's wall / top std ratio was 1.5-1.7, a plain dark gap would read about 1.
                    best = {"ok": False, "why": "streaks fill the gap: no floor strip a quarter of the gap long, band / sin t "
                                                "is only a lower bound (needs a lower tilt)", "hidden_px": float(y1 - y0), "pixel": pixel}
                continue
            e0 = 1 - (mid - seg_p[1]) / (seg_p[0] - seg_p[1]) if seg_p[0] > mid > seg_p[1] else 1.0  # top's edge
            thr = (hi_s + lo_s) / 2
            below = np.flatnonzero(seg_s[k:] < thr)
            if below.size == 0:
                continue
            j = k + int(below[0])
            e1 = j - 1 + (seg_s[j - 1] - thr) / (seg_s[j - 1] - seg_s[j]) if seg_s[j - 1] > thr > seg_s[j] else float(j)
            floor = len(seg_p) - 1 - e1
            if e1 - e0 >= 15 and floor >= 4:
                bands.append({"width": float(e1 - e0), "floor": float(floor), "at": y0})
        if len(bands) > len(best.get("bands", [])):
            w = np.array([b["width"] for b in bands])
            best = {"ok": True, "bands": bands, "n_bands": len(bands), "band_px": float(np.median(w)),
                    "spread": float(np.std(w) / np.median(w)), "pixel": pixel, "method": "texture"}
    return best


WALL_BOX = (3, 5)  # px (down the wall, across the streaks) averaged before the row std: cuts pixel noise ~3.9x
WALL_MIN_PX = 10  # a finger top's bright rim alone reads as a 4-7 px run of high row std (sandbox seeds 1-3, tilt 0)
FLOOR_MIN_PX = 12  # smooth floor that must follow a band for its foot to count as seen (the rim run is 4-7 px)


def _cross(y: np.ndarray, i: int, thr: float) -> float:
    """Sub-pixel position where y crosses thr between samples i and i + 1."""
    d = y[i + 1] - y[i]
    return float(i + (thr - y[i]) / d) if d != 0 else i + 0.5


def wall_bands_frame(img: np.ndarray, pixel: float) -> dict:
    """Sidewall bands of fingers that run along the image rows (parallel to the tilt axis at srot = rot = 0).

    Sandbox soimems seeds 1-3, tilts 0.1-0.5 (2026-12-17): under each finger top the etched wall shows vertical
    streaks, so the standard deviation along a row is a box 2-4x the level of the tops and the floor (which are
    smooth). The box starts at the top's edge and ends at the wall's foot. Both ends are read where the row std
    crosses half way between the band's level and the level outside it, so blur moves neither.
    A band counts only if at least FLOOR_MIN_PX of smooth dark floor follow it: where the next finger's top follows
    directly, the foot is hidden behind that finger and the band is the gap's projection, not h sin t.
    """
    a = opm.as_float(img)
    lo, hi = np.percentile(a, [1, 99])
    a = (a - lo) / max(hi - lo, 1e-9)
    p = ndimage.gaussian_filter1d(np.median(a, axis=1), 1.0)
    sd = ndimage.uniform_filter(a, WALL_BOX).std(axis=1)
    base, peak = float(np.percentile(sd, 25)), float(np.percentile(sd, 97))
    if peak < 1.5 * base:
        return {"ok": False, "why": "no streaky band (row std is flat)", "bands": [], "hidden": 0, "pixel": pixel}
    on = ndimage.binary_closing(sd > base + 0.4 * (peak - base), np.ones(5))
    mid = (np.percentile(p, 85) + np.percentile(p, 10)) / 2  # between the finger tops and the floor
    bands, hidden = [], 0
    for y0, y1 in _runs(on, WALL_MIN_PX):
        if y0 < 8 or y1 > len(p) - FLOOR_MIN_PX - 4:
            continue  # the band or its floor leaves the frame
        level = float(np.median(sd[y0 + 2:y1 - 2]))
        nxt = np.flatnonzero(p[y1 + 2:] > mid)  # the next finger top
        floor_end = y1 + 2 + int(nxt[0]) if nxt.size else len(p)
        floor = floor_end - y1
        if floor < FLOOR_MIN_PX:
            hidden += 1
            continue
        out_s = float(np.median(sd[max(0, y0 - 14):y0 - 4]))  # on the top, clear of its rim
        out_e = float(np.median(sd[y1 + 3:min(floor_end, y1 + 3 + 30)]))
        if level < 1.5 * max(out_s, out_e):
            continue
        ts, te = (level + out_s) / 2, (level + out_e) / 2
        i = y0 + 2
        while i > 0 and sd[i] > ts:
            i -= 1
        j = y1 - 3
        while j < len(sd) - 2 and sd[j + 1] > te:
            j += 1
        start, end = _cross(sd, i, ts), _cross(sd, j, te)
        bands.append({"start": start, "end": end, "width": end - start, "floor": float(floor_end - end),
                      "contrast": level / max(out_s, out_e)})
    if not bands:
        return {"ok": False, "why": f"no wall band with floor beside it ({hidden} hidden)", "bands": [],
                "hidden": hidden, "pixel": pixel}
    w = np.array([b["width"] for b in bands])
    return {"ok": True, "bands": bands, "n_bands": len(bands), "hidden": hidden, "band_px": float(np.median(w)),
            "spread": float(np.std(w) / np.median(w)), "floor_px": float(np.median([b["floor"] for b in bands])),
            "pixel": pixel, "method": "wall std"}



def _solve_start_tilt(inst: Instrument, note: str = "") -> Result:
    """One tilt (the start tilt), h = band / sin t: the path before the tilt series, kept for scenes where the series
    finds no wall band (the fake draws the band at the start tilt only). Never confident: one tilt cannot tell a
    visible foot from one hidden behind the next finger."""
    m = _api()
    g = m.Gates()
    tol = 0.03
    hfw = m.FOV_M["um-tilt-height"]
    # srot back to 0: in the scored run the agent left srot = -1.51 rad, and every later solver frame had the fingers
    # 3-4 degrees off the image axes, where a row profile smears the band ends.
    m._set(inst, "sidewall view", tilt=START_TILT, srot=0.0, mag=0.127 / hfw, res=m.RES, dwell=1.5e-6)
    t = float(m._control(inst, "tilt"))  # as the set reported it (clamped to the range), else read
    frames = []
    for name in ("frame A", "frame B"):
        img, ro = m._frame(inst, name)
        f = sidewall_frame(img, m._pixel(ro))
        frames.append(f if f.get("ok") else texture_sidewall_frame(img, m._pixel(ro)))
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
    g.check("band by its edges", f0.get("method") != "texture")  # texture band: untested against a truth
    trace.emit("measure", "tilt-height", params={"tilt": t, "bands": f0["n_bands"]})
    why = (f"{note}sidewall band {f0['band_px']:.1f} px at tilt {t:.4f} rad on {f0['n_bands']} edge(s), "
           f"h = band / sin t; gates failed: {g.failed()}")
    return Result({"value": value}, g.confidence, why, debug={"frames": frames, "tilt": t, "gates": g.passed})


SERIES_T0 = 0.20  # rad, first tilt of the series: sandbox seeds 1-3 show wall and floor here (floor 0.5-0.7 of the gap)
SERIES_TMAX = 0.35  # rad: seed 2 read 4 % low at 0.40 and 14 % low at 0.50 (band contrast 3.0 and 1.6, 5.6 at 0.20)
SERIES_FLOOR = 0.25  # the floor left at a tilt must be this fraction of the band + floor seen at SERIES_T0


def _top_tilt(band_px: float, floor_px: float, t0: float) -> float:
    """Largest tilt <= SERIES_TMAX at which the predicted floor (g cos t - h sin t) is still SERIES_FLOOR of the gap
    projection seen at t0. floor_px is a lower bound there (it stops at the first bright row), so this errs low."""
    gap = band_px + floor_px
    for t in np.arange(SERIES_TMAX, t0, -0.01):
        if gap * math.cos(t) / math.cos(t0) - band_px * math.sin(t) / math.sin(t0) >= SERIES_FLOOR * gap:
            return float(round(t, 2))
    return t0


def fit_height(tilts: list[float], bands_m: list[float]) -> tuple[float, float]:
    """Least-squares h of band = h sin t through the origin, and the rms residual relative to the mean band."""
    s, b = np.sin(np.asarray(tilts, float)), np.asarray(bands_m, float)
    h = float((s * b).sum() / (s * s).sum())
    return h, float(np.sqrt(np.mean((b - h * s) ** 2)) / b.mean())


def solve_tilt_height(inst: Instrument) -> Result:
    """Tilt series: wall band at two or three tilts where the floor beside the wall is seen, h from band = h sin t.

    WHY: one tilt cannot tell whether the wall's foot is seen. At tilt t the wall shows h sin t of itself only while
    that is less than the gap's projection g cos t; past it the next finger hides the foot and band / sin t is a
    lower bound. The scored answer 12.467 um (one frame at 0.5024 rad, not stigmated) was rejected.
    Sandbox soimems, 2026-12-17: seed 1 reads 11.75 / 11.78 / 11.65 um at 0.20 / 0.25 / 0.30 rad, seed 2 10.15 /
    10.14 / 10.06 um, so h sin t holds where the floor is seen. No truth is known for either.
    HOW: srot = 0 puts the fingers along the rows, parallel to the tilt axis (sandbox seeds 1-3 and the scored scene,
    rot = 0). Refocus (focus + stigY) at SERIES_T0, where the wall streaks give edges across the fingers' own.
    stigX is not touched: a sweep of it scored by align.focus.edge_score found no peak at the value autoStig sets
    (seed 2: -0.06 against -0.32), and with stigX off the readings come out 1-2.5 % shorter (seed 2: 9.78-9.92 um
    against 10.02-10.05 um after autoStig). That is inside the 3 % tolerance but takes most of it.
    Tilts SERIES_T0, the top tilt that keeps SERIES_FLOOR of the gap as floor (<= SERIES_TMAX), and their mean.
    The view is not zoomed onto one band: a layer under ~8 um gives a band under 60 px and fails the sampling gate.
    """
    m = _api()
    g = m.Gates()
    tol = 0.03
    hfw = m.FOV_M["um-tilt-height"]
    m._set(inst, "wall view at the first tilt", tilt=SERIES_T0, srot=0.0, mag=0.127 / hfw, res=m.RES, dwell=1.5e-6)
    t0 = float(m._control(inst, "tilt"))
    try:
        refocus_mod.refocus(inst)
    except Exception as e:  # a failed refocus must not stop the reading; the gates judge the frames
        if sharpen.budget_spent(e):
            raise
        trace.emit("measure", "tilt_refocus_failed", params={"error": f"{type(e).__name__}: {e}"})
    known = m._KNOWN.get(id(inst))
    if known is not None:
        known.values, known.full = {}, False  # refocus set focus, stigY and the view outside _set
    img, ro = m._frame(inst, f"wall frame at tilt {t0:.2f}")
    f0 = wall_bands_frame(img, m._pixel(ro))
    if not f0["ok"]:
        return _solve_start_tilt(inst, f"no wall band at tilt {t0:.2f} ({f0['why']}): start-tilt reading; ")
    t_hi = _top_tilt(f0["band_px"], f0["floor_px"], t0)
    tilts = [t0] if t_hi - t0 < 0.04 else [t0, round((t0 + t_hi) / 2, 3), t_hi]
    if len(tilts) == 1:
        tilts = [round(t0 - 0.06, 3), t0]  # the floor closes just above t0: take the second tilt below it
    readings = []
    for t in tilts:
        f = f0
        if t != t0:
            m._set(inst, f"tilt {t:.3f}", tilt=t)
            img, ro = m._frame(inst, f"wall frame at tilt {t:.3f}")
            f = wall_bands_frame(img, m._pixel(ro))
        if f["ok"]:
            readings.append({"tilt": float(t), "band_px": f["band_px"], "band_m": f["band_px"] * f["pixel"],
                             "floor_px": f["floor_px"], "n_bands": f["n_bands"], "hidden": f["hidden"],
                             "spread": f["spread"], "h": f["band_px"] * f["pixel"] / math.sin(t),
                             "contrast": float(np.median([b["contrast"] for b in f["bands"]]))})
        trace.emit("measure", "tilt_series_frame", params={"tilt": float(t), "ok": f["ok"], "why": f.get("why", ""),
                                                           **({} if not f["ok"] else readings[-1])})
    if not readings:
        return Result({}, 0.0, "tilt series: no wall band with floor beside it at any tilt", debug={"first": f0})
    value, resid = fit_height([r["tilt"] for r in readings], [r["band_m"] for r in readings])
    hs = [r["h"] for r in readings]
    spread = (max(hs) - min(hs)) / value
    g.check("two tilts or more", len(readings) >= 2)
    g.check("tilts agree", len(readings) >= 2 and spread <= tol * 2 / 3)
    g.check("G4 sampling", max(r["band_px"] for r in readings) >= 60)
    g.check("G7 bands agree", all(r["n_bands"] < 2 or r["spread"] <= tol for r in readings))
    g.check("every tilt read", len(readings) == len(tilts))
    g.check("G9 plausible", 1e-6 <= value <= 60e-6)
    conf = g.confidence if g.passed["two tilts or more"] and g.passed["tilts agree"] else min(g.confidence, 0.3)
    trace.emit("measure", "tilt-height", params={"tilts": [r["tilt"] for r in readings], "h_um": [h * 1e6 for h in hs],
                                                 "value_um": value * 1e6, "spread": spread, "resid": resid})
    per = ", ".join(f"{r['tilt']:.3f} rad: {r['band_px']:.1f} px -> {r['h'] * 1e6:.3f} um (floor {r['floor_px']:.0f} px)"
                    for r in readings)
    why = (f"tilt series, band = h sin t through the origin: {per}; spread {spread * 100:.1f} %, fit residual "
           f"{resid * 100:.1f} %; gates failed: {g.failed() or 'none'}")
    return Result({"value": value}, conf, why, debug={"readings": readings, "tilts": tilts, "spread": spread,
                                                      "resid": resid, "gates": g.passed})
