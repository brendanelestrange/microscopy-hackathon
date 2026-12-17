"""Measure: estimators on synthetic arrays with known answers, and solve() end to end on the fake microscope."""

import math

import numpy as np
import pytest
from scipy import ndimage

from microscopy import challenges, measure
from microscopy.harness import truth
from microscopy.instrument.fake import FakeInstrument
from microscopy.measure import disc, lattice, opm

RNG = np.random.default_rng(0)


def _bars(period: float, duty: float, shape=(768, 1024), blur=1.5, noise=0.05, angle_deg=0.0) -> np.ndarray:
    yy, xx = np.indices(shape, dtype=float)
    u = xx * math.cos(math.radians(angle_deg)) + yy * math.sin(math.radians(angle_deg))
    img = ((u % period) < duty * period).astype(float)
    return ndimage.gaussian_filter(img, blur) + noise * RNG.standard_normal(shape)


def test_harmonic_period_picks_the_fundamental_not_a_harmonic():
    # unequal duty: the 2nd harmonic is strong, the period must still come out as P, not P/2
    img = _bars(40.0, 0.5, noise=0.02)
    img += 0.6 * _bars(20.0, 0.5, noise=0.0)  # strong P/2 component
    rows = np.stack([opm.sheared_profile(img[r:r + 32], 0.0) for r in range(0, 768 - 31, 32)])
    pc = opm.harmonic_period(rows, 8, 200)
    assert pc is not None
    assert abs(pc.period / 40.0 - 1) < 0.01


def test_comb_fit_recovers_period_from_two_edge_types():
    p = 37.3
    x = np.concatenate([np.arange(20) * p + 5.0, np.arange(20) * p + 5.0 + 0.45 * p])
    s = np.concatenate([np.ones(20), -np.ones(20)])
    o = np.argsort(x)
    # start 0.5 % off, as from the ACF estimate (its error on fake frames is < 0.1 %)
    fit = opm.comb_fit(x[o] + 0.1 * RNG.standard_normal(40), s[o], 37.1, max_types=4)
    assert fit is not None and abs(fit.period / p - 1) < 1e-3


def test_line_angle_then_refine_finds_tilt():
    img = _bars(30.0, 0.5, angle_deg=5.0)
    phi, snr = opm.line_angle(img, 6, 200)  # coarse: FFT-bin resolution
    assert snr > 8
    assert abs(abs(math.degrees(phi)) - 5.0) < 1.0
    phi = opm.refine_angle(img, phi, 30.0 / math.cos(phi))
    assert abs(abs(math.degrees(phi)) - 5.0) < 0.1


def test_lattice_period_on_square_dots():
    a = 31.7
    yy, xx = np.indices((768, 1024), dtype=float)
    dots = (np.hypot((xx % a) - a / 2, (yy % a) - a / 2) < 0.25 * a).astype(float)
    img = ndimage.gaussian_filter(dots, 1.2) + 0.05 * RNG.standard_normal(dots.shape)
    lat = lattice.measure_lattice(img, 8, 120)
    assert lat is not None
    assert abs(lat.a_x / a - 1) < 2e-3 and abs(lat.a_y / a - 1) < 2e-3


def test_disc_radius_with_edge_rim():
    r_true = 180.4
    yy, xx = np.indices((768, 1024), dtype=float)
    rr = np.hypot(xx - 515.3, yy - 380.8)
    # bright rim just inside the edge, as on live frames (main PR 12: "fake: draw the SEM edge rim inside features")
    img = (rr < r_true).astype(float) * (1 + 0.8 * np.exp(-0.5 * ((rr - (r_true - 1.5)) / 1.5) ** 2))
    img = ndimage.gaussian_filter(img, 1.5) + 0.03 * RNG.standard_normal(img.shape)
    d = disc.measure_disc(img)
    assert d is not None
    assert abs(d.r / r_true - 1) < 2e-3


@pytest.mark.parametrize("cid", ["um-mems-pitch", "um-pic-grating-pitch", "um-lens-period", "um-lens-diameter"])
def test_solve_on_fake_target_within_tolerance(cid):
    inst = FakeInstrument.for_challenge(cid, 1)
    truth.make_aligned(inst)
    assert truth.go_to_target(inst, cid)
    res = measure.solve(inst, challenges.briefing(cid))
    want = truth.target(inst, cid)["value"]
    tol = challenges.spec_for(challenges.briefing(cid)).tolerance
    assert abs(res.answer["value"] / want - 1) < tol


def test_unbuilt_challenge_returns_no_answer():
    inst = FakeInstrument.for_challenge("um-asic-pad", 1)
    res = measure.solve(inst, challenges.briefing("um-asic-pad"))
    assert res.answer == {} and res.confidence == 0.0
