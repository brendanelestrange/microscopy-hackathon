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
from microscopy.measure import edges, opm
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
    hfw = 200e-6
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


# ---- tracks ---------------------------------------------------------------------------------------------------------

@dataclass
class Track:
    cx: float
    cy: float
    length: float  # px
    width: float  # px, from the box fit
    vertical: bool


def find_tracks(img: np.ndarray) -> list[Track]:
    """Bright elongated components (length >= 4x thickness, >= 40 px), each width refined by a box fit."""
    a = opm.as_float(img)
    m = _bright_mask(a, 0.35, 1.0)
    lab, _n = ndimage.label(m)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        comp = lab[sl] == i
        hh, ww = comp.shape
        area = float(comp.sum())
        vertical = hh >= ww
        length = float(max(hh, ww))
        thick = area / length
        if length < 40 or length < 4 * thick:
            continue
        cy, cx = ndimage.center_of_mass(comp)
        cx += sl[1].start
        cy += sl[0].start
        # width: profile across the track over its middle half, box fit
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
        out.append(Track(float(cx), float(cy), length, float(width), vertical))
    return out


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


def _tune(inst: Instrument, control: str, step: float, sigma0: float, W0: float) -> dict:
    """Probe one control at +-step; blur sigma grows linearly with its error, so fit a parabola to sigma^2."""
    m = _api()
    x0 = float(m._controls(inst)[control])
    pts = {x0: sigma0}
    for x in (x0 - step, x0 + step):
        m._set(inst, f"track {control} step", **{control: x})
        im, r = m._frame(inst, f"track {control} frame")
        fr = track_frame(im, m._pixel(r), W0 / m._pixel(r))
        if fr.get("ok"):
            pts[x] = fr["sigma_px"]
    best = min(pts, key=pts.get)
    if len(pts) == 3:
        z = np.array(sorted(pts))
        c = np.polyfit(z - x0, np.array([pts[q] ** 2 for q in z]), 2)
        if c[0] > 0:
            best = float(np.clip(x0 - c[1] / (2 * c[0]), z[0] - step, z[-1] + step))
    m._set(inst, f"track {control}", **{control: best})
    return {"control": control, "start": x0, "set": best, "sigma_px": [round(pts[q], 2) for q in sorted(pts)]}


def _sharpen(inst: Instrument, fa: dict, W0: float, tol: float) -> tuple[list[dict], dict]:
    """Strategy L2 + stig: focus (+-40 um), then stigY (+-0.2) if the track is still blurred.

    Run only when the fitted blur exceeds max(3 px, 2 x tolerance x width): 8 % of W for M1/M2 (4 %), 4 % for M4
    (2 %); M4 seed 1 failed at -2.2 % with 8.3 px of blur on 120 px. End to end on the fake the failing tracks
    had 7-11 px of blur; on seed 8 it was all stigY (0.34 left after align: ~10 px at the M1 view), which no focus
    setting removes.
    """
    m = _api()
    log = []
    for control, step in (("focus", 40e-6), ("stigY", 0.2)):
        if not fa.get("ok") or fa["sigma_px"] <= max(3.0, 2 * tol * fa["W_px"]):
            break
        log.append(_tune(inst, control, step, fa["sigma_px"], W0))
        img, ro = m._frame(inst, f"frame A after {control}")
        fa = track_frame(img, m._pixel(ro), W0 / m._pixel(ro))
    return log, fa


def solve_track(inst: Instrument, level: int) -> Result:
    m = _api()
    g = m.Gates()
    hfw = 60e-6
    m._set(inst, "track search view", mag=0.127 / hfw, res=m.RES, dwell=1e-6)
    img, ro = m._frame(inst, "track search frame")
    p = m._pixel(ro)
    tracks = find_tracks(img)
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
    m._centre_on_box(inst, box, ro, "centre the track", dead_frac=0.0)
    hfw = float(np.clip(W0 * 1024 / 40, 6e-6, 16e-6))
    m._set(inst, "track measurement view", mag=0.127 / hfw, dwell=1.5e-6)
    img, ro = m._frame(inst, "frame A")
    img, ro = m._upright(inst, img, ro, 4, 600)
    fa = track_frame(img, m._pixel(ro), W0 / m._pixel(ro))
    tol = _tolerance(f"um-asic-m{level}-width")
    focus, fa = _sharpen(inst, fa, W0, tol)
    frames = [fa]
    img, ro = m._frame(inst, "frame B")
    frames.append(track_frame(img, m._pixel(ro), W0 / m._pixel(ro)))
    good = [f for f in frames if f.get("ok")]
    if not good:
        return Result({"value": W0}, 0.1, "box fit failed: 60 um-view width", debug={"frames": frames})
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
    return Result({"value": value}, g.confidence, why, debug={"frames": frames, "W0": W0, "gates": g.passed})
