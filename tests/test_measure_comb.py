"""MEMS comb measuring, on a drawn comb with known sizes and on the simulator."""

import numpy as np
import pytest
from scipy import ndimage

from microscopy import challenges, measure
from microscopy.harness import truth
from microscopy.instrument.fake import FakeInstrument
from microscopy.measure.comb import measure_comb

PX = 58.6e-9


def drawn_comb(pitch=19.96e-6, width=3.4e-6, gap=2.34e-6, offset=2.1e-6, blur_px=1.5, noise=0.15):
    x = np.arange(1024) * PX
    img = np.full(1024, 0.2)
    for k in range(-1, 5):
        for left in (offset + k * pitch, offset + k * pitch + width + gap):
            inside = (x >= left) & (x < left + width)
            img[inside] = 0.5
            img[inside & ((x < left + 0.15e-6) | (x >= left + width - 0.15e-6))] = 1.0  # bright rims, as on real images
    row = ndimage.gaussian_filter1d(img, blur_px)
    return row + np.random.default_rng(0).normal(0, noise, (768, 1024))


@pytest.mark.parametrize(("quantity", "true", "tolerance"), [
    ("pitch", 19.96e-6, 0.002), ("width", 3.4e-6, 0.02), ("gap", 2.34e-6, 0.03)])
def test_drawn_comb(quantity, true, tolerance):
    value, spread, strips = measure_comb(drawn_comb(), PX, quantity)
    assert value == pytest.approx(true, rel=tolerance)
    assert spread < 0.01 and strips == 8


def test_static_is_not_measured():
    noise = np.random.default_rng(1).normal(0.5, 0.1, (768, 1024))
    value, spread, _ = measure_comb(noise, PX, "pitch")
    assert np.isnan(value) or spread > 0.01


# Pitch only: the simulator draws its fingers about 10 % wider than the width it reports as true (seed 2: 2.98 um
# claimed, 3.3 um in its own noise-free picture), so width and gap cannot be checked there.
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_pitch_on_the_simulator(seed):
    cid = "um-mems-pitch"
    inst = FakeInstrument.for_challenge(cid, seed=seed)
    truth.make_aligned(inst)
    truth.go_to_target(inst, cid)
    res = measure.solve(inst, challenges.briefing(cid))
    assert res.answer["value"] == pytest.approx(truth.target(inst, cid)["value"], rel=0.005)
