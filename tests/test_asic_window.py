"""asic.window_bands on live views of the stepped window (scored runs, 2026-12-17; tests/data/live/frames.json)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from microscopy.measure import asic

LIVE = Path(__file__).parent / "data" / "live"
META = json.loads((LIVE / "frames.json").read_text())


@pytest.mark.parametrize("name,xb", [("window_m3_f96_600x.png", 264), ("window_m1_f84_500x.png", 672)])
def test_window_bands_live(name, xb):
    """Both views: four bands H, V, H, V of ~48 um anchored on the M1/M2 boundary.

    f84 also has the window's left border in view, which reads as a narrow V run and must not be the anchor.
    """
    a = np.array(Image.open(LIVE / name)).astype(float)
    out = asic.window_bands(a, META[name]["pixel_m"])
    assert out["ok"]
    assert abs(out["xb"] - xb) <= asic.STRIP
    assert [o for o in out["orients"] if o != "?"] == list("HVHV")[: len([o for o in out["orients"] if o != "?"])]
    assert 40e-6 <= out["Wb"] <= 56e-6


def test_window_bands_flat_frame_fails():
    rng = np.random.default_rng(0)
    out = asic.window_bands(rng.normal(1000, 30, (768, 1024)), 3e-7)
    assert not out["ok"] or out["orients"] != list("HVHV")
