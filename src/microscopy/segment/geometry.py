"""Class masks from a hand-checked geometry file (segmentation/geometry/<specimen>-<seed>.json).

Shapes are in world micrometres (0, 0 = stage centre, +x right, +y down at zero tilt/rotation), painted in order.
"""

from __future__ import annotations

from itertools import product

import numpy as np
from PIL import Image, ImageDraw

COLORS = [(0, 0, 0), (255, 70, 70), (60, 150, 255), (255, 200, 0), (60, 210, 110), (200, 90, 255), (0, 220, 220)]


def frame_world_um(ro: dict, shape: tuple[int, int]) -> tuple[np.ndarray, np.ndarray]:
    """World (x, y) in um of every pixel of a flat, unrotated image with readouts `ro`."""
    h, w = shape
    px = ro["pixel"] * 1e6
    x = (np.arange(w) - w / 2) * px - ro["stage"]["x"] * 1e6
    y = (np.arange(h) - h / 2) * px - ro["stage"]["y"] * 1e6
    return np.meshgrid(x, y)


def paint(geo: dict, wx: np.ndarray, wy: np.ndarray) -> np.ndarray:
    """Class id (uint8) at each world position. Exact for any view: nothing is interpolated."""
    mask = np.zeros(wx.shape, np.uint8)
    for s in geo["shapes"]:
        nx, dx = s.get("repeat_x", (1, 0))
        ny, dy = s.get("repeat_y", (1, 0))
        for i, j in product(range(nx), range(ny)):
            x0, x1 = (v + i * dx for v in s["x"])
            y0, y1 = (v + j * dy for v in s["y"])
            if s.get("kind") == "ellipse":
                inside = ((2 * wx - x0 - x1) / (x1 - x0)) ** 2 + ((2 * wy - y0 - y1) / (y1 - y0)) ** 2 <= 1
            else:
                inside = (wx >= x0) & (wx < x1) & (wy >= y0) & (wy < y1)
            mask[inside] = geo["classes"][s["class"]]
    return mask


def overlay(img: np.ndarray, mask: np.ndarray, classes: dict[str, int]) -> Image.Image:
    """Image with each class tinted and outlined, plus a colour key."""
    lo, hi = np.percentile(img, [0.5, 99.5])
    g = np.repeat((np.clip((img.astype(float) - lo) / max(hi - lo, 1e-9), 0, 1) * 255)[..., None], 3, axis=2)
    col = np.array(COLORS, float)[mask]
    edge = np.zeros(mask.shape, bool)
    edge[1:] |= mask[1:] != mask[:-1]
    edge[:, 1:] |= mask[:, 1:] != mask[:, :-1]
    out = np.where((mask > 0)[..., None], 0.65 * g + 0.35 * col, g)
    out[edge] = (255, 255, 255)
    im = Image.fromarray(out.astype(np.uint8))
    draw = ImageDraw.Draw(im)
    named = [(n, c) for n, c in classes.items() if c]
    draw.rectangle((0, 0, 150, 14 * len(named) + 6), fill=(0, 0, 0))
    for k, (name, c) in enumerate(named):
        draw.text((6, 3 + 14 * k), name.replace("_", " "), fill=COLORS[c])
    return im
