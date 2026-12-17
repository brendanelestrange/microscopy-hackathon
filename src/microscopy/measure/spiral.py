"""PIC spiral waveguide pitch (strategy um-pic-spiral-pitch.md; build-order package 8, spiral unwrap).

Along any ray from the centre of an Archimedean spiral the turns are exactly one pitch apart, so the solver measures
rays, not a radial average (which smears by one arm, strategy deviation 4).

1. Wide view: the heater is the brightest large rectangle; its centre is the first guess of the spiral centre
   (strategy: the centre lies within 10 um of the heater box centre). Centre the stage on it.
2. Measurement view of ~40 pitches. Sample rays every 2.5 deg in the upper and lower halves, starting past the heater
   (which hides the spiral where it lies on top), with 5 px of transverse averaging.
3. Pitch guess p0: peak of the mean power spectrum of the rays (each ray's phase differs, so spectra, not profiles,
   are averaged).
4. Centre: each ray's fundamental phase phi(theta) winds once per turn; a centre error delta adds 2 pi (delta . u)/p.
   Grid-search delta (+-1.5 p) and the handedness for the most coherent sum (the strategy's arm-phase test), then
   re-sample the rays from the corrected centre. Twice.
5. Pitch: Fourier-harmonic period of every ray (opm.fourier_period), median.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.measure import opm
from microscopy.types import Result


def _api():
    from microscopy import measure as m

    return m


def heater_box(img: np.ndarray) -> tuple[float, float, float] | None:
    """(cx, cy, half-height) in px of the heater: the largest bright bar (aspect >= 3), threshold ladder 75/60/45 %.

    Brightness alone is not enough: on fake seed 7 a dust disc in the frame corner was the largest region above 75 %.
    """
    a = ndimage.gaussian_filter(opm.as_float(img), 2.0)
    bg, top = np.percentile(a, 20), np.percentile(a, 99.7)
    for frac in (0.75, 0.6, 0.45):
        lab, _ = ndimage.label(a > bg + frac * (top - bg))
        best = None
        for k, sl in enumerate(ndimage.find_objects(lab), start=1):
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            area = int(np.sum(lab[sl] == k))
            if area < 500 or max(h, w) < 3 * min(h, w) or area < 0.6 * h * w:
                continue
            if best is None or area > best[0]:
                best = (area, sl)
        if best is not None:
            sl = best[1]
            return ((sl[1].start + sl[1].stop - 1) / 2, (sl[0].start + sl[0].stop - 1) / 2,
                    (sl[0].stop - sl[0].start) / 2)
    return None


def _rays(a: np.ndarray, cx: float, cy: float, r_lo: np.ndarray, thetas: np.ndarray) -> list[tuple[float, np.ndarray]]:
    h, w = a.shape
    out = []
    for th, r0 in zip(thetas, r_lo, strict=True):
        u = np.array([math.cos(th), math.sin(th)])
        n = np.array([-u[1], u[0]])
        # distance to the frame edge along u
        lims = []
        for c, d, size in ((cx, u[0], w), (cy, u[1], h)):
            if abs(d) > 1e-9:
                lims.append(((size - 3 - c) / d) if d > 0 else ((2 - c) / d))
        r1 = min(lims)
        if r1 - r0 < 40:
            continue
        r = np.arange(r0, r1)
        prof = np.zeros_like(r)
        for t in (-2, -1, 0, 1, 2):
            xs, ys = cx + r * u[0] + t * n[0], cy + r * u[1] + t * n[1]
            prof += ndimage.map_coordinates(a, [ys, xs], order=1, mode="nearest")
        out.append((float(th), prof / 5, r))
    return out


def _p0(rays, min_px: float, max_px: float) -> float | None:
    nfft = 8192
    acc = None
    for _, f, _ in rays:
        g = (f - f.mean()) * np.hanning(f.size)
        pw = np.abs(np.fft.rfft(g, nfft)) ** 2
        acc = pw if acc is None else acc + pw
    if acc is None:
        return None
    fr = np.fft.rfftfreq(nfft)
    band = (fr >= 1 / max_px) & (fr <= 1 / min_px)
    if not band.any():
        return None
    k = np.flatnonzero(band)[np.argmax(acc[band])]
    return float(1 / fr[k])


def _centre_offset(rays, p: float) -> tuple[float, float, int, float]:
    th = np.array([t for t, _, _ in rays])
    phi = np.array([np.angle(np.sum((f - f.mean()) * np.exp(-2j * np.pi * r / p))) for _, f, r in rays])
    d = np.linspace(-1.5 * p, 1.5 * p, 61)
    DX, DY = np.meshgrid(d, d)
    best = (0.0, 0.0, 1, -1.0)
    for hand in (1, -1):
        z = np.exp(1j * (-phi - hand * th))  # constant for the true centre and handedness
        proj = np.cos(th)[None, None, :] * DX[..., None] + np.sin(th)[None, None, :] * DY[..., None]
        coh = np.abs(np.sum(z[None, None, :] * np.exp(-2j * np.pi * proj / p), axis=2)) / len(th)
        i = np.unravel_index(np.argmax(coh), coh.shape)
        if coh[i] > best[3]:
            best = (float(DX[i]), float(DY[i]), hand, float(coh[i]))
    return best


def spiral_frame(img: np.ndarray, pixel: float, min_px: float, max_px: float) -> dict:
    a = opm.as_float(img)
    hb = heater_box(img)
    cx, cy, hh = hb if hb else (511.5, 383.5, 0.0)
    thetas = np.deg2rad(np.r_[np.arange(20, 161, 2.5), np.arange(200, 341, 2.5)])
    p, coh, hand = None, 0.0, 1
    for _ in range(3):
        r_lo = np.array([max((hh + 8) / max(abs(math.sin(t)), 0.3), 12.0) for t in thetas])
        if p is not None:
            r_lo = np.maximum(r_lo, 3 * p)
        rays = _rays(a, cx, cy, r_lo, thetas)
        if len(rays) < 8:
            return {"ok": False, "why": f"{len(rays)} usable rays"}
        p = _p0(rays, min_px, max_px) if p is None else p
        if p is None:
            return {"ok": False, "why": "no pitch peak"}
        dx, dy, hand, coh = _centre_offset(rays, p)
        cx, cy = cx + dx, cy + dy
        per = np.array([opm.fourier_period(f, p, span=0.08) for _, f, _ in rays])
        p = float(np.median(per))
    rays = _rays(a, cx, cy, np.maximum(r_lo, 3 * p), thetas)
    per = np.array([opm.fourier_period(f, p, span=0.05) for _, f, _ in rays])
    P = float(np.median(per))
    return {"ok": True, "P_px": P, "spread": float(np.median(np.abs(per - P)) / P), "n_rays": len(rays),
            "coherence": coh, "hand": hand, "centre_px": (cx, cy), "heater": hb is not None, "pixel": pixel,
            "turns": float(np.median([r[-1] - r[0] for _, _, r in rays]) / P)}


def solve_spiral(inst: Instrument) -> Result:
    m = _api()
    g = m.Gates()
    tol = 0.02
    hfw = m.FOV_M["um-pic-spiral-pitch"]
    m._set(inst, "wide spiral view", mag=0.127 / hfw, res=m.RES, dwell=1e-6)
    img, ro = m._frame(inst, "spiral find frame")
    pix = m._pixel(ro)
    f0 = spiral_frame(img, pix, max(1e-6 / pix, 4.0), 12e-6 / pix)
    if not f0.get("ok"):
        return Result({}, 0.0, f"spiral not found ({f0.get('why')})", debug={"find": f0})
    cx, cy = f0["centre_px"]
    box = (slice(int(cy) - 4, int(cy) + 4), slice(int(cx) - 4, int(cx) + 4))
    m._centre_on_box(inst, box, ro, "centre the spiral", dead_frac=0.0)
    P0 = f0["P_px"] * pix
    hfw = float(np.clip(40 * P0, 40e-6, 250e-6))
    m._set(inst, "spiral measurement view", mag=0.127 / hfw, dwell=1.5e-6)
    frames = []
    for name in ("frame A", "frame B"):
        im, r = m._frame(inst, name)
        px = m._pixel(r)
        frames.append(spiral_frame(im, px, 0.7 * P0 / px, 1.4 * P0 / px))
    good = [f for f in frames if f.get("ok")]
    if not good:
        return Result({}, 0.0, f"rays failed ({frames[0].get('why')})", debug={"frames": frames, "P0": P0})
    vals = [f["P_px"] * f["pixel"] for f in good]
    value = float(np.mean(vals))
    f1 = good[0]
    g.check("G4 sampling", f1["P_px"] >= 15 and f1["turns"] >= 5)
    g.check("G6 A/B", len(vals) == 2 and abs(vals[0] - vals[1]) / value <= tol / 4)
    g.check("G7 rays agree", f1["spread"] <= tol / 2)
    g.check("G8 one arm, coherent", f1["coherence"] >= 0.7)
    g.check("G8 coarse", abs(value / P0 - 1) <= 0.05)
    g.check("heater found", f1["heater"])
    g.check("G9 plausible", 0.5e-6 <= value <= 20e-6)
    trace.emit("measure", "spiral", params={"P0_um": P0 * 1e6, "hfw_um": hfw * 1e6, "rays": f1["n_rays"]})
    why = (f"ray pitch {f1['P_px']:.1f} px, median of {f1['n_rays']} rays from the phase-fitted centre "
           f"(coherence {f1['coherence']:.2f}); gates failed: {g.failed() or 'none'}")
    return Result({"value": value}, g.confidence, why, debug={"frames": frames, "P0": P0, "gates": g.passed})
