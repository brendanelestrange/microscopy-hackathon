# Segmentation model (SAM fine-tuning): work log

A record of what was actually done, in order, with enough detail to explain or repeat it.
Ideas that were only discussed are not listed. Owner: Varrun Prakash.

**Status (2026-12-15):** scouting finished (59 images); first masks made and approved for soimems. No training yet.

## Background

**Goal.** Fine-tune a segmentation model that finds and outlines the structures the 16 challenges ask about
(for example comb fingers, bond pads and pillars). It says *where* a feature is. The submitted number still
comes from precise edge fitting on the raw pixels, because the tolerance is only 1-4 %.

**Terms**

| Term | Meaning |
|---|---|
| SAM | Segment Anything Model: outlines an object given a point or box |
| micro_sam (μSAM) | Microscopy version of SAM, with fine-tuning code |
| ViT-B | The SAM size we use, about 94 million parameters |
| Mask | An image marking which pixels belong to which object |
| Specimen | The virtual sample: `soimems`, `photonic`, `asic` or `metalens` |
| Seed | A number selecting one version of a specimen |
| L0 / L1 | Stitched recordings: L0 = whole-stage map (300x), L1 = close-up of the stage centre (2000x) |

## Log

### 1. Read the paper (2026-12-15)

Archit et al., "Segment Anything for Microscopy", *Nature Methods* 22, 579-591 (2025),
https://doi.org/10.1038/s41592-024-02580-4. Read: main text, methods, captions and the main results figures.
Not read: the separate supplementary file.

Findings that matter here:
- Fine-tuning clearly improves SAM, and most of the gain came from 2-5 % of the training data (LIVECell dataset).
- Training the whole model worked best; the image encoder mattered most.
- The electron microscopy model is reliable only for mitochondria, nuclei and other roundish organelles.
  The paper tests nothing like our chips, MEMS, photonics or metalenses.
- ViT-B or ViT-L are the recommended sizes.

### 2. Checked the computer (2026-12-15)

Apple M5, 10 cores, 16 GB memory, 227 GB free disk. PyTorch can use the Mac's GPU ("MPS").

### 3. Installed the model software (2026-12-15)

Installed in its own conda environment, `microsam`, so the team's `pyproject.toml` and `uv.lock` are unchanged:

```bash
conda create -y -n microsam -c conda-forge --override-channels python=3.11 micro_sam=1.9.1
```

| Item | Version |
|---|---|
| Python | 3.11.18 |
| micro_sam | 1.9.1 |
| PyTorch | 2.10.0 |
| torch_em | 0.10.11 |
| Default SAM ViT-B weights | `sam_vit_b_01ec64.pth`, SHA-256 `ec2df627...eb8c912` |

micro_sam 2.0.2 was available. 1.9.1 was chosen to stay closer to the paper's version (1.1.1).

### 4. Looked at the existing recordings (2026-12-15)

The only real recordings available were the four small ones in `fixtures/mini/` (seed 1, shrunk 4x).
The GitHub release `fixtures`, which should hold the full recordings, did not exist.

| Specimen | Clearly visible | Not clearly visible |
|---|---|---|
| soimems | Comb fingers, pads, etch holes | - |
| photonic | Pads, ring, heater lines | Grating teeth, buried spiral |
| asic | Bond pads, metal track area | Individual M1-M4 tracks |
| metalens | Whole lens, square test field | Individual pillars |

The asic L1 close-up shows no structures, because it covers only the stage centre.
**Conclusion:** the standard recordings are not enough; each target needs its own close-up.

### 5. First run of untrained SAM: stopped early, no results (2026-12-15)

`runs/sam/baseline.py` (local only, not in git) was written to test untrained models on the four recordings.
Default SAM ViT-B loaded and ran on the Mac's GPU, but the script then crashed because it passed an option
this micro_sam version does not accept (`amg`). It was not rerun, so there are **no accuracy numbers**.

### 6. Set up the branch (2026-12-15)

- Created branch `segment/sam-finetune` in the team repo, up to date with `main` at `d9282f4`.
- `No module named 'microscopy'` on this Mac: macOS keeps marking the package's `.pth` link file as hidden, and
  Python ignores hidden `.pth` files. Clearing the flag (`chflags nohidden`) worked only briefly, so scripts are
  run with `PYTHONPATH=src` instead.

### 7. Scouting in the sandbox, seed 1 (2026-12-15, in progress)

`scripts/scout.py` visits a list of places, runs the sandbox's automatic focus, stigmator and contrast at each one,
and saves the image with all its settings. It resumes where it left off.

| Specimen | Images | Result |
|---|---|---|
| soimems | 6 of 6 | All clear, 89 s, 47 requests |
| photonic | 2 of 9 | Grating teeth clear at 60 um wide; then the server became busy |
| asic, metalens | none yet | Waiting for the server |

The server answered `503 busy` to new sandboxes. `/v1/info` still worked and no old session was open, so the
cause was not on our side.

Findings (soimems):
- Moving fingers attach to the block with holes; fixed fingers attach to the anchor.
- At 120 um wide the attachment is visible. At 30 um wide the two types look almost the same.
- At 0.5 rad tilt the finger side walls are visible.

### 8. Masks for soimems seed 1 (2026-12-15, finger types and outlines approved by Varrun)

Each structure is described once in real-world micrometres (`segmentation/geometry/soimems-1.json`), then
`scripts/make_masks.py` projects it onto every flat image. One correction therefore fixes all images.

```bash
PYTHONPATH=src uv run python scripts/make_masks.py segmentation/geometry/soimems-1.json runs/sam/scout
```

- Classes: 0 background, 1 moving finger, 2 fixed finger, 3 anchor, 4 moving body (the block with holes).
  "Moving body" was added to the team's list because it tells the two finger types apart.
