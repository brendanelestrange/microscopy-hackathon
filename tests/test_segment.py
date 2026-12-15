"""Segmentation data: masks follow the geometry, and frames stay aligned with their masks."""

import numpy as np

from microscopy.segment.crops import H, W, make_frame, view_world_um
from microscopy.segment.geometry import frame_world_um, paint

GEO = {"classes": {"background": 0, "pad": 1, "dot": 2},
       "shapes": [{"class": "pad", "x": [-60, 20], "y": [-40, 30]},
                  {"class": "dot", "kind": "ellipse", "x": [40, 60], "y": [0, 20], "repeat_y": [2, 30]}]}
RO = {"pixel": 300e-6 / W, "hfw": 300e-6, "stage": {"x": 0.0, "y": 0.0, "tilt": 0, "rot": 0}}


def test_paint_shapes_and_repeats():
    x, y = np.array([0.0, 50.0, 50.0, 50.0]), np.array([0.0, 10.0, 40.0, 25.0])
    assert paint(GEO, x, y).tolist() == [1, 2, 2, 0]


def test_view_matches_flat_frame_and_tilt_foreshortens():
    flat = frame_world_um(RO, (H, W))
    np.testing.assert_allclose(view_world_um(300, 0, 0, 0, 0, 0), flat, atol=1e-9)
    _, y = view_world_um(300, 0, 0, 0, 0.5, 0)
    np.testing.assert_allclose(y, flat[1] / np.cos(0.5))


def test_frames_stay_aligned_with_masks():
    src = (np.where(paint(GEO, *frame_world_um(RO, (H, W))) > 0, 0.8, 0.2) * 65535).astype(np.uint16)
    rng = np.random.default_rng(0)
    for level, need in (("mild", 0.9), ("medium", 0.6)):
        img, mask, _ = make_frame(GEO, [(src, RO)], level, rng)
        assert img.shape == mask.shape == (H, W) and set(np.unique(mask)) <= {0, 1, 2}
        smooth = img.reshape(H // 8, 8, W // 8, 8).mean(axis=(1, 3))
        share = (mask > 0).reshape(H // 8, 8, W // 8, 8).mean(axis=(1, 3))
        assert np.corrcoef(smooth.ravel(), share.ravel())[0, 1] > need
