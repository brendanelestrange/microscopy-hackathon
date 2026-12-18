"""ASIC: bond-pad side (strategy um-asic-pad.md) and M1-M4 track widths (strategy um-asic-mN-width.md).

Pad: find the square at a 200 um view, centre it, zoom to 1.6x its side, then fit the outer edge in 24 px strips
along all four sides (erf step + rim nuisance, edges.fit_step), fit a line per side, and report the mean distance
between opposite lines. Strips that cross the lead or anything else fail the fit checks and drop out.

Tracks: at a 60 um view, find every bright elongated band, fit each one's width (edges.fit_box), group neighbours
of equal width into steps, and take the N-th step from the left (the strategy's staircase order M1, M2, M3, M4).
Centre the chosen track, zoom so it is ~40 px wide, turn it upright and fit a blurred box with edge rims.

Fake vs live: the fake draws one track per metal level, side by side, and a pad with no buried rim under the
passivation; live frames show a staircase of many tracks per level and a pad whose outer metal ring is faint.
Both solvers measure the outermost edge they find, which is the strategies' measurand on live frames too, but
the live identity checks (rim present, M1/M3 horizontal) are not exercised by the fake.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import ndimage

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.measure import edges, opm, sharpen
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


def outer_ring(img: np.ndarray, sq: Square, margin: int = 14) -> dict:
    """The pad's metal continues under the passivation as a fainter ring around the bright opening.

    Along x, through the pad's middle rows: the opening's edges, then the next step outward on each side.
    Sandbox seed 1 (2026-12-17, two frames): opening 58.7 um, ring 66.9 um on both, ring 44 / 46 px left / right.
    """
    a = opm.as_float(img)
    h = sq.side * 0.3
    sm = ndimage.gaussian_filter1d(np.median(a[int(sq.cy - h):int(sq.cy + h), :], axis=0), 3)
    g = np.gradient(sm)
    n, half, w = len(sm), sq.side / 2, int(0.25 * sq.side)
    lz = np.arange(max(int(sq.cx - half - w), 3), int(sq.cx - half + w))
    rz = np.arange(int(sq.cx + half - w), min(int(sq.cx + half + w), n - 3))
    if len(lz) < 5 or len(rz) < 5:
        return {"ok": False, "why": "pad not inside the frame"}
    l1, r1 = int(lz[np.argmax(g[lz])]), int(rz[np.argmin(g[rz])])
    lo, hi = np.arange(3, l1 - margin), np.arange(r1 + margin, n - 3)
    if len(lo) < 10 or len(hi) < 10:
        return {"ok": False, "why": "no room outside the opening"}
    l2, r2 = int(lo[np.argmax(g[lo])]), int(hi[np.argmin(g[hi])])
    out = np.concatenate([g[lo], g[hi]])  # the mottled opening is not noise: judge the ring steps against the outside
    noise = 1.4826 * float(np.median(np.abs(out - np.median(out)))) + 1e-9
    left, right = l1 - l2, r2 - r1
    ok = min(g[l2], -g[r2]) / noise >= 2.5 and abs(left - right) <= 0.3 * max(left, right)
    return {"ok": bool(ok), "inner_px": r1 - l1, "outer_px": r2 - l2, "ring_px": (left, right),
            "snr": (float(g[l2] / noise), float(-g[r2] / noise)), "why": "" if ok else "ring edges weak or lopsided"}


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
    m._centre_on_box(inst, box, ro, "centre the pad and zoom", also={"mag": 0.127 / hfw, "dwell": 1.5e-6})
    frames, rings = [], []
    for name in ("frame A", "frame B"):
        im, r = m._frame(inst, name)
        frames.append(pad_frame(im, m._pixel(r)))
        # Live 2026-12-17 the pad was mottled mostly dark and failed find_square at the zoomed view; it was centred
        # by then, so the coarse size around the frame centre starts the edge search just as well.
        sq2 = find_square(im) or Square(im.shape[1] / 2, im.shape[0] / 2, D0 / m._pixel(r))
        ring = outer_ring(im, sq2)
        ring["pixel"] = m._pixel(r)
        rings.append(ring)
    ok_rings = [q for q in rings if q["ok"]]
    if ok_rings:  # the brief: full side INCLUDING metal under the passivation, so the outer ring is the pad
        outs = [q["outer_px"] * q["pixel"] for q in ok_rings]
        inner = float(np.mean([q["inner_px"] * q["pixel"] for q in ok_rings]))
        value = float(np.mean(outs))
        agree = len(outs) == 2 and abs(outs[0] - outs[1]) / value <= 0.004
        return Result({"value": value}, 0.6 if agree else 0.4,
                      f"pad side at the OUTER edge of the metal ring under the passivation: {value * 1e6:.2f} um "
                      f"(bright opening {inner * 1e6:.2f} um); {len(outs)} frame(s)"
                      f"{' agree' if agree else ''}. Edge choice follows the brief, not checked against truth.",
                      debug={"rings": rings, "frames": frames})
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


# ---- tracks ---------------------------------------------------------------------------------------------------------

@dataclass
class Track:
    cx: float
    cy: float
    length: float  # px
    width: float  # px, from the box fit
    vertical: bool


def find_tracks(img: np.ndarray, keep: str = "all") -> list[Track]:
    """Bright elongated components (length >= 4x thickness, >= 40 px), each width refined by a box fit.

    keep: which components get the box fit and are returned (the fit is ~0.1 s each; the components are found first):
        "all"     every one;
        "long"    those group_steps keeps (length >= half the longest), so group_steps(find_tracks(img, "long")) ==
                  group_steps(find_tracks(img));
        "central" the one whose centre is nearest the frame centre (what measure_feature reads).
    WHY: live 60 um ASIC search frames hold 180-680 elongated components (scored M2 run frame 87: 559, of which
    group_steps keeps 3); fitting all of them took 21-69 s of CPU per frame (scripts/replay_live.py timings).
    """
    a = opm.as_float(img)
    m = _bright_mask(a, 0.35, 1.0)
    lab, _n = ndimage.label(m)
    comps = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        comp = lab[sl] == i
        hh, ww = comp.shape
        area = float(comp.sum())
        length = float(max(hh, ww))
        thick = area / length
        if length < 40 or length < 4 * thick:
            continue
        cy, cx = ndimage.center_of_mass(comp)
        comps.append((sl, hh >= ww, length, thick, float(cx + sl[1].start), float(cy + sl[0].start)))
    if comps and keep == "long":
        top = max(c[2] for c in comps)
        comps = [c for c in comps if c[2] >= 0.5 * top]
    elif comps and keep == "central":
        comps = [min(comps, key=lambda c: math.hypot(c[4] - 512, c[5] - 384))]
    return [_fit_track(a, *c) for c in comps]


def _fit_track(a: np.ndarray, sl: tuple[slice, slice], vertical: bool, length: float, thick: float, cx: float,
               cy: float) -> Track:
    """Width of one component: profile across the track over its middle half, box fit."""
    hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    if vertical:
        r0, r1 = sl[0].start + hh // 4, sl[0].stop - hh // 4
        c0, c1 = max(0, int(sl[1].start - 3 * thick - 6)), min(a.shape[1], int(sl[1].stop + 3 * thick + 6))
        f = a[r0:r1, c0:c1].mean(axis=0)
        e1, e2 = sl[1].start - c0, sl[1].stop - c0
    else:
        r0, r1 = max(0, int(sl[0].start - 3 * thick - 6)), min(a.shape[0], int(sl[0].stop + 3 * thick + 6))
        c0, c1 = sl[1].start + ww // 4, sl[1].stop - ww // 4
        f = a[r0:r1, c0:c1].mean(axis=1)
        e1, e2 = sl[0].start - r0, sl[0].stop - r0
    fit = edges.fit_box(np.arange(len(f), dtype=float), f, float(e1), float(e2))
    width = fit.width if fit.ok else thick
    return Track(cx, cy, length, float(width), vertical)


def group_steps(tracks: list[Track], ratio: float = 1.1) -> list[list[Track]]:
    """Order tracks left to right and merge neighbours of the same width (within ratio) and orientation."""
    keep = [t for t in tracks if t.length >= 0.5 * max(t.length for t in tracks)] if tracks else []
    keep.sort(key=lambda t: t.cx)
    steps: list[list[Track]] = []
    for t in keep:
        if steps:
            prev = np.median([q.width for q in steps[-1]])
            if steps[-1][0].vertical == t.vertical and max(prev, t.width) / max(min(prev, t.width), 1e-9) <= ratio:
                steps[-1].append(t)
                continue
        steps.append([t])
    return steps


def track_frame(img: np.ndarray, pixel: float, w_guess_px: float) -> dict:
    a = opm.as_float(img)
    phi, _ = opm.line_angle(a, 4, 600)
    f = opm.sheared_profile(a, phi)
    guess = edges.box_guess(f, len(f) / 2, w_guess_px, smooth=max(1.0, w_guess_px / 12))
    if guess is None:
        return {"ok": False, "why": "no edges"}
    e1, e2 = guess
    if not 0.4 * w_guess_px <= e2 - e1 <= 2.5 * w_guess_px:
        e1, e2 = len(f) / 2 - w_guess_px / 2, len(f) / 2 + w_guess_px / 2
    margin = 0.6 * (e2 - e1) + 1e-6 / pixel
    lo, hi = max(0, int(e1 - margin)), min(len(f), int(e2 + margin) + 1)
    s = np.arange(lo, hi, dtype=float)
    fit = edges.fit_box(s, f[lo:hi], e1, e2)
    cos = math.cos(phi)
    return {"ok": fit.ok, "W_px": fit.width * cos, "sigma_px": fit.sigma, "rms": fit.rms,
            "contrast": fit.top - fit.base, "phi_deg": math.degrees(phi), "pixel": pixel}


def solve_track(inst: Instrument, level: int) -> Result:
    m = _api()
    g = m.Gates()
    hfw = m.FOV_M[f"um-asic-m{level}-width"]
    m._set(inst, "track search view", mag=0.127 / hfw, res=m.RES, dwell=1e-6)
    img, ro = m._frame(inst, "track search frame")
    p = m._pixel(ro)
    tracks = find_tracks(img, keep="long")  # group_steps drops the rest: same steps, no fits for them
    steps = group_steps(tracks)
    trace.emit("measure", "tracks", params={"steps": [[round(t.width * p * 1e9) for t in st] for st in steps]})
    if not steps:
        return Result({}, 0.0, "no tracks in the 60 um view")
    identified = len(steps) >= level
    step = steps[level - 1] if identified else steps[-1]
    # the track nearest the step's centre
    mx = float(np.mean([t.cx for t in step]))
    tr = min(step, key=lambda t: abs(t.cx - mx))
    W0 = tr.width * p
    box = (slice(int(tr.cy - 4), int(tr.cy + 4)), slice(int(tr.cx - 4), int(tr.cx + 4)))
    # a zoom of 4x or more follows, so centre to the pixel (the 10 % dead zone left M3 out of the 16 um view)
    hfw = float(np.clip(W0 * 1024 / 40, 6e-6, 16e-6))
    m._centre_on_box(inst, box, ro, "centre the track and zoom", dead_frac=0.0,
                     also={"mag": 0.127 / hfw, "dwell": 1.5e-6})
    img, ro = m._frame(inst, "frame A")
    img, ro = m._upright(inst, img, ro, 4, 600)
    fa = track_frame(img, m._pixel(ro), W0 / m._pixel(ro))
    tol = _tolerance(f"um-asic-m{level}-width")
    focus, fa = sharpen.sharpen(inst, fa, lambda im, px: track_frame(im, px, W0 / px), tol)
    frames = [fa]
    if not sharpen.spent(focus):  # budget spent while tuning: answer from fa alone
        img, ro = m._frame(inst, "frame B")
        frames.append(track_frame(img, m._pixel(ro), W0 / m._pixel(ro)))
    good = [f for f in frames if f.get("ok")]
    if not good:
        return Result({"value": W0}, 0.1, "box fit failed: 60 um-view width",
                      debug={"frames": frames, "W0": W0, "identified": identified})
    vals = [f["W_px"] * f["pixel"] for f in good]
    value = float(np.mean(vals))
    f0 = good[0]
    g.check("identity: >= N steps", identified)
    g.check("G4 sampling", f0["W_px"] >= 20)
    g.check("G5 blur", f0["sigma_px"] <= 0.4 * f0["W_px"])
    g.check("G6 A/B", len(vals) == 2 and abs(vals[0] - vals[1]) / value <= tol / 4)
    g.check("G8 coarse", abs(W0 - value) / value <= 0.15)
    g.check("G9 plausible", 0.1e-6 <= value <= 5e-6)
    if focus:
        frames[0]["sharpen"] = focus
    why = (f"M{level}: step {level} of {len(steps)} from the left; box fit with edge rims, "
           f"{f0['W_px']:.1f} px, blur {f0['sigma_px']:.1f} px; gates failed: {g.failed() or 'none'}")
    return Result({"value": value}, g.confidence, why, debug={"frames": frames, "W0": W0, "gates": g.passed,
                                                              "identified": identified})
