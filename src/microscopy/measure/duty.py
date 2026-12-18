"""PIC grating duty cycle d = w / p (strategy um-pic-grating-duty.md; build-order package 7).

1. Focus and read the period P0 at 15 um exactly as um-pic-grating-pitch does.
2. Zoom so about 11 periods fill the field (strategy step 7: a 0.5-duty tooth is then ~45 px).
3. Fit every interior tooth with the shared rim-box model (comb.comb_frame -> edges.fit_box).
4. w = median tooth width; p = median centre-to-centre spacing of the same fitted teeth, same frame.

Polarity: the raised tooth is taken to be the bright interval. That holds on the fake by construction; live it is the
strategy's main risk (a swap reports 1 - d) and needs the taper-side polarity frame P, which is not built. Every
answer therefore carries the gate "polarity assumed" as failed, so confidence never reads as proven.
"""

from __future__ import annotations

import numpy as np

from microscopy import trace
from microscopy.instrument import Instrument
from microscopy.measure import comb, opm, sharpen
from microscopy.types import Result


def _api():
    from microscopy import measure as m

    return m


def duty_frame(img: np.ndarray, pixel: float) -> dict:
    out = comb.comb_frame(img, pixel, "width")
    if not out.get("ok"):
        return out
    c = np.array(out["centres_px"])
    steps = np.diff(c)
    steps = steps[np.isfinite(steps)]
    if steps.size < 3:
        return {"ok": False, "why": "fewer than 3 tooth spacings"}
    P = float(np.median(steps))
    out.update({"P_px": P, "duty": out["width_px"] / P, "P_spread": float(np.std(steps) / P)})
    return out


def harmonic_cost(img: np.ndarray, pixel: float, period_m: float) -> float:
    """-ln |fundamental| of the column profile. A Gaussian blur sigma scales harmonic k by exp(-2 pi^2 k^2 sigma^2/P^2),
    so this is affine in sigma^2 (a parabola in focus and in stigY) and, unlike a box fit's sigma, keeps tracking
    blur up to ~P/2 (strategy component B)."""
    f = opm.as_float(img).mean(axis=0)
    x = np.arange(f.size)
    amp = abs(np.sum((f - f.mean()) * np.exp(-2j * np.pi * x * pixel / period_m))) / f.size
    return float(-np.log(max(amp, 1e-9)))


def solve_duty(inst: Instrument) -> Result:
    m = _api()
    g = m.Gates()
    tol = 0.03
    hfw = m.FOV_M["um-pic-grating-duty"]
    m._set(inst, "15 um view", mag=0.127 / hfw, res=m.RES, dwell=m.FOCUS_DWELL)
    pix = hfw / 1024
    min_px, max_px = max(0.26e-6 / pix, 6.0), 3.1e-6 / pix
    foc, last = m.focus_ladder_frame(inst, min_px, max_px)
    img, ro = last or m._frame(inst, "upright check")  # the ladder's last frame, if taken at the focus it left
    img, ro = m._upright(inst, img, ro, min_px, max_px)
    gp = m._grating_frame(img, m._pixel(ro), min_px, max_px)
    P0 = gp["P1_px"] * gp["pixel"] if gp.get("ok") else 0.65e-6
    # Tune focus and stigY here, at 15 um (~15 nm/px), not at the 7 nm/px measurement view: end to end on fake seed 1
    # the leftover errors (26 um focus, stigY 0.32) gave 10-13 px of blur at 7 nm/px, where the tooth fit's sigma
    # saturates (probes read 13.44 / 13.44 / 13.33 px) and the parabola is flat. Here they are half as many pixels,
    # and the parabola is fitted to harmonic_cost, not to the fit's sigma (which also read flat: 6.04 / 6.13 / 6.18).
    def tune_fn(im, px):
        return {**duty_frame(im, px), "cost": harmonic_cost(im, px, P0)}

    tuned15, _ = sharpen.sharpen(inst, tune_fn(img, m._pixel(ro)), tune_fn, tol)
    hfw = float(np.clip(11 * P0, 4e-6, 15e-6))
    m._set(inst, "11-period view", mag=0.127 / hfw, dwell=m.MEASURE_DWELL)
    img, ro = m._frame(inst, "frame A")
    fa = duty_frame(img, m._pixel(ro))
    tuned, fa = sharpen.sharpen(inst, {**fa, "cost": harmonic_cost(img, m._pixel(ro), P0)}, tune_fn, tol)
    frames = [fa]
    if not sharpen.spent(tuned):  # budget spent while tuning: answer from fa alone
        img, ro = m._frame(inst, "frame B")
        frames.append(duty_frame(img, m._pixel(ro)))
    good = [f for f in frames if f.get("ok")]
    if not good:
        return Result({}, 0.0, f"no tooth fits ({frames[0].get('why')})", debug={"frames": frames, "P0": P0})
    vals = [f["duty"] for f in good]
    value = float(np.mean(vals))
    f0 = good[0]
    g.check("G4 teeth", f0["n_fingers"] >= 5)
    g.check("G5 blur", f0["sigma_px"] <= max(3.0, 2 * tol * f0["width_px"]))
    g.check("G6 A/B", len(vals) == 2 and abs(vals[0] - vals[1]) / value <= tol / 4)
    g.check("G3b uniform", f0["width_spread"] <= tol / 2)
    g.check("G8 pitch vs 15 um", abs(f0["P_px"] * f0["pixel"] / P0 - 1) <= 0.01)
    g.check("G9 plausible", 0.2 <= value <= 0.8)
    g.check("polarity assumed", False)  # bright = raised, not proven in-run (see module docstring)
    tuned = tuned15 + tuned
    trace.emit("measure", "duty", params={"P0_um": P0 * 1e6, "hfw_um": hfw * 1e6, "tuned": tuned})
    why = (f"duty {value:.4f}: rim-box fits on {f0['n_fingers']} teeth at {hfw * 1e6:.1f} um, blur "
           f"{f0['sigma_px']:.1f} px, bright taken as raised; gates failed: {g.failed()}")
    return Result({"value": value}, g.confidence, why, debug={"frames": frames, "P0": P0, "focus": foc,
                                                              "tuned": tuned, "gates": g.passed})
