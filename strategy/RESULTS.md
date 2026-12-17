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

## Packages 4-5: ASIC pad and M1-M4 tracks

| challenge | main, on target | this branch, on target | main, full pipeline | this branch, full pipeline |
|---|---|---|---|---|
| um-asic-pad | 891 | **970** | 740 | **763** |
| um-asic-m1-width | 0 | **845** | 0 | **661** |
| um-asic-m2-width | 0 | **803** | 0 | **658** |
| um-asic-m3-width | 0 | **620** | 0 | **515** |
| um-asic-m4-width | 0 | **813** | 0 | **678** |
| **total / 5000** | **891** | **4051** | **740** | **3275** |

- Pad: strip edge fits (erf step + rim) on all four sides, a line per side, opposite-line distance. Error <= 0.03 %.
- Tracks: find every bright band at a 60 um view, group equal widths into steps, take the N-th from the left,
  centre it, zoom to ~40 px across, fit a blurred box whose rims end at the edges (edges.fit_box). If the fitted
  blur exceeds 2 x tolerance x width, tune focus (+-40 um) then stigY (+-0.2) on a sigma^2 parabola. Main's
  align left stigY up to 0.34 off, ~10 px of blur at the M1 view that focus cannot remove.
- Known gap: M3 seeds 2 and 3 read -3.5 % (tolerance 2.5 %) even with no blur. The fake draws them exactly
  (mask area = truth); the fit's error there is about one fake layer pixel and its cause is not found.
- The fake is not the live layout: live tracks form a 5-step staircase with many tracks per step, M1/M3
  horizontal, and the pad has a faint buried metal ring. The solvers handle both orientations and measure the
  outermost edge, but the strategies' live identity checks (rim survey, T0/T3) still need sandbox time.

## Package 6: MEMS finger width and narrow gap

| challenge | main, on target | this branch, on target | main, full pipeline | this branch, full pipeline |
|---|---|---|---|---|
| um-mems-width | 603 | **875** | 188 | **695** |
| um-mems-gap | 843 | **880** | 333 | **703** |
| **total / 2000** | **1446** | **1755** | **520** | **1399** |

- Same comb find + centre + period as um-mems-pitch, zoom to ~4 periods, rim-box fit (edges.fit_box) on every
  interior finger. width = median finger width; gap = min of the even/odd gap medians (min(g_a, g_b)).
- Pass rate 100 % end to end (main: 50 %). Worst seeds: gap s8 +2.4 % (tolerance 3 %), width s2 -1.2 % (2 %).
- Fake artifact, not tuned to: the comb layer pixel is ~3.5 output pixels, so bilinear upsampling makes each
  edge a 3-7 px linear ramp depending on its grid phase; fitted widths alternate by ~3 % between finger types.
  The width-spread gate (G7) flags it on 3 seeds and lowers confidence; the answer is still the median.

## Package 7: PIC grating duty cycle

| challenge | main, on target | this branch, on target | main, full pipeline | this branch, full pipeline |
|---|---|---|---|---|
| um-pic-grating-duty | 607 | **953** | 497 | **729** |

- Focus and period P0 at 15 um as for grating-pitch; then focus + stigY tuned at 15 um on -ln |fundamental|
  (affine in sigma^2: strategy component B); zoom to 11 P0; rim-box fit per tooth (comb.comb_frame);
  duty = median width / median centre spacing of the same teeth. Worst seed 0.35 %, all 8 pass end to end.
- Why the harmonic metric: end to end, align leaves stigY up to 0.32 off. The box fit's sigma saturates once blur
  reaches ~1/4 of a tooth and read flat across the probes (6.04 / 6.13 / 6.18 px), so the parabola went nowhere
  and 3 of 8 seeds failed (+5 to +9 %). With the harmonic metric stigY lands within 0.001 of truth.
- Polarity is assumed (bright = raised). A swap reports 1 - d; the strategy's taper-side polarity frame is not
  built, so the gate "polarity assumed" always fails and confidence stays below proven.

## All 12 built challenges

| | main | this branch |
|---|---|---|
| on target / 12000 | 6413 | **10634** |
| full pipeline / 12000 | 4197 | **8475** |

Not built yet: the other 4 challenges (strategies in `strategy/challenges/`). `measure.solve` returns no answer for
them and the orchestrator submits its placeholder.
