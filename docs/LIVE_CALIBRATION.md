# Live calibration log (branch `live-calibration/2026-12-17`, from `main` @ 774aeac)

Goal: make measure / locate / align work on **real live frames**, starting with M1-M4 (`um-asic-mN-width`), and
log every change here with what it does, why, and how it was checked.

## Data

- Source: `~/Documents/live-2026-12-17-frames.zip` (1.9 GB, the 16 scored runs + sandbox runs of 2026-12-17, with
  16-bit `frames_raw/`, `trace.jsonl`, `dataset/manifest.csv`, `FINDINGS.md`). Read in place; only the ASIC runs
  were unpacked, to a scratch folder. Not committed (size; it holds images of the scored specimen).
- Three small crops are committed as test fixtures: `tests/data/live/` (`frames.json` names run, frame and crop).
- All 16 scored attempts are used (total 2205.6). Nothing here starts or submits a scored challenge.

## Labels: what the scored runs tell us

The server never gives truth. Scored results are labels anyway:

| challenge | submitted | result | constraint on truth T |
|---|---|---|---|
| um-lens-diameter | 4.269e-4 m | solved | within 1-4 % of 4.269e-4 (positive) |
| um-mems-pitch | 1.4447e-5 m | solved | positive |
| um-mems-gap | 1.5416e-6 m | solved | positive |
| um-asic-m1-width | 4.979e-7 m | wrong, 4 % | T outside 478.8-518.6 nm |
| um-asic-m2-width | 1.2686e-7 m | wrong, 4 % | T outside 122.0-132.1 nm |
| um-asic-m3-width | 3.85e-7 m | wrong, 2.5 % | T outside 375.6-394.9 nm |
| um-asic-m4-width | 8.05e-7 m | wrong, 2 % | T outside 789.2-821.4 nm |

