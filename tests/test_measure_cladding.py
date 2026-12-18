"""um-pic-cladding tilted-view band reading on synthetic profiles (floor | foot line | face | rim line | top)."""

import numpy as np
import pytest

from microscopy.measure import cladding


def _frame(band: float, face: float, sigma: float = 9.0, rim_at: float = 600.0, seed: int = 0) -> np.ndarray:
    x = np.arange(1024, dtype=float)
    q = [0.40, face, 0.45, 0.12, 0.15, rim_at - band, rim_at, sigma]
    row = cladding._model(x, q)
    rng = np.random.default_rng(seed)
    img = row[None, :] + rng.normal(0, 0.03, (768, 1024))
    return np.clip(img * 65535, 0, 65535).astype(np.uint16)


@pytest.mark.parametrize(("band", "face"), [(175.0, 0.33), (45.0, 0.40), (35.0, 0.42)])
def test_band_frame_reads_foot_to_rim(band, face):
    img = _frame(band, face)
    f = cladding.band_frame(img, 5e-9, floor_left=True)
    assert f["ok"]
    assert f["band_px"] == pytest.approx(band, rel=0.02)
    # the model-free reading runs long once the band is under ~4 blur sigma (35 px at 9 px: +5 %)
    assert cladding.band_extrema(img) == pytest.approx(band, rel=0.04 if band >= 45 else 0.07)


def test_ratio_of_two_bands():
    wall = cladding.band_frame(_frame(175.0, 0.33, seed=1), 5e-9, floor_left=True)
    block = cladding.band_frame(_frame(45.0, 0.40, seed=2), 5e-9, floor_left=True)
    assert wall["band_px"] / block["band_px"] == pytest.approx(175.0 / 45.0, rel=0.02)


def test_layout_needs_a_block():
    flat = np.random.default_rng(0).normal(1000, 30, (768, 1024))
    assert not cladding.find_layout(flat, 3.1e-7, 0.88)["ok"]
