# Segmentation model (fine-tuned SAM)

Labels every pixel of a virtual-SEM image with the structure it belongs to, so the pipeline can find what to measure.
It is meant to find features; the measured number should still come from a sub-pixel edge fit.

**State (2026-12-16):** trial model for **soimems only**. Photonic, asic and metalens are not trained yet.

| Number in mask | Class | Score on unseen seed 7 (IOU, 1.0 = perfect) |
|---|---|---|
| 0 | background (also springs, leads, pads, etch holes) | 0.93 |
| 1 | moving finger (attached to the body) | 0.65 |
| 2 | fixed finger (attached to an anchor) | 0.67 |
| 3 | anchor | 0.95 |
| 4 | moving body | 0.98 |

**Known limits**

- Finger types get mixed up in noisy images, or when only a sliver of the body or anchor is in view.
- Tested only on generated frames (clean recordings that were cropped, rotated and made noisy). Not tested on tilted
  views or on images recorded at the real challenge settings.
- Trained on 1024x768 frames that are 60-220 um wide. Expect worse results outside that range.

## Use the model

1. Get `sam-vitb-soimems-trial.pt` (359 MB, too big for git) from the team's Google Drive: ask Varrun.
2. Install the model software once, in its own environment:
   `conda create -y -n microsam -c conda-forge --override-channels python=3.11 micro_sam=1.9.1`
3. From the repo root:

```bash
conda activate microsam
export PYTHONPATH=src PYTORCH_ENABLE_MPS_FALLBACK=1
python -m microscopy.segment.predict sam-vitb-soimems-trial.pt my_image.png --out runs/sam/predictions
```

This writes `my_image_overlay.png` (coloured, to look at) and `my_image_mask.png` (class numbers, to use in code; it
looks almost black). The first run also downloads the original SAM weights. No API key is needed.

```python
from microscopy.segment.predict import load, predict
model, classes = load("sam-vitb-soimems-trial.pt")
mask = predict(model, image)               # image: 2-D uint16 or uint8 array
anchor = mask == classes["anchor"]
```

## What each file is for

| File | Used for |
|---|---|
| `src/microscopy/segment/predict.py` | Run the model on images |
| `src/microscopy/segment/train.py` | Fine-tune the model |
| `src/microscopy/segment/evaluate.py` | Score a model on unseen seeds |
| `src/microscopy/segment/geometry.py`, `crops.py` | Masks and training frames |
| `scripts/scout.py` | Record images in the sandbox from a shot list (needs an API key) |
| `scripts/fit_soimems.py` | Draft a soimems geometry file by measuring edges; check the overlays by eye |
| `scripts/make_masks.py` | Turn a geometry file into masks and coloured overlays |
| `scripts/train_supervised.py` | Unattended training: restarts after a crash or freeze |
| `scripts/watch_training.sh` | Reports when an unattended run ends or needs help |
| `segmentation/geometry/soimems-<seed>.json` | Structure outlines for one seed, in micrometres |
| `segmentation/geometry/soimems-guess.json` | Rough starting positions for `fit_soimems.py` |
| `segmentation/shots/soimems-find.json` | Shot list: wide views used to aim |
| `segmentation/shots/soimems-train.json` | Shot list: the 96 training recordings |
| `segmentation/shots/shots1-3.json` | Shot lists: first scouting of all four specimens |

Seeds: 1-4 train, 6 validation, 7 test. Seeds divisible by 5 are the team's holdout and are never used here.

## Train again

Put the recordings in `runs/sam/train/soimems/<seed>/` (zip on the Drive, or record them again with `scout.py`), then:

```bash
python scripts/train_supervised.py --name my-run --minutes 480 --train-seeds 1 2 3 4 --val-seeds 6 --workers 2
python -m microscopy.segment.evaluate runs/sam/models/my-run/best.pt --seeds 7
```

The trial took 8 hours on an Apple M5 with 16 GB. On an NVIDIA machine add `--device cuda` (not tried yet).

How it was made, checks and full results: [docs/SAM_LOG.md](../docs/SAM_LOG.md).