(The other failed values are in the archive's `FINDINGS.md`; they become constraints the same way.)

## What the live ASIC frames show (M1-M4)

Analysed: every frame at mag >= 4000 of the four scored M runs (~300 frames), with the control state replayed
from `trace.jsonl` (stage, mag, srot, focus per frame). Window seen whole at mag 400-600 (M2 run frame 86, M3 run
frame 96): **four ~50 um bands H, V, H, V (M1-M4) then an empty step**, as the strategy prior says.

1. **Wrong feature (M1).** M1 submitted 498 nm, about one period (450-460 nm): the old box fit spanned a track and
   a space.
2. **Specimen drift ~0.1-0.2 um/s.** At a fixed stage the view slides (the M1/M2 boundary moved 14 um over 35
   frames in the M2 run; the window's left edge moved from x = -300 um to -331 um between runs). Consequences:
   - stage x does not identify a band: count bands from the window's left edge at measurement time;
   - rows of one frame are sheared (block shifts up to 80 px): whole-frame profiles smear; a fitted line angle is
     mostly shear, so `cos(angle)` corrections are wrong;
   - lengths along the **slow** scan axis are scaled by y-drift: M1 pitch reads 450 nm along y (srot 0) but
     459-468 nm along x (srot ~ pi/2). Widths must be measured along the **fast** axis.
3. **Dose shrinkage (largest effect).** The apparent track width shrinks frame after frame at one site; per frame
   it is faster at higher mag (dose per area):
   - M4 at 7938x: 965, 908, 879, 842 nm (frames 15-18) ... 800 nm by frame 61. **805 nm was submitted and was
     wrong**: it was measured on a heavily dosed site.
   - M3 at 12776x: 245, 203, 180, 167, 160, 154 nm (frames 15-20).
   - M2 at 21167x: 197 -> 129 nm over 10 frames.
   Only the first frame on a fresh site is close to the truth.
4. **Clipping.** 50-65 % of pixels sit at 65535 in the M2/M3 frames. A clipped ramp fakes a step: M3 at 4233x
   reads 438 nm against ~245 nm unclipped.
5. **Edge shape.** Track = flat-topped bright plateau with sharp steps (2-3 px); the space shows a V-shaped shadow
   ramp (so the bright stripe is raised: metal); fresh frames show a thin rim just inside each step. The steepest
   point of each step is stable against ramp, rim and blur. On clean frames it agrees with the rim-box fit to <1 %.
6. **First frame after arriving can be bad** (M4 frame 14: contrast not settled, 86 nm with 16 % spread): gate on
   track-width spread and on pitch vs the coarse pitch.

### Best live estimates (fast axis, least-dosed frames)

| level | pitch | width | evidence | confidence |
|---|---|---|---|---|
| M1 | ~455 nm | **~300 +/- 15 nm** | 4233x frames (fresh tracks, low dose/area) 300-320; 21167x srot 1.5 first frames 287, 270 | medium |
| M2 | ~355-365 nm | **~205 +/- 15 nm** | 21167x first frame on a fresh site 197; 4233x 210-218 (clipped) | medium |
| M3 | ~907 nm | **~260 +/- 40 nm** | 12776x srot -1.48 first frame 245 (one frame of prior dose), then shrinking | low |
| M4 | ~2045 nm | **~990 +/- 30 nm** | 7938x frame 15: 965 (one prior frame), shrink ~40 nm/frame; 4233x first frame 985 | medium-high |

All four agree with the "wrong" labels above. They are calibration targets for the sandbox checks, not truth.

## Change log

### 1. `measure/tracks.py` (new): drift- and halo-robust track width from one frame
- **What.** Cut the frame into 48-row blocks, align each block's profile to a reference by cross-correlation,
  average; then edges = sharp steps (sub-pixel derivative extrema); width = median over tracks, plus pitch, space
  width, spread, clipped share. Horizontal tracks are transposed (fallback). `zero_dose()` returns the first
  frame's width and the shrink slope over the next frames.
- **Why.** Each step answers one finding above: block alignment for drift shear (2), steps for the halo ramp and
  rims (5), clipped share for the clipping gate (4), `zero_dose` for (3).
- **Helps what exists.** Replaces `asic.track_frame` (single box around the image centre, `cos(phi)` correction)
  in the M solver; `edges.fit_box` stays for MEMS / duty, where it was validated.
- **Checked.** `tests/test_measure_tracks.py` (9 tests): synthetic tracks with shear and halo recover width and
  pitch within 1 %; live M4 fresh crop 974 nm (full frame 965); live dosed crop is >12 % narrower at the same
  pitch; live M1 horizontal crop 228 nm (dosed frame).

### 2. `asic.solve_track` rewritten (M1-M4), `asic.window_bands` (new), `feature.py` M branch
- **What.** (1) 300 um window view at srot/rot/tilt/beam-shift 0, centred so the M1/M2 boundary is in view;
  `window_bands` labels 24-px strips H/V from stripe contrast (row-block column means for V, 3-row-median row
  means for H), takes runs, band width = median interior run, anchor = leftmost H->V boundary with both runs
  >= 0.6 band. (2) Centre band N; srot pi/2 for M1/M3 (falls back to -pi/2), 0 for M2/M4. (3) Probe site
  (+60 um in y): 30 um frame for coarse pitch/width, zoom to 24 px per track, focus ladder on the track
  spectrum, `exposure.unclipped_frame`. (4) Fresh site A: frame 1 (+ frame 2 for the shrink slope), fresh
  site B: frame 1, at dwell 5e-7. Value = mean of the two first frames. Gates: band identity H,V,H,V; >= 4
  tracks; A/B within tol/2; unclipped; spread; pitch vs probe; shrink per frame < tol; duty 0.15-0.85.
  `measure_feature` (agent tool) uses `tracks.track_frame` for M challenges instead of the bright-component box.
- **Why.** Band counting answers the drift finding (window moved ~30 um between runs); srot answers the slow-axis
  scale error; probe-site tuning + first-frame-at-fresh-site answers the dose shrinkage; the exposure step
  answers clipping. The old path picked bright components at 60 um, which on live frames is a period-wide box.
- **Helps what exists.** Keeps the orchestrator contract (`solve(inst, briefing) -> Result`), reuses
  `focus_ladder`, `exposure.unclipped_frame`, `Gates`, trace events. The old `find_tracks/group_steps/
  track_frame` are removed (only used by this solver and `feature.py`).
- **Checked.** `tests/test_asic_window.py` on two live window views (both H,V,H,V; the view with the window's
  border in it is not fooled by the border); full suite 312 passed, ruff clean. The fake M4 case is removed from
  `test_solve_on_fake_target_within_tolerance` because the fake draws one wide track per level, not periodic
  H/V bands (comment in the test says so). Sandbox runs: next entry.

### 3. Sandbox iteration 1 (M1, asic seed 3) and estimator fixes
- **Run.** `orchestrator --challenge um-asic-m1-width --seed 3` (sandbox dry run). Window bands found
  (H,V,H,V, band 49 um), scan turned to pi/2, tracks upright and clear at probe and sites (trace frames 13-24).
  **Result wrong: 20 nm** (gates correctly failed: spread, sampling, pitch vs probe).
- **Cause.** `tracks.orientation` used gradient energy; at dwell 5e-7 pixel noise and row streaks outweighed the
  stripes, so upright tracks were called H and the frame was transposed.
- **Fixes.**
  - The solver passes `orient="V"` (it turned the scan, so it knows); `orientation()` now uses stripe contrast of
    row-block column means vs 3-row-median row means, minus the noise floor (same idea as `window_bands`).
  - Pitch from the FFT of the aligned profile, with a sub-harmonic check (the fresh M4 live frame's strongest line
    is the 5th harmonic: rims). Steps of one sign closer than 0.2 P: keep the stronger (noise doublets).
  - Smoothing chosen per frame among 0.8 / 1.5 / 3 px by **period tiling** (median W + median G closest to the FFT
    pitch, then lowest spread): sharp rimmed live frames pick 0.8 (3 px would read the rim as the track: 8 px),
    noisy sandbox site frames pick 3.
- **Checked offline** on the run's saved frames (8-bit, 512 px): probe 208 nm / P 459 nm (64 tracks), site frames
  189, 195, 204 nm, all W+G = P. Live tests unchanged (M4 fresh 974 nm, P 2061 nm).
