"""ASIC: bond-pad side (strategy um-asic-pad.md) and M1-M4 track widths (strategy um-asic-mN-width.md).

Pad: find the square at a 200 um view, centre it, zoom to 1.6x its side, then fit the outer edge in 24 px strips
along all four sides (erf step + rim nuisance, edges.fit_step), fit a line per side, and report the mean distance
between opposite lines. Strips that cross the lead or anything else fail the fit checks and drop out.

Tracks (M1-M4): reworked on the live scored frames of 2026-12-17 (docs/LIVE_CALIBRATION.md). Find the window's four
bands by stripe orientation at a 300 um view, counting from the M1/M2 boundary; turn the scan so the band's tracks
run up and down; tune focus and exposure at a probe site; then read the width from the FIRST frame at two fresh
sites with measure/tracks.py, because the apparent width shrinks with beam dose.

The fake draws one wide track per level side by side, not the live window of H/V bands of periodic tracks, so the
track solver is checked on live crops (tests/test_measure_tracks.py, tests/test_asic_window.py) and in the sandbox.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

import numpy as np
from scipy import ndimage

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.measure import edges, opm, tracks
from microscopy.types import Result


def _tolerance(cid: str) -> float:
    from microscopy import challenges

    return float(challenges.spec_for(challenges.briefing(cid)).tolerance)


def _api():
    # the instrument helpers live in the package __init__; imported lazily to avoid a cycle
    from microscopy import measure as m

    return m


# ---- shared: bright components --------------------------------------------------------------------------------------

def _bright_mask(img: np.ndarray, frac: float = 0.35, smooth: float = 2.0) -> np.ndarray:
    a = ndimage.gaussian_filter(opm.as_float(img), smooth)
    bg = float(np.median(a))
    top = float(np.percentile(a, 99.5))
    return a > bg + frac * (top - bg)


# ---- pad ------------------------------------------------------------------------------------------------------------

@dataclass
class Square:
    cx: float
    cy: float
    side: float  # px, sqrt(area)


def find_square(img: np.ndarray, min_side_px: float = 15.0) -> Square | None:
    """Largest bright component that is square-ish: bbox aspect 0.85-1.15, fills >= 75 % of its bbox."""
    h, w = img.shape
    for frac in (0.35, 0.25, 0.15):
        m = ndimage.binary_opening(_bright_mask(img, frac), iterations=2)
        m = ndimage.binary_fill_holes(m)
        lab, _n = ndimage.label(m)
        best = None
        for i, sl in enumerate(ndimage.find_objects(lab), 1):
            comp = lab[sl] == i
            hh, ww = comp.shape
            area = float(comp.sum())
            if math.sqrt(area) < min_side_px or not 0.85 <= hh / ww <= 1.15 or area / (hh * ww) < 0.75:
                continue
            if sl[0].start == 0 or sl[1].start == 0 or sl[0].stop == h or sl[1].stop == w:
                continue
            if best is None or area > best[0]:
                cy, cx = ndimage.center_of_mass(comp)
                best = (area, Square(cx + sl[1].start, cy + sl[0].start, math.sqrt(area)))
        if best:
            return best[1]
    return None


def _square_angle(img: np.ndarray, sq: Square) -> float:
    """Edge orientation modulo 90 deg from the gradient structure (4-fold average), in radians, near 0."""
    a = ndimage.gaussian_filter(opm.as_float(img), 2.0)
    gy, gx = np.gradient(a)
    m2 = gx * gx + gy * gy
    z = np.sum(m2 * np.exp(4j * np.arctan2(gy, gx)))
    return float(np.angle(z) / 4)


def pad_frame(img: np.ndarray, pixel: float) -> dict:
    sq = find_square(img)
    if sq is None:
        return {"ok": False, "why": "no square"}
    a = opm.as_float(img)
    th = _square_angle(a, sq)
    h = sq.side / 2
    s = np.arange(-25.0, 25.01, 0.5)
    tt = np.arange(-12.0, 12.01, 1.0)
    offsets, slopes, counts = [], [], []
    for k in range(4):
        ang = th + k * math.pi / 2
        nrm = np.array([math.cos(ang), math.sin(ang)])
        tan = np.array([-nrm[1], nrm[0]])
        p0 = np.array([sq.cx, sq.cy]) + h * nrm
        us, ds = [], []
        for u in np.arange(-0.8 * h, 0.8 * h + 1e-9, 24.0):
            pts = p0[:, None, None] + u * tan[:, None, None] + s[None, :, None] * nrm[:, None, None] \
                + tt[None, None, :] * tan[:, None, None]
            v = ndimage.map_coordinates(a, [pts[1], pts[0]], order=1, mode="nearest").mean(axis=1)
            e, sig, _rms, ok = edges.fit_step(s, v, 0.0)
            if ok and abs(e) < 12 and 0.2 < sig < 7.9:
                us.append(u)
                ds.append(h + e)  # outward distance from the coarse centre
        if len(us) < 6:
            return {"ok": False, "why": f"side {k}: {len(us)} strips"}
        us, ds = np.array(us), np.array(ds)
        keep = np.ones(len(us), bool)
        for _ in range(3):
            c = np.polyfit(us[keep], ds[keep], 1)
            r = ds - np.polyval(c, us)
            mad = 1.4826 * float(np.median(np.abs(r[keep]))) + 1e-9
            new = np.abs(r) <= max(3 * mad, 0.5)
            if (new == keep).all():
                break
            keep = new
        offsets.append(float(c[1]))
        slopes.append(float(c[0]))
        counts.append(int(keep.sum()))
    sides = []
    for k in (0, 1):
        tilt = math.atan((slopes[k] - slopes[k + 2]) / 2)  # opposite sides: their tangents point opposite ways
        sides.append((offsets[k] + offsets[k + 2]) * math.cos(tilt))
    return {"ok": True, "sides_px": sides, "side_px": float(np.mean(sides)), "angle_deg": math.degrees(th),
            "strips": counts, "pixel": pixel, "D_coarse_px": sq.side}


def solve_pad(inst: Instrument) -> Result:
    m = _api()
    g = m.Gates()
    hfw = m.FOV_M["um-asic-pad"]
    m._set(inst, "pad search view", mag=0.127 / hfw, res=m.RES, dwell=1e-6)
    img, ro = m._frame(inst, "pad search frame")
    p = m._pixel(ro)
    sq = find_square(img)
    if sq is None:
        return Result({}, 0.0, "no square pad in the 200 um view")
    D0 = sq.side * p
    hfw = max(1.6 * D0, 40e-6)
    box = (slice(int(sq.cy - sq.side / 2), int(sq.cy + sq.side / 2)), slice(int(sq.cx - sq.side / 2),
                                                                          int(sq.cx + sq.side / 2)))
    m._centre_on_box(inst, box, ro, "centre the pad")
    m._set(inst, "pad measurement view", mag=0.127 / hfw, dwell=1.5e-6)
    frames = []
    for name in ("frame A", "frame B"):
        im, r = m._frame(inst, name)
        frames.append(pad_frame(im, m._pixel(r)))
    good = [f for f in frames if f.get("ok")]
    if not good:
        return Result({"value": D0}, 0.1, "strip fit failed: 200 um-view square size", debug={"frames": frames})
    vals = [f["side_px"] * f["pixel"] for f in good]
    value = float(np.mean(vals))
    f0 = good[0]
    tol = _tolerance("um-asic-pad")
    g.check("G4 strips", min(f0["strips"]) >= 8)
    g.check("G6 A/B", len(vals) == 2 and abs(vals[0] - vals[1]) / value <= tol / 4)
    g.check("G8 x vs y", abs(f0["sides_px"][0] - f0["sides_px"][1]) / f0["side_px"] <= tol / 3)
    g.check("G8 coarse", abs(D0 - value) / value <= 0.05)
    g.check("G9 plausible", 19e-6 <= value <= 243e-6)
    why = (f"pad side from strip edge fits on 4 sides ({min(f0['strips'])}+ strips each), x/y "
           f"{f0['sides_px'][0] * f0['pixel'] * 1e6:.2f}/{f0['sides_px'][1] * f0['pixel'] * 1e6:.2f} um; "
           f"gates failed: {g.failed() or 'none'}")
    return Result({"value": value}, g.confidence, why, debug={"frames": frames, "D0": D0, "gates": g.passed})


# ---- tracks (M1-M4): calibrated on the live scored frames of 2026-12-17, see docs/LIVE_CALIBRATION.md ----------------

WINDOW_HFW = 300e-6  # the whole stepped window (4 x ~48 um bands + the empty step) with its left edge in view
BAND_PRIOR = 48e-6  # band width prior (strategy, SAM log 20); live: 44.6-49.6 um
SITE_DY = 60e-6  # stage y between probe, A and B sites (window is ~390 um tall live): every measuring site is fresh
TRACK_PX = 24.0  # measuring view: px across one track (step edges ~0.2 px each -> ~1 % per frame)
MEASURE_DWELL_T = 5e-7  # 1/3 of the usual dwell: the apparent width shrinks with dose (M4: -40 nm per 7938x frame)
STRIP = 24


def orientation_scores(img: np.ndarray, strip: int = STRIP, block: int = 48) -> tuple[np.ndarray, np.ndarray]:
    """Per vertical strip: (V, H) = stripe contrast across x (column means per row block) and across y (row means).

    Row blocks keep drift shear from cancelling vertical stripes; a 3-row median removes the single-row scan streaks
    that otherwise look like horizontal stripes on every live frame.
    """
    a = ndimage.median_filter(np.asarray(img, np.float64), size=(3, 1))
    a = (a - np.median(a)) / (np.percentile(a, 99) - np.percentile(a, 1) + 1e-9)
    h, w = a.shape
    ns = w // strip
    V, H = np.zeros(ns), np.zeros(ns)
    for k in range(ns):
        c = a[:, k * strip:(k + 1) * strip]
        vs = []
        for r0 in range(0, h - block + 1, block):
            p = c[r0:r0 + block].mean(axis=0)
            vs.append(np.var(p - np.linspace(p[0], p[-1], p.size)))
        V[k] = np.median(vs)
        q = c.mean(axis=1)
        H[k] = np.var(q - ndimage.uniform_filter1d(q, 64))
    return V, H


def window_bands(img: np.ndarray, pixel: float, strip: int = STRIP) -> dict:
    """M1-M4 band spans (u0, u1) in px, anchored on the leftmost wide H->V boundary (the M1/M2 edge).

    No texture threshold: band texture differs ~10x between levels and the window can fill the view. Strips are
    labelled H or V, runs of one label give the bands; band width = median of interior runs near the prior. The
    window's own left border is a narrow V run, so both runs at the anchor must be >= 0.6 band wide.
    Checked on the live window views (M1 run frames 83-84, M2 run 86, M3 run 96): H, V, H, V every time.
    """
    V, H = orientation_scores(img, strip)
    isv = ndimage.median_filter((V > H).astype(float), 3, mode="nearest") > 0.5
    runs: list[list] = []
    for k, v in enumerate(isv):
        if runs and runs[-1][0] == bool(v):
            runs[-1][2] = k + 1
        else:
            runs.append([bool(v), k, k + 1])
    n = len(isv)
    inner = [(r[2] - r[1]) * strip * pixel for r in runs if r[1] > 0 and r[2] < n]
    near = [w for w in inner if 0.7 * BAND_PRIOR <= w <= 1.3 * BAND_PRIOR]
    Wb = float(np.median(near)) if near else BAND_PRIOR
    wk = Wb / pixel / strip  # band width in strips
    xb = None
    for a, b in itertools.pairwise(runs):
        if not a[0] and b[0] and (a[2] - a[1]) >= 0.6 * wk and (b[2] - b[1]) >= 0.6 * wk:
            xb = b[1] * strip
            break
    if xb is None:
        return {"ok": False, "why": "no wide H->V boundary", "runs": runs}
    wpx = Wb / pixel
    bands = [(xb + (k - 1) * wpx, xb + k * wpx) for k in range(4)]

    def orient(u0: float, u1: float) -> str:
        k0, k1 = int(max(0.0, u0) // strip), int(min(float(n * strip), u1) // strip)
        if k1 - k0 < 2:
            return "?"
        f = float(isv[k0:k1].mean())
        return "V" if f > 0.7 else ("H" if f < 0.3 else "?")

    orients = [orient(u0 + 0.15 * wpx, u1 - 0.15 * wpx) for u0, u1 in bands]
    return {"ok": True, "Wb": Wb, "xb": xb, "bands": bands, "orients": orients}


def _measure_site(inst: Instrument, what: str) -> dict:
    m = _api()
    img, ro = m._frame(inst, what)
    out = tracks.track_frame(img, m._pixel(ro), orient="V")  # the scan was turned so tracks run up and down
    trace.emit("measure", "track_site", params={k: out.get(k) for k in ("ok", "W_m", "P_m", "n", "W_spread",
                                                                          "clipped", "orient", "why")})
    return out


def solve_track(inst: Instrument, level: int) -> Result:
    """M-level track width on the live window (strategy um-asic-mN-width, reworked on live frames).

    1. srot/rot/tilt/beam shift 0; 300 um view centred where band 1's left edge should be in view; find the bands
       by orientation and take band `level` counted from the M1/M2 boundary (drift moves the window ~30 um per run,
       so stage coordinates alone do not identify a band). Identity gate: orientations H, V, H, V.
    2. Centre the band; srot so its tracks run up and down (width along the fast scan: slow-axis lengths carry the
       drift, M1 pitch read 2-4 % short along y).
    3. Probe site (y + SITE_DY): coarse pitch and width at 30 um, zoom to TRACK_PX px per track, focus on the track
       spectrum, fix the exposure (clipping fakes steps). All the dose of tuning lands here.
    4. Fresh site A: one frame, then a second for the shrink slope (audit). Fresh site B: one frame.
       value = mean of the two first frames.
    """
    from microscopy.measure import exposure

    m = _api()
    g = m.Gates()
    cid = f"um-asic-m{level}-width"
    tol = _tolerance(cid)
    want = "H" if level % 2 else "V"
    c0 = m._controls(inst)
    x0, y0 = float(c0["stageX"]), float(c0["stageY"])
    # band N centre ~ window left - (N - 0.5) * band; view centre ~ M1/M2 boundary + one band to the right
    xv = x0 - (2 - level) * BAND_PRIOR
    m._set(inst, "window view", srot=0.0, rot=0.0, tilt=0.0, bsX=0.0, bsY=0.0, stageX=xv,
           mag=0.127 / WINDOW_HFW, res=m.RES, dwell=m.FOCUS_DWELL)
    img, ro = m._frame(inst, "window frame")
    p = m._pixel(ro)
    wb = window_bands(img, p)
    trace.emit("measure", "window_bands", params={k: wb.get(k) for k in ("ok", "Wb", "xb", "orients", "why")})
    if not wb.get("ok"):
        return Result({}, 0.0, f"window bands not found ({wb.get('why')})", debug={"bands": wb})
    u0, u1 = wb["bands"][level - 1]
    pattern_ok = all(o in (e, "?") for o, e in zip(wb["orients"], "HVHV", strict=True))
    g.check("identity: bands H,V,H,V", pattern_ok and wb["orients"][level - 1] == want)
    uc = (u0 + u1) / 2
    xc = xv - (uc - 511.5) * p
    # 2. upright tracks: M1/M3 run along x at srot 0 -> turn the scan by pi/2
    srot = math.pi / 2 if want == "H" else 0.0
    m._set(inst, "probe site, tracks upright", stageX=xc, stageY=y0 + SITE_DY, srot=srot,
           mag=0.127 / 30e-6, dwell=m.FOCUS_DWELL)
    applied = float(m._controls(inst).get("srot", srot))
    if want == "H" and abs(applied - srot) > 0.05:  # out of range: the other quarter turn is just as upright
        m._set(inst, "tracks upright (other sign)", srot=-math.pi / 2)
    img, ro = m._frame(inst, "probe frame 30 um")
    pr = tracks.track_frame(img, m._pixel(ro), orient="V")
    if not pr.get("ok"):
        f = m.focus_ladder(inst, 3.0, 300.0)
        img, ro = m._frame(inst, "probe frame after focus")
        pr = tracks.track_frame(img, m._pixel(ro), orient="V")
        trace.emit("measure", "probe_focus", params=f)
    if not pr.get("ok"):
        return Result({}, 0.0, f"no tracks at the probe site ({pr.get('why')})", debug={"bands": wb, "probe": pr})
    W0, P0 = pr["W_m"], pr["P_m"]
    g.check("upright", tracks.orientation(img) == "V")
    # 3. measuring view, tuned at the probe site
    hfw = float(np.clip(1024 * W0 / TRACK_PX, 4e-6, 60e-6))
    m._set(inst, "measuring view (probe site)", mag=0.127 / hfw, dwell=MEASURE_DWELL_T)
    pmin, pmax = 0.6 * P0 / (hfw / 1024), 1.6 * P0 / (hfw / 1024)
    m.focus_ladder(inst, max(pmin, 3.0), pmax)
    img, ro = exposure.unclipped_frame(inst)
    tune = tracks.track_frame(img, m._pixel(ro), orient="V")
    # 4. fresh sites
    m._set(inst, "site A", stageY=y0)
    a1 = _measure_site(inst, "site A frame 1")
    a2 = _measure_site(inst, "site A frame 2 (shrink check)")
    m._set(inst, "site B", stageY=y0 - SITE_DY)
    b1 = _measure_site(inst, "site B frame 1")
    firsts = [f for f in (a1, b1) if f.get("ok") and f["W_spread"] <= 0.12]
    if not firsts:
        alt = [f for f in (a2, tune) if f.get("ok")]
        if not alt:
            return Result({"value": W0}, 0.1, "no track fits at the measuring sites: 30 um probe width",
                          debug={"bands": wb, "probe": pr, "sites": [a1, a2, b1]})
        firsts = alt
        g.check("first frames usable", False)
    vals = [f["W_m"] for f in firsts]
    value = float(np.mean(vals))
    _w0, slope = tracks.zero_dose([a1.get("W_m", math.nan), a2.get("W_m", math.nan)])
    f0 = firsts[0]
    g.check("G4 tracks", min(f["n"] for f in firsts) >= 4)
    g.check("G4 sampling", f0["W_px"] >= 12)
    g.check("G6 A/B", len(vals) == 2 and abs(vals[0] - vals[1]) / value <= tol / 2)
    g.check("G6 unclipped", max(f["clipped"] for f in firsts) <= 0.01)
    g.check("G7 spread", max(f["W_spread"] for f in firsts) <= 0.08)
    g.check("G8 pitch vs probe", abs(f0["P_m"] / P0 - 1) <= 0.05)
    g.check("G8 dose shrink < tol", not math.isfinite(slope) or abs(slope) / value <= tol)
    g.check("G9 duty", 0.15 <= value / f0["P_m"] <= 0.85)
    why = (f"M{level}: band {level} of H,V,H,V {''.join(wb['orients'])} (band {wb['Wb'] * 1e6:.0f} um); "
           f"first frames at fresh sites {', '.join(f'{v * 1e9:.0f}' for v in vals)} nm, pitch "
           f"{f0['P_m'] * 1e9:.0f} nm, shrink {slope * 1e9 if math.isfinite(slope) else 0:.0f} nm/frame; "
           f"gates failed: {g.failed() or 'none'}")
    return Result({"value": value}, g.confidence, why,
                  debug={"bands": wb, "probe": pr, "tune": tune, "sites": [a1, a2, b1], "W0": W0, "P0": P0,
                         "gates": g.passed})
