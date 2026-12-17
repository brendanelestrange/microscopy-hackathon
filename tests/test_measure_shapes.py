"""Pad, lens, pillar and grating-duty measurements.

Drawn images copy the edge shapes seen live (docs: the module docstrings) and have an exact answer.
The live frames in tests/data/measure are unscored sandbox frames (seed 3, scripts/collect_closeups.py). Their expected
values are OUR measurements, checked only by agreement across views: they guard against regressions, they are not
ground truth.
"""

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from scipy import ndimage

from microscopy.measure.disc import measure_lens, measure_pillars
from microscopy.measure.exposure import clipped, unclipped_frame
from microscopy.measure.grating import measure_duty
from microscopy.measure.pad import measure_pad
from microscopy.measure.tracks import band_column, find_window

DATA = Path(__file__).parent / "data" / "measure"
RNG = np.random.default_rng(0)


def live(name: str) -> tuple[np.ndarray, float]:
    return np.array(Image.open(DATA / f"{name}.png")), json.loads((DATA / "pixels.json").read_text())[name]


# ---- pad --------------------------------------------------------------------------------------------------------
def drawn_pad(px: float, side: float, frame: float, blotches: bool = True) -> np.ndarray:
    """Background 100, buried-metal frame 110 (`frame` wide), a dark notch, the bright opening 200 with dark blotches."""
    y, x = np.mgrid[:768, :1024]
    cx, cy = 512, 384
    d = np.maximum(np.abs(x - cx), np.abs(y - cy)) * px  # square distance from the centre
    img = np.full((768, 1024), 100.0)
    img[d < side / 2] = 110.0
    img[(d < side / 2 - frame) & (d >= side / 2 - frame - 0.3e-6)] = 90.0  # passivation step
    img[d < side / 2 - frame - 0.3e-6] = 200.0
    if blotches:
        spots = ndimage.gaussian_filter(RNG.random((768, 1024)), 12) > 0.505
        img[(d < side / 2 - frame - 2e-6) & spots] = 95.0
    return ndimage.gaussian_filter(img, 1.0) + RNG.normal(0, 3, img.shape)


@pytest.mark.parametrize("side", [70e-6, 82e-6, 95e-6])
def test_pad_includes_the_buried_frame(side):
    px = 150e-6 / 1024
    value, det = measure_pad(drawn_pad(px, side, 3e-6), px)
    assert value == pytest.approx(side, abs=2 * px)
    assert det["opening_m"] < side - 5e-6


def test_pad_without_frame_is_refused_not_guessed_big():
    px = 150e-6 / 1024
    value, det = measure_pad(drawn_pad(px, 82e-6, 0.0, blotches=False), px)
    assert det["frame_found"] == [False, False]
    assert value == pytest.approx(82e-6 - 0.6e-6, abs=3 * px)  # the opening is all there is


def test_pad_live_seed3():
    img, px = live("s3_pad_fov150_rows300-460")
    value, _ = measure_pad(img, px)
    assert value == pytest.approx(81.9e-6, rel=0.004)  # 120 um view of the same pad: 81.43 um


# ---- lens -------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("diameter", [250e-6, 311e-6, 360e-6])
def test_lens_diameter_drawn(diameter):
    px = 520e-6 / 1024
    y, x = np.mgrid[:768, :1024]
    disc = np.hypot(x - 530.3, y - 370.7) * px < diameter / 2
    img = ndimage.gaussian_filter(np.where(disc, 180.0, 80.0), 1.5) + RNG.normal(0, 20, (768, 1024))
    value, det = measure_lens(img, px)
    assert value == pytest.approx(diameter, rel=0.002)
    assert det["rms_rel"] < 0.003


def test_lens_cut_off_by_the_frame_is_refused():
    px = 200e-6 / 1024
    y, x = np.mgrid[:768, :1024]
    img = np.where(np.hypot(x - 512, y - 384) * px < 155e-6, 180.0, 80.0) + RNG.normal(0, 5, (768, 1024))
    assert np.isnan(measure_lens(img, px)[0])


def test_lens_live_seed3():
    img, px = live("s3_lens_fov450_bin2")
    assert measure_lens(img, px)[0] == pytest.approx(311.1e-6, rel=0.002)  # 380 um view: 311.25 um


# ---- pillars ----------------------------------------------------------------------------------------------------
def drawn_pillars(px: float, diameter: float, period: float) -> np.ndarray:
    """Grey top, brightness rising towards the edge, a sharp fall at the edge, a dark halo on the floor (as live)."""
    y, x = np.mgrid[:768, :1024] * px
    dx = (x % period) - period / 2
    dy = (y % period) - period / 2
    r = np.hypot(dx, dy)
    rr = diameter / 2
    img = np.where(r < rr, 45 + 20 * np.clip((r - 0.5 * rr) / (0.5 * rr), 0, 1), 0.0)
    halo = (r >= rr) * (24 + 6 * np.clip((r - rr) / (0.8 * rr), 0, 1))
    img = img + halo
    return ndimage.gaussian_filter(img, 0.8) + RNG.normal(0, 2, img.shape)


