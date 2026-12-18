"""um-pic-cladding, live layout: two step heights from tilted views (oxide wall / nitride block).

Layout (sandbox photonic seeds 1-3 and the scored scene, 2026-12-17): a recessed rectangular window ~120 x 60 um
whose rim is the oxide wall, with a bright rectangular block ~40 x 26 um in the middle, both standing on the window
floor (the buried oxide). Top-down neither height shows.

Tilted view: at stage tilt t (axis = image x at srot 0) a wall of height H shows as a band H sin t wide along the
edges parallel to the tilt axis, on the side that faces the viewer: the block's lower edge (larger v at srot 0) and
the window's upper edge. The opposite edges show a rim line only. Across such an edge the profile reads
    floor level | dark foot line | wall face | bright rim line | top level
and the band is the distance from the foot line to the rim line, both fitted (band_frame). The same definition is used
for wall and block at the same magnification and tilt, and the ratio of the two bands cancels sin t.

Evidence for the definition (sandbox seed 1, autofocused, 6.2 nm/px): wall 856 nm at t = 0.5 and 521 nm at t = 0.3,
block 223 nm and 136 nm: both scale as sin t (1.64 against 1.62), so neither holds a fixed-width edge artefact, and
the ratio is 3.83 at both tilts.

The inner darker rectangle with a bright rim seen inside the block on the scored frames is not a specimen step: it is
the footprint of an earlier high-magnification scan (20 x 15 um = the 6350x frame taken there before; a 30 x 22 um one
appears beside the block after a 4233x refocus elsewhere; sandbox frames taken before any zoom show a plain block).

Frames are read at srot = pi / 2 so the band crosses image columns: at srot 0 the frame carries row noise (line to
line level jumps of +-30 % of the band contrast) across the very direction to be measured.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import ndimage, optimize

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.types import Result

WIDE_MAG = 400.0  # 317 um view: the window (120 um) stays in view after the tilt shift (40 um on seed 1 at 0.5 rad)
EDGE_MAG = 3000.0  # 42 um view to pin one edge to ~0.1 um before the zoom
BAND_MAG = 25000.0  # 5 nm/px: block band (scored scene ~0.17 um, seed 1 0.22 um) 34-45 px, wall band 115-175 px
TILTS = (0.502395556013, 0.35)  # the start tilt (known safe) and a lower one for the self-check
MIN_BAND_PX = 30.0
AGREE = 0.04  # the two tilts' ratios must agree within the challenge tolerance
MARGIN_PX = 100  # the frame's first ~70 columns are brighter than the rest (every band frame, both seeds)
FIT_PAD_PX = 70  # ~7 blur sigma of floor and top beside the band; wider took in a scan footprint's rim 136 px off (seed 2)
SEARCH_PX = 300  # foot line is looked for within this many px left of the rim line (wall band <= 180 px at BAND_MAG)


def _phi(z):
    from scipy.special import ndtr

    return ndtr(z)


def _model(x, q):
    """floor F | foot dip (depth a) at xf | face P | rim (height b) at xt | top T; one blur sigma."""
    F, P, T, a, b, xf, xt, sig = q
    zf, zt = (x - xf) / sig, (x - xt) / sig
    return F + (P - F) * _phi(zf) + (T - P) * _phi(zt) - a * np.exp(-0.5 * zf ** 2) + b * np.exp(-0.5 * zt ** 2)


def band_profile(img: np.ndarray) -> np.ndarray:
    """Column profile (median over the rows, frame margins dropped), scaled to 0..1 of the uint16 range."""
    a = np.asarray(img, dtype=float)
    a = a / (65535.0 if a.max() > 255 else 255.0)
    return np.median(a[40:-40], axis=0)


LINE_MEDIAN_PX = 61  # running median that keeps level steps and removes lines up to ~30 px wide (lines here: ~21 px)


def _seeds(p: np.ndarray) -> tuple[int, int] | None:
    """(foot, rim) columns, floor on the left: the bright narrow line with the darkest narrow line within SEARCH_PX on
    its left. Narrow = the 4 px smoothed profile minus its running median, which is zero on a level step (a scan
    footprint's border, the block top against the floor) and has no side lobes beside a line. The plain minimum left
    of the rim was the darker floor inside a footprint 300 px away on seed 2, and a smoothed-difference detector put
    the foot in the rim's own negative lobe."""
    n, m = p.size, MARGIN_PX
    g = ndimage.gaussian_filter1d(p, 4.0)
    line = g - ndimage.median_filter(g, LINE_MEDIAN_PX, mode="nearest")
    low = ndimage.minimum_filter1d(line, SEARCH_PX, origin=SEARCH_PX // 2 - 1)  # min over the SEARCH_PX columns to the left
    xt = int(np.argmax((line - low)[m:n - m])) + m
    lo = max(m, xt - SEARCH_PX)
    if xt - lo < 12:
        return None
    return int(np.argmin(line[lo:xt])) + lo, xt


def _fit_side(p: np.ndarray, sig_fixed: float | None) -> dict:
    """Fit with the floor on the left of the rim. p: column profile."""
    n = p.size
    g = ndimage.gaussian_filter1d(p, 4.0)
    seeds = _seeds(p)
    if seeds is None:
        return {"ok": False, "why": "rim at the frame edge"}
    xf0, xt0 = seeds
    w0, w1 = max(0, xf0 - FIT_PAD_PX), min(n, xt0 + FIT_PAD_PX)
    x = np.arange(w0, w1, dtype=float)
    v = p[w0:w1]
    F0, T0 = float(np.median(p[w0:max(w0 + 5, xf0 - 30)])), float(np.median(p[min(w1 - 5, xt0 + 30):w1]))
    mid = p[xf0:xt0 + 1]
    P0 = float(np.median(mid)) if mid.size > 40 else float(min(F0, T0))
    d = xt0 - xf0
    q0 = [F0, P0, T0, max(F0 - g[xf0], 1e-3), max(g[xt0] - T0, 1e-3), float(xf0), float(xt0), 8.0]
    rng = float(v.max() - v.min()) + 1e-6
    lv0, lv1 = float(v.min()) - 0.1 * rng, float(v.max()) + 0.1 * rng  # levels stay inside what the profile shows
    lo_b = [lv0, lv0, lv0, 0, 0, xf0 - 0.5 * d - 10, xt0 - 0.5 * d - 10, 1.0]
    hi_b = [lv1, lv1, lv1, 2 * rng, 2 * rng, xf0 + 0.5 * d + 10, xt0 + 0.5 * d + 10, 40.0]
    q0[:3] = [float(np.clip(t, lv0, lv1)) for t in q0[:3]]
    q0[3], q0[4] = min(q0[3], 2 * rng), min(q0[4], 2 * rng)
    if sig_fixed is not None:
        q0[7], lo_b[7], hi_b[7] = sig_fixed, sig_fixed * 0.999, sig_fixed * 1.001
    try:
        r = optimize.least_squares(lambda q: _model(x, q) - v, q0, bounds=(lo_b, hi_b), x_scale="jac")
    except ValueError as e:
        return {"ok": False, "why": f"fit raised {e}"}
    F, P, T, a, b, xf, xt, sig = (float(t) for t in r.x)
    resid = float(np.sqrt(np.mean(r.fun ** 2)))
    contrast = a + b
    ok = bool(r.success and xt > xf and a > 0 and b > 0 and resid < 0.35 * contrast)
    return {"ok": ok, "band_px": xt - xf, "foot_px": xf, "rim_px": xt, "sigma_px": sig, "resid": resid,
            "contrast": contrast, "levels": (F, P, T), "why": "" if ok else "fit does not describe a foot and a rim"}


def band_frame(img: np.ndarray, pixel: float, sig_fixed: float | None = None, floor_left: bool | None = None) -> dict:
    """Band (foot line to rim line, px along image x) in a frame holding one wall edge upright.

    floor_left: the floor lies left of the rim (True at srot = +pi/2 on this instrument, all sandbox frames); None
    tries both orientations."""
    p = band_profile(img)
    fits = []
    for flip in ((False, True) if floor_left is None else (not floor_left,)):
        f = _fit_side(p[::-1] if flip else p, sig_fixed)
        f["flip"] = flip
        fits.append(f)
    good = [f for f in fits if f["ok"]]
    if not good:
        return {"ok": False, "why": fits[0]["why"], "pixel": pixel}
    f = max(good, key=lambda t: t["contrast"] / t["resid"])
    return {**f, "pixel": pixel, "band_m": f["band_px"] * pixel}


def band_extrema(img: np.ndarray, smooth: float = 3.0) -> float | None:
    """Second reading of the same band, without a model: darkest point of the foot line to brightest point of the rim
    line on the lightly smoothed profile (parabola through three samples each). Reads within 2 % of the fit when the
    band is >= 3.5 blur sigma; shorter bands read long, as the two lines' flanks overlap."""
    p = band_profile(img)
    g = ndimage.gaussian_filter1d(p, smooth)
    seeds = _seeds(p)  # floor left of the rim (srot = +pi/2)
    if seeds is None:
        return None
    r = 10  # the seeds come from a 4 px smoothing: the extremum of the 3 px one lies within a few px
    xf = int(np.argmin(g[seeds[0] - r:seeds[0] + r + 1])) + seeds[0] - r
    xt = int(np.argmax(g[seeds[1] - r:seeds[1] + r + 1])) + seeds[1] - r

    def vertex(i: int) -> float:
        d = g[i - 1] - 2 * g[i] + g[i + 1]
        return i + (0.5 * (g[i - 1] - g[i + 1]) / d if d else 0.0)

    return abs(vertex(xt) - vertex(xf))


def _runs(on: np.ndarray) -> list[tuple[int, int]]:
    d = np.diff(np.r_[0, on.astype(int), 0])
    return list(zip(np.flatnonzero(d == 1).tolist(), np.flatnonzero(d == -1).tolist(), strict=True))


def find_layout(img: np.ndarray, pixel: float, cos_t: float) -> dict:
    """Block box and the window's upper rim row in a wide frame at srot 0 (rows = across the tilt axis).

    Block: the bright filled rectangle 20-70 um wide nearest the frame centre. Rims: the strongest row-profile step
    above and below the block, through the block's columns; the upper one carries the wall band."""
    a = np.asarray(img, dtype=float)
    a = ndimage.median_filter(a, 9)  # pixel noise and dust specks out; the block is >= 60 px across here
    base, top = np.percentile(a, 50), np.percentile(a, 99.8)
    if top - base <= 0:
        return {"ok": False, "why": "flat frame"}
    best = None
    for frac in (0.5, 0.35, 0.25, 0.15, 0.65):  # brighter structures (waveguides, dust) set the top level
        lab, _ = ndimage.label(a > base + frac * (top - base))
        for i, sl in enumerate(ndimage.find_objects(lab), start=1):
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            wm, hm = w * pixel, h * pixel / cos_t
            if not (20e-6 <= wm <= 70e-6 and 10e-6 <= hm <= 50e-6 and wm > hm):
                continue
            fill = float((lab[sl] == i).mean())
            if fill < 0.55:  # a scan footprint inside the block darkens up to a third of it
                continue
            cy, cx = (sl[0].start + sl[0].stop) / 2, (sl[1].start + sl[1].stop) / 2
            dist = math.hypot(cx - 512, cy - 384)
            if best is None or dist < best[0]:
                best = (dist, sl)
        if best is not None:
            break
    if best is None:
        return {"ok": False, "why": "no bright block 20-70 um wide"}
    sl = best[1]
    v0, v1, u0, u1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
    raw = np.asarray(img, dtype=float)
    prof = ndimage.gaussian_filter1d(np.median(raw[:, u0 + 4:u1 - 4], axis=1), 1.0)
    grad = np.abs(np.gradient(prof))
    noise = float(np.median(grad)) + 1e-9
    rims = []
    # The window encloses the block: a rim line above it and one below, 5-45 um (on the specimen) away. Asking for both
    # keeps the offline fake's two bands from passing as a block (fake seed 3 did, with the upper rim alone).
    for lo, hi in ((int(v0 - 45e-6 * cos_t / pixel), int(v0 - 5e-6 * cos_t / pixel)),
                   (int(v1 + 5e-6 * cos_t / pixel), int(v1 + 45e-6 * cos_t / pixel))):
        lo, hi = max(2, lo), min(grad.size - 2, hi)
        if hi - lo < 4:
            return {"ok": False, "why": "no room beside the block for the window rim"}
        k = int(np.argmax(grad[lo:hi]))
        if grad[lo + k] < 8 * noise:
            return {"ok": False, "why": "no window rim on both sides of the block"}
        rims.append(lo + k)
    return {"ok": True, "block": (int(v0), int(v1), int(u0), int(u1)), "rim_v": rims[0], "rim_below_v": rims[1],
            "rim_snr": float(grad[rims[0]] / noise)}


EDGE_SEARCH_M = 4e-6  # the wide frame places an edge within ~0.6 um (seed 1); a scan footprint's rim lies >= 11 um off


def edge_row(img: np.ndarray, pixel: float) -> tuple[float, float]:
    """Row of the strongest horizontal edge within EDGE_SEARCH_M of the frame centre (srot 0), and its strength over
    the median gradient. The limit keeps out the rim of an earlier scan's footprint: the focus sweep's 42 um view
    left one 15 um from the block edge that outshone the edge (seed 1: block band read 16 px for 45)."""
    a = np.asarray(img, dtype=float)
    prof = ndimage.gaussian_filter1d(np.median(a[:, 150:-150], axis=1), 3.0)
    grad = np.abs(np.gradient(prof))
    h = int(EDGE_SEARCH_M / pixel)
    lo, hi = max(10, 384 - h), min(a.shape[0] - 10, 384 + h)
    k = int(np.argmax(grad[lo:hi]))
    return float(lo + k), float(grad[lo + k] / (np.median(grad) + 1e-9))


def _api():
    from microscopy import measure as m

    return m


def _wide(inst: Instrument, tilt: float) -> dict:
    """Wide view at this tilt: block box and window rim, with the stage position and pixel they were seen at."""
    m = _api()
    m._set(inst, "tilted wide view", tilt=tilt, srot=0.0, mag=WIDE_MAG, res=m.RES, dwell=1e-6)
    t = float(m._control(inst, "tilt"))
    img, ro = m._frame(inst, "tilted wide frame")
    p = m._pixel(ro)
    lay = find_layout(img, p, math.cos(t))
    lay.update(tilt=t, pixel=p, x0=float(m._control(inst, "stageX")), y0=float(m._control(inst, "stageY")))
    trace.emit("measure", "cladding_layout", params=dict(lay))
    return lay


def _y_at(v: float, pix: float, y_ref: float, cos_t: float) -> float:
    """Stage y that brings row v to the frame centre (srot 0; rows are foreshortened by cos t)."""
    return y_ref - (v - 383.5) * pix / cos_t


def _measure_at_tilt(inst: Instrument, lay: dict) -> dict:
    """For each of the two facing edges of a layout: pin the edge at EDGE_MAG, zoom, fit the band."""
    m = _api()
    t, p, cos_t = lay["tilt"], lay["pixel"], math.cos(lay["tilt"])
    _, v1, u0, u1 = lay["block"]
    # 3/4 along the block's edge: 30 um from the corner the focus sweep scanned (its 30 um view leaves a dark
    # rectangle with a bright rim on the specimen, seen on the sandbox and on the scored frames)
    xc = lay["x0"] - (u0 + 0.75 * (u1 - u0) - 511.5) * p
    out: dict = {"ok": True, "tilt": t}
    for name, v in (("wall", lay["rim_v"]), ("block", v1)):
        ye = _y_at(v, p, lay["y0"], cos_t)
        m._set(inst, f"{name} edge view", tilt=t, stageX=xc, stageY=ye, mag=EDGE_MAG, srot=0.0, dwell=1e-6)
        img, ro = m._frame(inst, f"{name} edge frame")
        pe = m._pixel(ro)
        row, snr = edge_row(img, pe)
        m._set(inst, f"{name} band view", stageY=_y_at(row, pe, ye, cos_t), mag=BAND_MAG, srot=math.pi / 2,
               dwell=2e-6)
        img, ro = m._frame(inst, f"{name} band frame")
        f = band_frame(img, m._pixel(ro), floor_left=True)
        f["extrema_px"] = band_extrema(img)
        f["edge_snr"] = snr
        out[name] = f
        trace.emit("measure", "cladding_band", params={"edge": name, "tilt": t, **{k: f.get(k) for k in
                                                       ("ok", "band_px", "extrema_px", "sigma_px", "band_m", "why")}})
    if not (out["wall"].get("ok") and out["block"].get("ok")):
        bad = "wall" if not out["wall"].get("ok") else "block"
        return {**out, "ok": False, "why": f"{bad} band: {out[bad].get('why')}"}
    out["ratio_fit"] = float(out["wall"]["band_px"] / out["block"]["band_px"])
    ew, eb = out["wall"]["extrema_px"], out["block"]["extrema_px"]
    out["ratio_extrema"] = float(ew / eb) if ew and eb else math.nan
    both = [r for r in (out["ratio_fit"], out["ratio_extrema"]) if math.isfinite(r)]
    out["ratio"] = float(np.mean(both))
    out["definitions_spread"] = (max(both) - min(both)) / out["ratio"] if len(both) == 2 else math.nan
    return out


def solve_tilted(inst: Instrument) -> Result | None:
    """None when the tilted wide view does not show the window layout (the offline fake): the caller falls back."""
    from importlib import import_module

    m = _api()
    g = m.Gates()
    # Both wide views first, before any zoom: a high-magnification scan leaves its footprint on the specimen, and the
    # block can no longer be found as one bright rectangle afterwards.
    first = _wide(inst, TILTS[0])
    if not first.get("ok"):
        return None
    lays = [first, _wide(inst, TILTS[1])]
    # Focus and stigmate on the block's lower-left corner (edges in two directions), before any fine reading.
    _, v1, u0, _ = first["block"]
    m._set(inst, "block corner for focus", tilt=first["tilt"], stageX=first["x0"] - (u0 - 511.5) * first["pixel"],
           stageY=_y_at(v1, first["pixel"], first["y0"], math.cos(first["tilt"])), mag=EDGE_MAG)
    import_module("microscopy.measure.refocus").refocus(inst)
    reads = []
    for k, lay in enumerate(lays):
        if not lay.get("ok"):
            reads.append({"ok": False, "why": f"layout: {lay.get('why')}", "tilt": lay["tilt"]})
            continue
        try:
            reads.append(_measure_at_tilt(inst, lay))
        except Exception as e:  # keep the first tilt's reading when the second cannot be taken
            if k == 0:
                raise
            reads.append({"ok": False, "why": f"{type(e).__name__}: {e}", "tilt": lay["tilt"]})
            m.note_budget(inst, str(e))
    log = lays
    good = [r for r in reads if r.get("ok")]
    debug = {"reads": reads, "layouts": log}
    if not good:
        return Result({}, 0.0, f"no band pair read under tilt ({reads[0].get('why')})", debug=debug)
    ratios = [r["ratio"] for r in good]
    # Median over both readings (fit, extrema) at both tilts: one bad block fit cannot carry the answer (seed 1: fits
    # 3.50 and 3.86, extrema 3.96 and 3.93 in one run; the 3.50 came from a 50 px fit of a 43 px band).
    every = [x for r in good for x in (r["ratio_fit"], r["ratio_extrema"]) if math.isfinite(x)]
    value = float(np.median(every))
    spread = (max(ratios) - min(ratios)) / value if len(ratios) == 2 else math.nan
    r0 = good[0]
    g.check("G4 sampling (block band >= 30 px)", min(r["block"]["band_px"] for r in good) >= MIN_BAND_PX)
    g.check("G5 blur (block band >= 3 sigma)", all(r["block"]["band_px"] >= 3 * r["block"]["sigma_px"] for r in good))
    g.check("self-check: two tilts agree within 4 %", len(ratios) == 2 and spread <= AGREE)
    g.check("fit and extrema agree within 4 % at each tilt", all(r["definitions_spread"] <= AGREE for r in good))
    if len(good) == 2:
        sc = (good[0]["wall"]["band_m"] / good[1]["wall"]["band_m"]) / (math.sin(good[0]["tilt"]) / math.sin(good[1]["tilt"]))
        debug["wall_sin_scaling"] = sc
        g.check("wall band scales as sin t (6 %)", abs(sc - 1) <= 0.06)
    g.check("G9 plausible", 0.5 <= value <= 10)
    debug.update(gates=g.passed, ratios=ratios, readings=every, spread=spread)
    conf = g.confidence if not g.failed() else min(g.confidence, 0.4)
    why = (f"wall band {r0['wall']['band_px']:.1f} px / block band {r0['block']['band_px']:.1f} px (foot line to rim "
           f"line) at tilt {r0['tilt']:.3f}; readings (fit, extrema per tilt) {[round(x, 3) for x in every]}, median "
           f"{value:.3f}, tilt-to-tilt spread {spread * 100:.1f} %; gates failed: {g.failed() or 'none'}")
    return Result({"value": value}, conf, why, debug=debug)
