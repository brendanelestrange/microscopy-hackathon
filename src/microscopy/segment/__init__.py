"""Segmentation data: world-space geometry -> class masks, and challenge-like training frames.

    geometry.py   paint(geometry, wx, wy): class ids at world positions; overlay() for checking by eye
    crops.py      make_frame(): random view + blur + noise of a clean image, with the exactly matching mask
See docs/SAM_LOG.md.
"""
