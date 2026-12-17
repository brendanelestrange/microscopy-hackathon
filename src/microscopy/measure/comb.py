"""MEMS comb finger width and narrow gap (strategies um-mems-width.md, um-mems-gap.md; build-order package 6).

Find and centre the comb and read its period P exactly as um-mems-pitch does, zoom to about 4 periods, then fit
every interior finger (one with a neighbour on both sides) with the shared rim-box model (edges.fit_box: blur
fitted, rims end at the edges, so each edge is the gap-facing side of its rim: the strategies' E_out*).

    width = median of all finger widths            (both finger types; the fake draws them equal)
    gap   = min(median of even gaps, median of odd gaps)   (gaps alternate g_a, g_b: the strategy's min(g_a, g_b))

No moving/fixed classifier is needed for either value, as the gap strategy notes.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.measure import edges, opm, sharpen
from microscopy.types import Result


def _api():
    from microscopy import measure as m

    return m


def _tolerance(cid: str) -> float:
    from microscopy import challenges

    return float(challenges.spec_for(challenges.briefing(cid)).tolerance)


def comb_frame(img: np.ndarray, pixel: float, quantity: str) -> dict:
    m = _api()
    a = opm.as_float(img)
    phi, _ = opm.line_angle(a, 6, 600)
    band = m._band_rows(a, phi, 50.0)
    f = opm.sheared_profile(a, phi, band, reducer=np.median)
    g = ndimage.gaussian_filter1d(f, 2.0)
    lo, hi = np.percentile(g, 10), np.percentile(g, 90)
    on = g > (lo + hi) / 2
    d = np.diff(on.astype(int))
    starts, stops = list(np.flatnonzero(d == 1) + 1), list(np.flatnonzero(d == -1) + 1)
    if on[0]:
        stops = stops[1:]  # a finger cut by the left border
    runs = [(s0, s1) for s0, s1 in zip(starts, stops, strict=False) if s1 - s0 >= 4]
    if len(runs) < 5:
        return {"ok": False, "why": f"{len(runs)} fingers"}
    fits = []
    for i in range(1, len(runs) - 1):  # interior fingers: window from mid-gap to mid-gap
        w0 = (runs[i - 1][1] + runs[i][0]) // 2
        w1 = (runs[i][1] + runs[i + 1][0]) // 2 + 1
        s = np.arange(w0, w1, dtype=float)
        fit = edges.fit_box(s, f[w0:w1], float(runs[i][0]), float(runs[i][1]))
        fits.append(fit if fit.ok else None)
    good = [q for q in fits if q is not None]
    if len(good) < 3:
        return {"ok": False, "why": f"{len(good)} finger fits"}
    cos = math.cos(phi)
    widths = np.array([q.width for q in good]) * cos
    gaps = [(fits[i + 1].e1 - fits[i].e2) * cos for i in range(len(fits) - 1)
            if fits[i] is not None and fits[i + 1] is not None]
    even, odd = gaps[0::2], gaps[1::2]
    if not even or not odd:
        return {"ok": False, "why": "fewer than 2 gaps of each kind"}
    g_even, g_odd = float(np.median(even)), float(np.median(odd))
    W = float(np.median(widths))
    gap = min(g_even, g_odd)
    out = {"ok": True, "width_px": W, "gap_px": gap, "gap_wide_px": max(g_even, g_odd),
           "width_spread": float(np.std(widths) / W), "n_fingers": len(good), "sigma_px":
           float(np.median([q.sigma for q in good])), "phi_deg": math.degrees(phi), "pixel": pixel,
           "gap_spread": float(np.std(even if g_even <= g_odd else odd) / gap) if gap > 0 else math.inf,
           "centres_px": [(q.e1 + q.e2) / 2 * cos if q is not None else math.nan for q in fits]}
    out["W_px"] = W if quantity == "width" else gap  # the size the blur bar is set against
    return out


def solve_comb(inst: Instrument, quantity: str) -> Result:
    m = _api()
    g = m.Gates()
    cid = f"um-mems-{quantity}"
    tol = _tolerance(cid)
    hfw = m.FOV_M[cid]
    m._set(inst, "full-comb view", mag=0.127 / hfw, res=m.RES, dwell=2e-6)
    img, ro = m._frame(inst, "comb check frame")
    box = m._texture_box(img)
    if box is not None and m._centre_on_box(inst, box, ro, "centre the comb"):
        img, ro = m._frame(inst, "centred comb frame")
    img, ro = m._upright(inst, img, ro, 6, 400)
    pm = m._mems_pitch_frame(img, m._pixel(ro))
    P = pm["P_px"] * m._pixel(ro) if pm.get("ok") else 12e-6
    # ~4 periods: 2-3 finger pairs either side of centre, fingers 40-90 px wide on the fake
    hfw = float(np.clip(4 * P, 20e-6, 100e-6))
    m._set(inst, "finger view", mag=0.127 / hfw, dwell=1.5e-6)

    def frame_fn(im, px):
        return comb_frame(im, px, quantity)

    img, ro = m._frame(inst, "frame A")
    fa = frame_fn(img, m._pixel(ro))
    tuned, fa = sharpen.sharpen(inst, fa, frame_fn, tol)
    img, ro = m._frame(inst, "frame B")
    frames = [fa, frame_fn(img, m._pixel(ro))]
    good = [f for f in frames if f.get("ok")]
    key = "width_px" if quantity == "width" else "gap_px"
    if not good:
        return Result({}, 0.0, f"no finger fits ({frames[0].get('why')})", debug={"frames": frames, "P": P})
    vals = [f[key] * f["pixel"] for f in good]
    value = float(np.mean(vals))
    f0 = good[0]
    g.check("G4 fingers", f0["n_fingers"] >= 3)
    g.check("G5 blur", f0["sigma_px"] <= max(3.0, 2 * tol * f0["W_px"]))
    g.check("G6 A/B", len(vals) == 2 and abs(vals[0] - vals[1]) / value <= tol / 4)
    if quantity == "width":
        g.check("G7 finger spread", f0["width_spread"] <= tol / 2)
        g.check("G9 plausible", 0.9e-6 <= value <= 13e-6)
    else:
        g.check("G3 two gap kinds", f0["gap_wide_px"] >= 1.2 * f0["gap_px"])
        g.check("G7 gap spread", f0["gap_spread"] <= tol / 2)
        g.check("G9 plausible", 0.5e-6 <= value <= 7.7e-6)
    trace.emit("measure", "comb", params={"P_um": P * 1e6, "hfw_um": hfw * 1e6, "tuned": tuned})
    why = (f"{quantity}: rim-box fits on {f0['n_fingers']} fingers at {hfw * 1e6:.0f} um, blur "
           f"{f0['sigma_px']:.1f} px; gates failed: {g.failed() or 'none'}")
    return Result({"value": value}, g.confidence, why, debug={"frames": frames, "P": P, "tuned": tuned,
                                                              "gates": g.passed})
