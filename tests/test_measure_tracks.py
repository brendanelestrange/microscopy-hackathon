"""measure/tracks.py: periodic track width on live-like frames (drift shear, halo ramps, dose shrink).

The live crops in tests/data/live are cut from the scored 2026-12-17 ASIC runs (frames.json says which frame).
Their expected values are the full-frame readings documented in docs/LIVE_CALIBRATION.md.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from microscopy.measure import tracks

LIVE = Path(__file__).parent / "data" / "live"
PX_7938 = 0.127 / 7937.5 / 1024
PX_21167 = 0.127 / 21166.666666666668 / 1024


def _live(name: str) -> np.ndarray:
    return np.array(Image.open(LIVE / name)).astype(float)


def _tracks(width_px: float, period_px: float, w: int = 1024, h: int = 384, shear: bool = False,
            halo: bool = False, seed: int = 0) -> np.ndarray:
    """Vertical bright tracks: sharp-edged plateau, optional V-shaped halo in the spaces, row-block shear."""
    rng = np.random.default_rng(seed)
    x = np.arange(w * 8) / 8.0  # supersampled, then binned to px
    ph = np.mod(x - 7.3, period_px)
    on = ph < width_px
    prof = np.where(on, 40000.0, 20000.0)
    if halo:
        d = np.minimum(ph - width_px, period_px - ph)  # distance into the space from the nearest track
        prof = np.where(on, prof, 24000.0 - 6000.0 * d / (period_px - width_px))
    prof = prof.reshape(w, 8).mean(axis=1)
    img = np.empty((h, w))
    for r0 in range(0, h, 48):
        s = rng.uniform(-20, 20) if shear else 0.0
        img[r0:r0 + 48] = np.interp(np.arange(w) - s, np.arange(w), prof)
    return img + rng.normal(0, 800, img.shape)


@pytest.mark.parametrize("shear,halo", [(False, False), (True, False), (False, True), (True, True)])
def test_width_exact_under_shear_and_halo(shear, halo):
    out = tracks.track_frame(_tracks(52.0, 131.0, shear=shear, halo=halo), 1.0)
    assert out["ok"], out
    assert out["W_px"] == pytest.approx(52.0, rel=0.01)
    assert out["P_px"] == pytest.approx(131.0, rel=0.01)


def test_horizontal_tracks_are_transposed():
    out = tracks.track_frame(_tracks(30.0, 77.0, w=768, h=1024).T, 1.0)
    assert out["ok"] and out["orient"] == "H"
    assert out["W_px"] == pytest.approx(30.0, rel=0.015)


def test_live_m4_fresh_frame():
    """Scored M4 run, frame 15: the first clean frame on the site. 805 nm was scored wrong (2 % tolerance)."""
    out = tracks.track_frame(_live("m4_f15_7938.png"), PX_7938)
    assert out["ok"] and out["orient"] == "V"
    assert 950e-9 <= out["W_m"] <= 990e-9
    assert 2000e-9 <= out["P_m"] <= 2090e-9
    assert out["W_spread"] < 0.05


def test_live_m4_dose_shrink():
    """Same site 46 frames later reads ~18 % narrower at the same pitch: the dose effect the solver must avoid."""
    fresh = tracks.track_frame(_live("m4_f15_7938.png"), PX_7938)
    dosed = tracks.track_frame(_live("m4_f61_7938.png"), PX_7938)
    assert dosed["W_m"] < 0.88 * fresh["W_m"]
    assert dosed["P_m"] == pytest.approx(fresh["P_m"], rel=0.02)


def test_live_m1_horizontal_dosed_frame():
    out = tracks.track_frame(_live("m1_f60_21167.png"), PX_21167)
    assert out["ok"] and out["orient"] == "H"
    assert 215e-9 <= out["W_m"] <= 240e-9  # a dosed frame: the fresh M1 width is ~300 nm (LIVE_CALIBRATION.md)


def test_zero_dose_uses_first_frame():
    w0, slope = tracks.zero_dose([965.0, 908.0, 879.0, 842.0])
    assert w0 == 965.0 and slope < -30
    assert tracks.zero_dose([500.0])[0] == 500.0