@pytest.mark.parametrize("diameter", [0.2e-6, 0.25e-6, 0.3e-6])
def test_pillar_diameter_drawn(diameter):
    px = 5e-6 / 1024
    value, det = measure_pillars(drawn_pillars(px, diameter, 0.65e-6), px)
    assert value == pytest.approx(diameter, rel=0.02)
    assert det["pillars"] >= 10


def test_pillars_live_seed3():
    img, px = live("s3_pillars_fov8_crop")
    value, det = measure_pillars(img, px)
    assert value == pytest.approx(256e-9, rel=0.02)  # 254 nm at a 4 um view, 261 nm at 15 um
    assert det["spread"] < 0.03


# ---- grating duty -----------------------------------------------------------------------------------------------
def drawn_grating(px: float, pitch: float, duty: float) -> np.ndarray:
    """Tooth top brightening towards both walls, trench floor darkening towards both walls (as live)."""
    x = np.arange(1024) * px
    ph = (x % pitch) / pitch
    tooth = ph < duty
    to_wall_t = np.minimum(ph, duty - ph) * pitch
    to_wall_f = np.minimum(ph - duty, 1 - ph) * pitch
    row = np.where(tooth, 40 + 12 * np.exp(-to_wall_t / 40e-9), 40 - 8 * np.exp(-to_wall_f / 30e-9))
    row = ndimage.gaussian_filter1d(row, 1.0)
    return row[None, :] + RNG.normal(0, 3, (768, 1024))


@pytest.mark.parametrize("duty", [0.4, 0.52, 0.6])
def test_grating_duty_drawn(duty):
    px = 8e-6 / 1024
    value, _ = measure_duty(drawn_grating(px, 0.85e-6, duty), px)
    assert value == pytest.approx(duty, rel=0.015)


def test_grating_duty_live_seed3():
    img, px = live("s3_grating_fov8_rows100-300")
    assert measure_duty(img, px)[0] == pytest.approx(0.524, abs=0.008)  # 0.518 at 15 um, 0.529 at 4 um


# ---- ASIC window ------------------------------------------------------------------------------------------------
def test_window_and_band_centres():
    px = 400e-6 / 1024
    img = RNG.normal(100, 2, (768, 1024))
    left, width = 470, 500  # columns
    for b in range(4):
        lo = left + b * width // 4
        stripes = (np.arange(768)[:, None] // 2 % 2) if b % 2 == 0 else (np.arange(1024)[None, :] // 2 % 2)
        img[:, lo: lo + width // 4] += 30 * np.broadcast_to(stripes, (768, 1024))[:, lo: lo + width // 4]
    w = find_window(img, px)
    assert w is not None
    assert w[0] == pytest.approx(left, abs=3) and w[1] == pytest.approx(left + width, abs=3)
    assert band_column(w, 2) == pytest.approx(left + 1.5 * width / 4, abs=3)


# ---- exposure ---------------------------------------------------------------------------------------------------
class Saturating:
    """A detector whose output is scene * contrast + brightness, clipped to 16 bits."""

    def __init__(self):
        self.c = {"contrast": 60.0, "brightness": 10.0}
        self.scene = np.linspace(0, 1, 1024)[None, :].repeat(768, 0)
        self.writes = 0

    def controls(self):
        return dict(self.c)

    def set(self, **kw):
        self.writes += 1
        self.c.update(kw)

    def acquire(self):
        img = self.scene * self.c["contrast"] * 2000 + self.c["brightness"] * 1000 + 20000
        return np.clip(img, 0, 65535).astype(np.uint16), {"pixel": 1e-8}


def test_unclipped_frame_lowers_contrast_until_it_fits():
    inst = Saturating()
    img, _ = unclipped_frame(inst)
    assert max(clipped(img)) <= 0.002
    assert inst.writes >= 1


def test_unclipped_frame_leaves_a_good_frame_alone():
    inst = Saturating()
    inst.c = {"contrast": 20.0, "brightness": 0.0}
    unclipped_frame(inst)
    assert inst.writes == 0


# ---- the agent's one-frame tool -----------------------------------------------------------------------------------
def test_measure_feature_uses_the_challenge_method_then_falls_back():
    from microscopy import challenges
    from microscopy.measure import measure_feature

    spec = challenges.spec("um-asic-pad")
    img, px = live("s3_pad_fov150_rows300-460")
    m = measure_feature(img, {"pixel": px}, spec)
    assert m.method == "um-asic-pad" and m.value == pytest.approx(81.9e-6, rel=0.004)
    flat = np.full((768, 1024), 30000, dtype=np.uint16)
    m = measure_feature(flat, {"pixel": px}, spec)
    assert m.method != "um-asic-pad" and "dedicated_method_failed" in m.details
