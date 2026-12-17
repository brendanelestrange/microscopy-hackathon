# Results: first 4 strategies built (`src/microscopy/measure/`)

Fake microscope, dev seeds 1 2 3 4 6 7 8 9 (no holdout), same command on `main` and on this branch:

```bash
uv run python -m microscopy.harness --module measure --source fake --challenges um-mems-pitch um-pic-grating-pitch um-lens-period um-lens-diameter
uv run python -m microscopy.harness --module all     --source fake --challenges um-mems-pitch um-pic-grating-pitch um-lens-period um-lens-diameter
```

Baselines are `main` at 96322c8 (after PR 12 moved the fake edge rim inside features and PR 13 fixed locate's
fallback). This branch carries the same fake scene and locate code.

## Measure only (oracle focus + oracle position): the measurement itself

| challenge | main | this branch | what changed |
|---|---|---|---|
| um-mems-pitch | 953 | **984** | 4-edge comb fit over the whole comb |
| um-pic-grating-pitch | 737 | **965** | anti-harmonic period test (main returned 2P on 2 seeds); 6 requests instead of 29 |
| um-lens-period | 842 | **974** | 2-D lattice basis + ML frequency; main's threshold baseline fails 4 seeds |
| um-lens-diameter | 937 | **952** | erf rim fit with a separately fitted edge rim (free offset) |
| **total / 4000** | **3469** | **3876** | pass rate 97 % -> 100 % |

## Full pipeline (main's align + locate, then this measure)

| challenge | main | this branch |
|---|---|---|
| um-mems-pitch | 775 | **783** |
| um-pic-grating-pitch | 670 | **770** |
| um-lens-period | 345 | **761** |
| um-lens-diameter | 651 | **757** |
| **total / 4000** | **2440** | **3071** |

Pass rate 84 % -> 100 %. Locate (main PR 13) now lands within 2 um on every seed. What still cost lens-period was
focus: after align + locate it was 18-538 um off, which blurs a 0.5 um lattice away at 15 um. Lens-period now
checks the lattice peak first and, if weak, focuses on edge strength at a 60 um view (150 um steps) before the
15 um ladder. The SNR bar (1e5) is calibrated on the fake only.

Not built yet: the other 12 challenges (strategies in `strategy/challenges/`). `measure.solve` returns no answer for
them and the orchestrator submits its placeholder.
