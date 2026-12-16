"""Repeat spacing, on drawn patterns and on the simulator."""

import numpy as np
import pytest
from scipy import ndimage

from microscopy import challenges, measure
from microscopy.harness import truth
from microscopy.instrument.fake import FakeInstrument
from microscopy.measure.periodic import measure_period

PX = 15e-6 / 1024


def drawn_teeth(pitch: float, duty: float, noise: float = 0.2) -> np.ndarray:
    """Teeth with bright rims on both edges: these make overtones stronger than the true spacing, as live."""
    x = (np.arange(1024) * PX) % pitch
    row = 0.3 + 0.1 * (x < duty * pitch)
    for edge in (0.02 * pitch, duty * pitch):
        row[np.abs(x - edge) < 0.03e-6] = 1.0
    return ndimage.gaussian_filter1d(row, 1.5) + np.random.default_rng(0).normal(0, noise, (768, 1024))


@pytest.mark.parametrize("pitch", [0.45e-6, 0.868e-6, 1.028e-6])
@pytest.mark.parametrize("duty", [0.35, 0.5, 0.65])
def test_drawn_teeth_give_the_true_spacing_not_an_overtone(pitch, duty):
    value, spread, _ = measure_period(drawn_teeth(pitch, duty), PX)
    assert value == pytest.approx(pitch, rel=0.003)
    assert spread < 0.005


def test_static_has_no_spacing():
    assert np.isnan(measure_period(np.random.default_rng(1).normal(0.5, 0.1, (768, 1024)), PX)[0])


@pytest.mark.parametrize("cid", ["um-lens-period", "um-pic-grating-pitch"])
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_simulator(cid, seed):
    inst = FakeInstrument.for_challenge(cid, seed=seed)
    truth.make_aligned(inst)
    truth.go_to_target(inst, cid)
    res = measure.solve(inst, challenges.briefing(cid))
    assert res.answer["value"] == pytest.approx(truth.target(inst, cid)["value"], rel=0.005)
