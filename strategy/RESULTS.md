# Results: first 4 strategies built (`src/microscopy/measure/`)

Fake microscope, dev seeds 1 2 3 4 6 7 8 9 (no holdout), same command on `main` and on this branch:

```bash
uv run python -m microscopy.harness --module measure --source fake --challenges um-mems-pitch um-pic-grating-pitch um-lens-period um-lens-diameter
uv run python -m microscopy.harness --module all     --source fake --challenges um-mems-pitch um-pic-grating-pitch um-lens-period um-lens-diameter
```

## Measure only (oracle focus + oracle position): the measurement itself

| challenge | main | this branch | what changed |
|---|---|---|---|
| um-mems-pitch | 967 | **984** | 4-edge comb fit over the whole comb, 3 requests instead of 4+ |
| um-pic-grating-pitch | 631 | **963** | anti-harmonic period test: main returned 2P on seeds 4 and 9; 6 requests instead of 29 |
| um-lens-period | 841 | **974** | 2-D lattice basis + ML frequency; focus ladder skips the bracket when the peak is strong (6 requests, was 29) |
| um-lens-diameter | 814 | **935** | erf rim fit with an edge-rim term: error +0.15..0.42 % -> 0.07..0.11 % |
| **total / 4000** | **3253** | **3856** | pass rate 94 % -> 100 % |

## Full pipeline (main's align + locate, then this measure)

| challenge | main | this branch |
|---|---|---|
| um-mems-pitch | 766 | **776** (comb found off-centre in the 200 um view and centred) |
| um-pic-grating-pitch | 0 | 0 |
| um-lens-period | 0 | 0 |
| um-lens-diameter | 596 | **695** |
| **total / 4000** | **1361** | **1471** |

Grating and lens-period still score 0 end to end: main's locate lands 160-970 um from the tiny fake targets, so they
are never in the 15 um view. That is a locate problem (same on `main`). Fake scenes are not a faithful locate
benchmark (PLAYBOOK), so it needs checking on sandbox frames before changing locate.

Not built yet: the other 12 challenges (strategies in `strategy/challenges/`). `measure.solve` returns no answer for
them and the orchestrator submits its placeholder.