- Springs, leads, pads and the outer frame are background.
- 5 images masked. The tilted image was skipped, because flat shapes do not describe side walls.
- Check against the bright edge lines in the images: 95 % of finger edges within 0.18-0.32 um on the four
  close-ups (a finger is about 3.3 um wide). On the overview the automatic check was unreliable, because fingers are
  only about 8 pixels thick; it was checked by eye.
- The left anchor's outer edge lies outside every image and is assumed to mirror the right one.

### 9. Training-frame generator (2026-12-15)

`src/microscopy/segment/crops.py` turns one clean image plus its geometry into many challenge-like frames:
random zoom (60-220 um wide), any rotation, tilt, blur, noise, contrast and half-resolution scans, in three levels
(mild, medium, severe). The mask is painted from the geometry at the same positions, so it stays exact and sharp.

```bash
PYTHONPATH=src uv run python -m microscopy.segment.crops segmentation/geometry/soimems-1.json runs/sam/scout runs/sam/crops --n 30
```

- 30 sample soimems frames were made; the first 9 were checked by eye and line up with their masks.
- Frames with fingers must also show part of the anchor or moving body, otherwise the finger type can't be told.
- Tests: `tests/test_segment.py` (3 pass). The approved soimems masks are unchanged by the code move.
- Not modelled: side walls seen when tilted, and how contrast changes with beam voltage or detector.

**Challenge start settings** (from `docs/challenges.json`): 2.5-8 kV, standard detector in 10 challenges and
backscatter in 6, 88-170 um wide, tilt 0.39-0.59 rad, any rotation. The first scouting images used 15 kV and mostly
the standard detector, so images at challenge-like voltages are needed too.

### 10. Scouting rounds 1 and 2 (2026-12-15)

Round 1: all 28 seed-1 images taken. Every target is visible, including the buried spiral, M1-M4 and single pillars.
M1 and M3 tracks run sideways, M2 and M4 up and down, and their thickness differs.

**Problem found:** images were taken while the first scan with new settings was still running, so the top rows could
be stale (blurred or differently lit). `scripts/scout.py` now waits for a fresh full scan. The round 1 images are
fine for finding targets but should not be used for training. The sample frames from step 9 used them too, so they
must be regenerated. The masks are not affected.

Round 2 (`runs/sam/scout/shots2.json`, 20 images, finished) and a voltage test (`shots3.json`, 11 images, finished)
brought the total to 59 images.

**Seeds differ in layout.** Seeds 2 and 3 of soimems have the same kinds of parts as seed 1, but different positions,
sizes, spacings and numbers of fingers and holes. The seed 1 mask, placed on seeds 2 and 3, clearly did not fit.
Each seed therefore needs its own geometry file. It also means that testing on an unseen seed is a fair test.

**Voltage and detector change the look, not the positions** (soimems at 2.5, 4 and 8 kV, standard and backscatter):
thin edges at low voltage, bright anchor metal with backscatter. One geometry file covers all settings of a seed.

**Surface charging** (the `charging` readout) affects photonic and metalens, which have insulating surfaces. Images
wash out, go black or shift slightly. It never appeared on soimems or asic.

| Specimen | What worked |
|---|---|
| photonic (grating, 20 um wide) | 2.5 kV standard detector: sharp, no charging. 5 kV backscatter: no charging, fainter |
| metalens (pillars, 8 um wide) | 5 kV: pillars clear with either detector, but still charging. 2.5 kV standard: no charging, but pillars hard to see |
| asic | 15 kV standard and 5 kV backscatter both clear, no charging |

**Bond pad:** at 15 kV (standard detector) a fainter border is visible around the bright pad. At 5 kV backscatter only
the bright square is visible. The border is probably the metal under the passivation, which the pad challenge counts.

## Where things are

| What | Where | In git? |
|---|---|---|
| This log | `docs/SAM_LOG.md` | yes |
| Recordings | `fixtures/<specimen>/<seed>/` | no (too big) |
| Mask geometry | `segmentation/geometry/` | yes |
| Scouting shot lists (rounds 1-3) | `segmentation/shots/` | yes |
| Scouting images, masks, overlays | `runs/sam/scout/<specimen>/<seed>/` | no |
| Experiments and outputs | `runs/sam/` | no |
| Model software | conda environment `microsam` | no |
| Downloaded model weights | `~/Library/Caches/micro_sam/models/` | no |

## Recreating the images (they are not in git)

The 59 scouting images and the sample training frames are too big for git and exist only on Varrun's laptop.
To make them again you need your own API key in `.env`. The scouting script closes any sandbox you have open.

```bash
# 1. Scouting images (sandbox only, nothing is submitted). Safe to rerun: finished images are skipped.
for n in 1 2 3; do
  PYTHONPATH=src uv run python scripts/scout.py segmentation/shots/shots$n.json runs/sam/scout
done
# 2. Masks and overlays for soimems seed 1
PYTHONPATH=src uv run python scripts/make_masks.py segmentation/geometry/soimems-1.json runs/sam/scout
# 3. Sample training frames
PYTHONPATH=src uv run python -m microscopy.segment.crops segmentation/geometry/soimems-1.json runs/sam/scout runs/sam/crops --n 30
```

The same structures appear in the same places, but the images will not be pixel-for-pixel identical. In particular,
the original round 1 images (`shots1.json`) were taken before the stale-scan fix, so new ones may look different:
cleaner on soimems and asic, but possibly more washed out on photonic and metalens because of charging.

## Rules followed

- Sandbox only: never start, submit or give up a scored challenge.
- Seeds divisible by 5 are never used for training or tuning.
- `/samples/*` and `/designer/*` are off limits.
- API keys are never printed or committed.
