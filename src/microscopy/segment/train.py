"""Fine-tune Meta's original SAM (ViT-B) to label every pixel with a class. Runs in the `microsam` conda environment.

    PYTHONPATH=src <microsam python> -m microscopy.segment.train --name soimems-trial --minutes 480
    ... --steps 30 --name speed-test           # short timed test
    ... --freeze-encoder                       # lighter: train only the small decoder parts
    ... --resume                               # continue from the last checkpoint

Training frames are made on the fly (crops.make_frame), so the model never sees the same frame twice. Validation
uses a fixed set of frames from a seed that is never trained on. Writes runs/sam/models/<name>/: best.pt, last.pt,
log.jsonl, val.png. Nothing here needs the internet once the SAM weights are downloaded.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from functools import partial
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.utils.checkpoint import checkpoint
from torch.utils.data import DataLoader, Dataset, get_worker_info

from microscopy.segment.crops import LEVELS, load_sources, make_frame
from microscopy.segment.geometry import overlay

MODEL = "vit_b"
PATCH = (768, 1024)  # whole frames: telling finger types apart needs the surroundings


def to_tensor(img: np.ndarray) -> torch.Tensor:
    """uint16 frame -> 3 x H x W float in 0..255, stretched between percentiles (same step needed at inference)."""
    lo, hi = np.percentile(img[::4, ::4], [0.5, 99.5])
    g = np.clip((img.astype(np.float32) - lo) / max(hi - lo, 1), 0, 1).astype(np.float32) * 255
    return torch.from_numpy(g)[None].repeat(3, 1, 1)


class Frames(Dataset):
    """Random challenge-like frames from several seeds of one specimen. fixed=True: same frames every time."""

    def __init__(self, data: Path, geometry: Path, specimen: str, seeds: list[int], n: int, fixed: bool):
        self.items = [(json.loads((geometry / f"{specimen}-{s}.json").read_text()), load_sources(data / specimen / str(s)))
                      for s in seeds]
        self.n, self.fixed, self.rng = n, fixed, None

    def __len__(self):
        return self.n

    def __getitem__(self, i):
        if self.fixed:
            rng = np.random.default_rng(10_000 + i)
        else:
            if self.rng is None:  # one independent stream per worker
                w = get_worker_info()
                self.rng = np.random.default_rng([time.time_ns(), w.id if w else 0])
            rng = self.rng
        geo, sources = self.items[i % len(self.items) if self.fixed else rng.integers(len(self.items))]
        level = list(LEVELS)[i % len(LEVELS)]
        img, mask, _ = make_frame(geo, sources, level, rng)
        return to_tensor(img), torch.from_numpy(mask.astype(np.int64)), i % len(LEVELS)


def build_model(n_classes: int, device: str, freeze_encoder: bool):
    from micro_sam.training import get_trainable_sam_model

    # n_classes mask outputs replace SAM's three; the mismatched output layers start fresh, the rest is original SAM
    model = get_trainable_sam_model(model_type=MODEL, device=device, num_multimask_outputs=n_classes,
                                    flexible_load_checkpoint=True, freeze=["image_encoder"] if freeze_encoder else None)
    if not freeze_encoder:  # recompute each block in the backward pass instead of storing it: fits in 16 GB
        for block in model.sam.image_encoder.blocks:
            block.forward = partial(checkpoint, block.forward, use_reentrant=False)
    return model


def forward(model, x: torch.Tensor) -> torch.Tensor:
    """Class scores, B x classes x H x W."""
    size = tuple(x.shape[-2:])
    emb, inputs = model.image_embeddings_oft([{"image": im, "original_size": size} for im in x])
    return torch.cat([o["masks"] for o in model(inputs, emb, multimask_output=True)])


def loss_fn(scores: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
    """Cross entropy + Dice averaged over the classes present (so thin fingers count as much as big areas)."""
    ce = torch.nn.functional.cross_entropy(scores, y)
    p = scores.softmax(1)
    t = torch.nn.functional.one_hot(y, scores.shape[1]).permute(0, 3, 1, 2).to(p.dtype)
    inter, total = (p * t).sum((0, 2, 3)), (p + t).sum((0, 2, 3))
    present = t.sum((0, 2, 3)) > 0
    return ce + (1 - (2 * inter + 1) / (total + 1))[present].mean()


@torch.no_grad()
def validate(model, loader, n_classes: int, device: str):
    """IOU per class, overall and per difficulty level, from summed pixel counts."""
    model.eval()
    conf = torch.zeros(len(LEVELS), n_classes, n_classes, dtype=torch.int64)
    shown = []
    for x, y, lv in loader:
        pred = forward(model, x.to(device)).argmax(1).cpu()
        for p, t, k in zip(pred, y, lv, strict=True):
            conf[k] += torch.bincount(t.flatten() * n_classes + p.flatten(), minlength=n_classes**2).reshape(n_classes, -1)
        if len(shown) < 6:
            shown.append((x[0, 0].numpy(), y[0].numpy().astype(np.uint8), pred[0].numpy().astype(np.uint8)))
    model.train()

    def iou(c):
        tp = c.diagonal().float()
        return (tp / (c.sum(0) + c.sum(1) - tp).clamp(min=1)).tolist()

    return iou(conf.sum(0)), {name: iou(conf[k]) for k, name in enumerate(LEVELS)}, shown


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--specimen", default="soimems")
    p.add_argument("--train-seeds", type=int, nargs="+", default=[1, 2, 3, 4])
    p.add_argument("--val-seeds", type=int, nargs="+", default=[6])
    p.add_argument("--data", type=Path, default=Path("runs/sam/train"))
    p.add_argument("--geometry", type=Path, default=Path("segmentation/geometry"))
    p.add_argument("--minutes", type=float, default=480)
    p.add_argument("--steps", type=int, default=10**9)
    p.add_argument("--val-every", type=int, default=250)
    p.add_argument("--val-frames", type=int, default=24)
    p.add_argument("--batch", type=int, default=1)
    p.add_argument("--lr", type=float, default=1e-5, help="the paper's value; new output layers use 10x")
    p.add_argument("--freeze-encoder", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--device", default="mps")
    a = p.parse_args(argv)
    for s in a.train_seeds + a.val_seeds:
        assert s % 5, "holdout seeds must never be used here"
    assert not set(a.train_seeds) & set(a.val_seeds)

    out = Path("runs/sam/models") / a.name
    out.mkdir(parents=True, exist_ok=True)
    train = Frames(a.data, a.geometry, a.specimen, a.train_seeds, 10**7, fixed=False)
    val = Frames(a.data, a.geometry, a.specimen, a.val_seeds, a.val_frames, fixed=True)
    classes = train.items[0][0]["classes"]
    names = [n for n, _ in sorted(classes.items(), key=lambda kv: kv[1])]
    train_loader = DataLoader(train, batch_size=a.batch, num_workers=a.workers, persistent_workers=a.workers > 0)
    val_loader = DataLoader(val, batch_size=1, num_workers=min(a.workers, 2))

    model = build_model(len(names), a.device, a.freeze_encoder)
    model.train()
    fresh, old = [], []
    for n, w in model.named_parameters():
        if w.requires_grad:
            (fresh if "output_hypernetworks" in n or "iou_prediction_head" in n or "iou_token" in n or "mask_tokens" in n
             else old).append(w)
    opt = torch.optim.AdamW([{"params": old, "lr": a.lr}, {"params": fresh, "lr": 10 * a.lr}], weight_decay=0.01)
    step, best, used = 0, -1.0, 0.0
    for path in (out / "last.pt", out / "previous.pt") if a.resume else ():
        if not path.exists():
            continue
        try:
            ck = torch.load(path, map_location="cpu", weights_only=False)
            model.load_state_dict(ck["model"])
            opt.load_state_dict(ck["opt"])
        except Exception as e:  # noqa: BLE001  damaged file: fall back to the one before it
            print(f"could not load {path}: {e!r}", flush=True)
            continue
        step, best, used = ck["step"], ck["best"], ck["minutes"]
        del ck
        break
    print(f"{sum(w.numel() for w in old + fresh) / 1e6:.1f}M trainable parameters, device {a.device}, "
          f"train seeds {a.train_seeds}, val seeds {a.val_seeds}, starting at step {step}", flush=True)
    log = (out / "log.jsonl").open("a")
    t0, t_step, losses, first = time.time(), time.time(), [], step
    minutes = lambda: used + (time.time() - t0) / 60

    def save(path: Path, full: bool):
        ck = {"model": model.state_dict(), "step": step, "best": best, "minutes": minutes(), "classes": classes,
              "args": {k: str(v) for k, v in vars(a).items()}}
        if full:
            ck["opt"] = opt.state_dict()
            if path.exists():
                path.replace(out / "previous.pt")
        torch.save(ck, path.with_suffix(".tmp"))
        path.with_suffix(".tmp").replace(path)  # never leave a half-written checkpoint

    def check():
        nonlocal best
        all_iou, per_level, shown = validate(model, val_loader, len(names), a.device)
        score = float(np.mean(all_iou[1:]))  # mean over the named classes, background left out
        row = {"step": step, "minutes": round(minutes(), 1), "val_mean_iou": round(score, 4),
               "val_iou": dict(zip(names, np.round(all_iou, 3).tolist(), strict=True)),
               "val_mean_iou_by_level": {k: round(float(np.mean(v[1:])), 3) for k, v in per_level.items()}}
        log.write(json.dumps(row) + "\n")
        log.flush()
        print(json.dumps(row), flush=True)
        sheet = Image.new("RGB", (1024, 384 * len(shown)))
        for i, (im, t, q) in enumerate(shown):  # left: correct answer, right: model
            for j, m in enumerate((t, q)):
                sheet.paste(overlay(im, m, classes).resize((512, 384)), (512 * j, 384 * i))
        sheet.save(out / "val.png")
        if score > best:
            best = score
            save(out / "best.pt", full=False)
        save(out / "last.pt", full=True)

    bad = 0
    for x, y, _ in train_loader:
        if bad >= 20:  # exit with an error: the supervisor restarts from the last good checkpoint
            raise RuntimeError("20 frames in a row gave a non-finite loss or gradient")
        if step - first >= a.steps or minutes() >= a.minutes:
            break
        opt.zero_grad(set_to_none=True)
        loss = loss_fn(forward(model, x.to(a.device)), y.to(a.device))
        if not math.isfinite(loss.item()):
            print(f"step {step}: loss is {loss.item()}, skipping this frame", flush=True)
            bad += 1
            continue
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(old + fresh, 1.0).item()
        if not math.isfinite(norm):  # never let a bad gradient into the weights
            print(f"step {step}: gradient is {norm}, skipping this frame", flush=True)
            bad += 1
            continue
        bad = 0
        opt.step()
        step += 1
        losses.append(loss.item())
        if step % 10 == 0:
            dt = (time.time() - t_step) / 10
            mem = torch.mps.driver_allocated_memory() / 1e9 if a.device == "mps" else 0
            log.write(json.dumps({"step": step, "loss": round(float(np.mean(losses[-10:])), 4), "s_per_step": round(dt, 2)}) + "\n")
            print(f"step {step} loss {np.mean(losses[-10:]):.3f} {dt:.2f} s/step, GPU memory {mem:.1f} GB", flush=True)
            t_step = time.time()
        if step % a.val_every == 0:
            check()
            t_step = time.time()
    check()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
