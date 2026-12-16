"""Score a trained model on frames from given seeds. Runs in the `microsam` conda environment.

    PYTHONPATH=src <microsam python> -m microscopy.segment.evaluate runs/sam/models/soimems-trial/best.pt --seeds 7

Writes test_<seeds>.json (scores) and test_<seeds>.png (left: correct, right: model; the worst frames first).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from microscopy.segment.crops import LEVELS
from microscopy.segment.geometry import overlay
from microscopy.segment.train import Frames, build_model, forward


def iou(c: np.ndarray) -> np.ndarray:
    tp = np.diag(c).astype(float)
    total = c.sum(0) + c.sum(1) - tp
    return np.where(total > 0, tp / np.maximum(total, 1), np.nan)


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("checkpoint", type=Path)
    p.add_argument("--specimen", default="soimems")
    p.add_argument("--seeds", type=int, nargs="+", required=True)
    p.add_argument("--frames", type=int, default=60)
    p.add_argument("--data", type=Path, default=Path("runs/sam/train"))
    p.add_argument("--geometry", type=Path, default=Path("segmentation/geometry"))
    p.add_argument("--device", default="mps")
    a = p.parse_args(argv)
    assert all(s % 5 for s in a.seeds), "holdout seeds must never be used here"
    ck = torch.load(a.checkpoint, map_location="cpu", weights_only=False)
    classes = ck["classes"]
    names = [n for n, _ in sorted(classes.items(), key=lambda kv: kv[1])]
    n = len(names)
    model = build_model(n, a.device, freeze_encoder=True)
    model.load_state_dict(ck["model"])
    model.eval()
    conf, rows = np.zeros((len(LEVELS), n, n), np.int64), []
    data = Frames(a.data, a.geometry, a.specimen, a.seeds, a.frames, fixed=True)
    with torch.no_grad():
        for i in range(len(data)):
            x, y, level = data[i]
            t, q = y.numpy(), forward(model, x[None].to(a.device)).argmax(1)[0].cpu().numpy()
            c = np.bincount((t * n + q).ravel(), minlength=n * n).reshape(n, n)
            conf[level] += c
            here = [k for k in range(1, n) if c[k].sum() > 2000]  # named classes really in this frame
            rows.append((float(np.mean(iou(c)[here])) if here else 1.0, i, x[0].numpy(), t.astype(np.uint8), q.astype(np.uint8)))
    total = conf.sum(0)
    out = {"checkpoint": str(a.checkpoint), "step": ck["step"], "seeds": a.seeds, "frames": a.frames,
           "iou": dict(zip(names, iou(total).round(3).tolist(), strict=True)), "mean_iou": round(float(np.nanmean(iou(total)[1:])), 4),
           "mean_iou_by_level": {k: round(float(np.nanmean(iou(conf[j])[1:])), 3) for j, k in enumerate(LEVELS)},
           "row_percent_true_to_predicted": {names[k]: dict(zip(names, (100 * total[k] / max(total[k].sum(), 1)).round(1).tolist(), strict=True)) for k in range(n)},
           "frame_scores": sorted(round(r[0], 3) for r in rows)}
    stem = a.checkpoint.parent / ("test_" + "_".join(map(str, a.seeds)))
    stem.with_suffix(".json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))
    rows.sort(key=lambda r: r[0])
    pick = rows[:4] + [rows[len(rows) // 2], rows[-1]]
    sheet = Image.new("RGB", (1536, 288 * 3))
    for k, (_, _, im, t, q) in enumerate(pick):
        for j, m in enumerate((t, q)):
            sheet.paste(overlay(im, m, classes).resize((384, 288)), (768 * (k % 2) + 384 * j, 288 * (k // 2)))
    sheet.save(stem.with_suffix(".png"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
