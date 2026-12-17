# um-lens-diameter: outside diameter of the circular pillar metalens (metres, ±1 %)

Evidence tags as in the playbook: **[P]** measured live in the previous sandbox logs, **[F]** fake instrument only, **[G]** guess to be checked offline.

## 1. What is measured

**Feature.** The circular metalens, meaning the disc-shaped pillar field. The square test lattice beside it (about 59.8 µm [P]) and the alignment cross are not part of it.

**Quantity.** D = 2R, where R is the radius of the best-fit circle to the outer boundary of the pillar field, seen top-down at tilt 0.

**Edge definition.**
- At the planned pixel size (0.50–0.70 µm), single pillars are not resolved; they were already invisible at 100–130 µm views [P]. The lens therefore appears as a region whose mean signal differs from the substrate.
- The boundary is the **50 % point of the step** from the substrate level B to the plateau L of the outermost pillar zone. It is measured on a profile normal to the rim.
- Why 50 %:
  - Assume the signal is proportional to the local pillar area fraction (BSE) and the beam profile is centrosymmetric. Then the 50 % contour of the blurred step lies on the geometric boundary.
  - Curvature bias is σ²/2R < 0.01 µm.
  - Astigmatism gives an elliptical but still centrosymmetric profile, so it does not move the 50 % point either.
- For a discrete pillar field, the geometric envelope lies somewhere between the outer edge of the outermost pillars and half a lattice period beyond their centres. That ambiguity is at most (p − d)/2 ≈ 0.1 µm, using the test-lattice period of 0.45–0.47 µm as a proxy [G]. This is about 0.05 % of D.
- Unlike MEMS width, the edge convention here is **not** a significant risk.
- The 25 % and 75 % points are logged per ray for audit only.

**Top or bottom.** At tilt 0 the top view is measured. Sidewall taper times pillar height should be ≤ 0.1 µm [G].

**Expected range.** Varrun's circle fits on sandbox seeds 1, 2, 3, 4, 6, 7 used 630–800 rim points each, with about 0.25 µm residual [P]. The radii give:

| Seed | 1 | 2 | 3 | 4 | 6 | 7 |
|---|---|---|---|---|---|---|
| D (µm) | 437.0 | 401.0 | 311.2 | 377.0 | 411.2 | 309.4 |

- The scored seed is unknown, and layouts change with seed [P].
- Soft plausibility band: 280–480 µm.
- Hard band (G9, 0.3–3× the sandbox range): 93–1311 µm.

**Tolerance.**
- ±1 % is ±3.1 µm at D = 309 µm and ±4.4 µm at D = 437 µm.
- Design target is total error ≤ 0.25 %, i.e. ≤ 1.1 µm or ≤ 1.6 px at the planned pixel.
- Submit in metres, e.g. `3.890e-4`.

## 2. Instrument plan

Tier A: target submit ≤ 90 s, soft deadline 150 s, hard 420 s, absolute 540 s.
Writes: plan ≤ 50, stop optional work at 130, never exceed 175 before submit.
Deviations from the playbook (start-state hv and detector kept, no 120 µm approach view, no mandatory L2 focus or stigmation, no sacrificial site) are justified in §3.0.

| # | Step | Settings | Writes | s |
|---|---|---|---|---|
| 0 | **Normalise.** GET the schema. Read `vacuum`, `beam`, `stage.wd`, `wdMin`, `frameTime`, `touchAlarm`. One set: `tilt=0, rot=0, srot=0, bsX=0, bsY=0, mag=100, res=512x384, dwell=6e-7`. **Keep `hv=6000`, `detector=bse`, `spot=5`.** Never touch `wd`. Read `touchAlarm` after the tilt change. | as listed | 1–3 (≤ 10 if each control counts [G]) | 5 |
| 1 | **Column align** as in playbook §4: gun parabola on log transmission (second round allowed, start is 4 %), then aperture and stig-centre trilateration with a one-frame wait before every panel read [P]. Gate G1. | 512x384 | ≤ 25 | 20 |
| 2 | **Levels.** On the first map frame: background median 25–45 % of full scale, 99.9th percentile < 95 %, saturation < 0.5 %. Otherwise step `contrast` or `brightness` by ±5 and retake once. | – | 0–2 | 2 |
| 3 | **Map.** Two frames at mag 100 (hfw 1.27 mm, 1.24 µm/px, 2.48 µm native) at stage (0, +0.3 mm) and (0, −0.3 mm) [G], joined in stage metres. Lens recogniser (§3.2). Outputs: lens centre in stage coordinates and D_map (§3.6). | mag 100, 512x384, 6e-7 | 2 | 6 |
| 4 | **Approach.** Check that the lens centre is inside ±580 µm of travel. Move there. Set hfw_A = clamp(1.65·D_map, 450 µm, 1000 µm), so mag = 0.127/hfw_A, typically 176–249 with pixel 0.70–0.50 µm. Disc ≈ 620 px across, 1 % ≈ 6 px. Vertical field = 1.24·D, about 74 px margin top and bottom. | 512x384 | 1–2 | 3 |
| 5 | **Centre and fit check.** One frame, coarse disc. If the centre is > 15 px off or any bbox margin is < 5 % of frame height (38 px), move by ΔstageX = −(u−512)·pixel, ΔstageY = −(v−384)·pixel (valid at srot = rot = tilt = 0) and retake. If the disc touches an edge, hfw × 1.33 once. | 512x384 | 0–3 | 3 |
| 6 | **Focus on the rim at the measurement view.** Five frames at wd + {−400, −200, 0, +200, +400} µm, centred on `stage.wd` [G]; extend by 2 frames if the peak is at an end. Then 3 frames at vertex ± 60 µm. Final vertex from all readings by parabola fit (§3.7). | 512x384, 6e-7 | 8 (+2) | 10 |
| 7 | **Frame A.** One set: `res=1024x768, dwell=1.5e-6` (frame ≈ 1.2 s [G], read `frameTime`). Wait `frameTime + 0.05`, take one full fresh frame, then read `pixel` (one frame after the mag change). | hfw_A | 1 | 4 |
| 8 | **Frame B.** mag × 0.833, so hfw_B = 1.2·hfw_A and the disc is ≈ 517 px. Wait, take a fresh frame, read `pixel`. Serves as confirmation and as a second-magnification scale check. | hfw_B, 1024x768, 1.5e-6 | 1 | 4 |
| 9 | **Compute, gate, submit.** No LLM on this path. | – | 1 | 3 |
| | **Total** | | **≈ 40–50** | **≈ 60 nominal, ≤ 90 target** |

Expected score if on time: 1000 · 0.87 · e^(−90/500) ≈ 730.

Reserve for repairs (§5): about 60 s and 20 writes before the soft deadline.

## 3. Measurement algorithm

### 3.0 Deviations from the playbook, and why

1. **hv and detector stay at the start state (6 kV BSE) instead of 1.5 kV ETD.**
   - The 1.5 kV rule came from runaway charging in tight views (≤ 20 µm) [P]. At lens-scale views of 100–240 µm, no charging appeared at 2.5–15 kV [P]. Our views are 450–1000 µm wide.
   - BSE gives an area-fraction step with no edge bloom, so the 50 % point is geometric. ETD bloom on the outward-facing sidewalls of the outermost pillars would bias the edge [G].
   - Not changing hv avoids the unknown of whether gun alignment survives an hv change, and the hv-induced image shift of up to 3 µm [P].
   - Risk: the lens recogniser was only proven at 1.5 kV ETD [P]. The offline A/B in §6 decides. If it fails at 6 kV BSE, the default becomes 1.5 kV ETD, or 15 kV ETD (probably the setting of Varrun's reference recordings [G]), set in Stage 0 before the gun.
2. **No 120 µm approach view and no mandatory L2 fine focus or stigmation.**
   - The measurement field is 4–8× wider than the approach view.
   - With blur ≈ 0.01 × defocus [G], the L1-class residual of 17–77 µm [P] gives 0.2–0.8 µm, i.e. ≤ 1.2 px.
   - A centrosymmetric beam profile does not move the 50 % point (§1).
   - Focus is still done, at the measurement view (step 6). Metalens outer zones may be narrow [G], and heavy blur would mix them into the step. G5 enforces σ ≤ 2 px.
3. **No sacrificial site.** There is no charging at these views [P]. Two frames at 0.5–0.7 µm pixels give far less dose per area than the 8–10 µm close-ups that burned marks [P]. G6 checks drift and brightness change.
4. **Whole lens in one frame; scale from the `pixel` readout.** Stage coordinates are used only offline, as an independent scale reference (§6).

### 3.1 Preprocess (each frame)

1. Convert to float64. Measurement frames are native 1024x768, so no decimation. Map, centring and focus frames at 512x384 are 2×2 block-averaged to native resolution first, because /image upsamples them.
2. Determine polarity (disc brighter or darker than background) from the coarse mask (§3.2).
3. Flatten the background: fit a 2nd-order surface to pixels with r > 1.12·R0 that are not in other components. Subtract it, then normalise by the robust contrast |median(disc) − median(background)|.
4. Apply an isotropic Gaussian smooth, σ_s = 1.5 px. This suppresses noise and pillar moiré: a 0.45 µm lattice [G] sampled at 0.68 µm aliases to periods of about 1.3 µm. A symmetric kernel does not move a 50 % edge.

### 3.2 Coarse disc (map, centring and measurement frames)

1. Smooth with σ = 6 px (3 native px on the map).
2. Threshold midway between the background mode and the interior median. Try 35/25/15 % of the background-to-brightest range on the map, because other objects may outshine the lens [P].
3. Morphological opening with radius 3 px to drop thin outlines [P]. Fill holes.
4. Keep the largest component with circularity 4πA/P² ≥ 0.80 and bbox aspect ≥ 0.90.
5. Output centre (x0, y0) = centroid and R0 = √(A/π).
6. Plausibility on the map: 50 µm ≤ R0 ≤ 400 µm. Otherwise take the next candidate.
7. An empty or noise-only map must return nothing. Heavy smoothing fixed the 35 µm centre error seen before [P].

### 3.3 Rim points

1. Cast 720 rays at 0.5° steps from (x0, y0). Sample the smoothed image along r ∈ [0.85·R0, 1.15·R0] at 0.25 px steps, bilinear.
2. Take the derivative of Gaussian along each ray (σ_d = 2 px). Candidates are extrema with the disc→background sign and |amplitude| ≥ 4× the noise. Noise = 1.4826·MAD of the derivative in the outer segment.
3. **Outermost-first:** take the outermost candidate whose amplitude is ≥ 0.35× the median amplitude of all rays' outermost candidates. This prevents locking onto inner zone rings or moiré, and ignores faint specks.
4. **Outside-window check:** pixels in [r_e + 4, r_e + 14] px must have mean within 3σ of the global background and std ≤ 1.5× the background std. If not, drop the ray. This removes rays that hit the test lattice, the alignment cross or dust.
5. **Sub-pixel fit:** I(r) = B + (L−B)·½·erfc((r − r_e)/(√2·σ)) on [r_e − 10, r_e + 10] px, free parameters (B, L, r_e, σ), Levenberg–Marquardt started at the DoG peak.
6. Accept a ray if:
   - the fit converged;
   - |r_e − peak| < 2 px;
   - 0.3 ≤ σ ≤ 5 px;
   - (L − B) has the right sign and is ≥ 5 noise σ.
7. Store r_e (50 %), r_25, r_75, σ, and the rim point (x, y). Expect ≥ 600 valid rays out of 720.

### 3.4 Fit

1. Pratt algebraic circle as the start, then geometric LM on (xc, yc, R).
2. Reject points with residual > max(3·1.4826·MAD, 1.5 px) and refit, at most 3 iterations. If more than 15 % would be rejected, run RANSAC first: 500 three-point circles, 1.5 px inlier band.
3. Fitzgibbon direct ellipse fit on the inliers gives a, b, θ and axis ratio k = a/b.
4. **Arc coverage:** the largest angular gap among inliers must be ≤ 30°.
5. **Second estimator:** azimuthal average about (xc, yc), 0.25 px bins over [R − 20, R + 20] px, erf fit, giving R_prof.
6. Per-frame diameter in px: D_px = 2·√(a·b). Equivalent to 2R to better than 0.01 % when k ≤ 1.006, and to first order it halves any x/y scale anisotropy. Also log 2R, 2a, 2b and θ.

### 3.5 Scale, geometry and the final number

1. **Pixel size.** p = `pixel` readout, read at least one frame after the mag change. Cross-check against hfw/1024 and 0.127/mag/1024. A mismatch above 0.1 % is logged and the readout is used.
2. **Tilt.** Readout must be ≤ 0.02 rad, so cos ≥ 0.9998 and no correction is applied. Stage rotation does not matter for a circle.
3. **Anisotropy.** If the offline calibration (§6) finds a y/x scale ratio s with |s − 1| > 0.05 % in this mag range, multiply rim-point y coordinates by 1/s before the fit. Store s in `config.py` per mag band.
4. **Combine frames.** D_A = D_px,A · p_A and D_B = D_px,B · p_B. If they agree within 0.25 %, D = mean(D_A, D_B). Otherwise take frame C at hfw_A and use the median of A, B and C.
5. **Assert** 9.3e-5 m < D < 1.31e-3 m, then submit D in metres.

### 3.6 Coarse estimate D_map (same code path)

- Run §3.3–3.4 on the map frame at native 512x384 (2.48 µm/px), with σ_d = 1.5 native px and 360 rays.
- Defocus blur is symmetric, so this should land within about 1 % [G].
- Uses: choosing hfw_A, G8 cross-check (agreement within 2 %), and fallback rung 3.

### 3.7 Focus metric (step 6)

1. Use the playbook row-split sharpness S on native-decimated frames: horizontal derivative, odd rows times even rows. The left and right rim arcs supply vertical edges [P method].
2. Also compute the median erf σ on 90 rays around 0° and 180°.
3. The vertex comes from a parabola fit of S against focus using all readings. Do not use the last round alone; that failed when charge drifted [P].
4. Check that σ at the vertex is no worse than its minimum over the sweep plus 0.3 px.
5. If S significance is < 4 everywhere, keep the starting focus and rely on G5.

## 4. Error budget

| Source | Size (µm on D ≈ 390) | % | Basis |
|---|---|---|---|
| `pixel` readout vs true scale | ≤ 0.4 before the offline check, ≤ 0.2 after | ≤ 0.10 (budget 0.20) | [G]; stage-coordinate reference in §6 |
| Scan anisotropy or distortion at mag 170–250 | ≤ 0.4 | ≤ 0.10 | [G]; √(ab) halves it; gate k ≤ 1.006 |
| Edge convention (pillar envelope) | ≤ 0.2 | ≤ 0.05 | (p − d)/2, lattice proxy [G] |
| Blur mixing narrow outer zones into the step | ≤ 0.4 | ≤ 0.10 | [G]; G5 σ ≤ 2 px |
| Curvature bias σ²/2R | < 0.01 | < 0.005 | geometry |
| Residual tilt ≤ 0.02 rad | ≤ 0.04 | ≤ 0.01 (with √ab) | geometry |
| Rim-point noise: about 0.5 px per point, about 500 independent points | 0.03 | 0.007 | Varrun residual 0.25 µm ≈ 0.4 px [P] |
| Detector clipping or nonlinearity | ≤ 0.2 | ≤ 0.05 | saturation gate |
| Drift or shift during the 1.2 s frame | ≤ 0.2 | ≤ 0.05 | [G]; no charging at these views [P]; A vs B check |
| Dust or outliers | ≤ 0.1 | ≤ 0.02 | MAD/RANSAC rejection; scored runs have no dust |
| **RSS** | **≈ 1.0** | **≈ 0.26 %** (≈ 0.17 % if offline scale ≤ 0.05 %) | vs tolerance 1 % (3.1–4.4 µm) |
| Gross: wrong object, inner-ring lock, cut disc, tilt not zeroed (−10 % on one axis) | 5–40 % | – | caught by G2, G3, G4 and G8; not in the RSS |

Expected q ≈ 0.87, if q is linear in error [G]. Scale dominates, so the stage-coordinate check is the most valuable offline work.

## 5. Submit gates and fallbacks

| Gate | Pass condition | On fail |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | second align round; if the gun is still < 50 %, continue with dwell × 4 |
| G2 geometry | `tilt`, `rot`, `srot` readouts (after one frame) within 0.02 rad of 0 | set again, wait one frame, re-read; never continue with tilt ≠ 0 (it costs 10 % on one axis) |
| G3 identity | circularity ≥ 0.80; largest disc on the map; D within the soft band 280–480 µm, or a test-lattice square found beside it | outside the soft band: re-check the map for a larger disc; if none, accept and flag |
| G4 sampling | D_px ≥ 500; bbox margin ≥ 38 px on every side; ≥ 85 % valid rays; arc gap ≤ 30° | cut disc: recentre (1 write), or hfw × 1.33 once. If the lens is near the stage limit and cannot be centred: circle fit on the visible arc if coverage ≥ 240°, flagged |
| G5 sharpness | median erf σ ≤ 2.5 px on the 1.5-px-smoothed profile (beam σ ≤ 2 px); S significance ≥ 10 | 3 more focus frames at vertex ± 40 µm. If σ_max/σ_min over angle is > 1.8 and still above the limit: probe `stigX`, `stigY` at 0, ±0.15 (4 frames), parabola on σ², then 2 focus frames |
| G6 stability | saturation < 1 %; `charging` off; mean brightness A→B changes < 5 %; D_A and D_B agree within 0.25 % | frame C at hfw_A, use the median of three. If charging is on: contrast −10 and retake; if still on, switch to 1.5 kV ETD, refocus and remeasure (≈ 25 s) |
| G7 precision | rim residual RMS ≤ 1.0 px; standard error of R ≤ 0.05 % | tighten outlier rejection (2.5 MAD); if still failing, retake frame A |
| G8 cross-check | \|R − R_prof\|/R ≤ 0.1 %; k ≤ 1.006; \|D − D_map\|/D ≤ 2 % | k > 1.006: re-read tilt and zero it if needed; if tilt is 0, take one frame at `srot = π/2` and average the √(ab) values. k > 1.02: treat as a fit failure (cut rim or inner-ring lock) and redo §3.3 with outermost-first only. A large disagreement with D_map: check identity first |
| G9 plausibility | 93 µm < D < 1311 µm | unit or harmonic slip; recompute; otherwise use the next fallback rung |

**Policy.**
- All gates pass: submit immediately.
- A gate fails, t < 150 s, fewer than 2 repairs done, and writes < 130: repair only that gate.
- Otherwise submit the best rung of this ladder:
  1. Gated D.
  2. Ungated D from frames A and B.
  3. D_map.
  4. Median of the sandbox range, 389 µm. Low chance of being right, but non-zero.
- **Locate failure:** one map retry with the other detector (ETD, 1 write). Then go to the largest roundish blob and mark low confidence.
- Never auto-retry `submit`. On a timeout, read the run status first.

**Team hedge.** A second operator may run only with a pre-registered alternative: 15 kV ETD, or the x-axis diameter in place of √(ab) if the anisotropy check is inconclusive. Never use values from a teammate's run.

## 6. Offline validation

1. **Synthetic unit tests**, independent of the fake scene, because the fake's +0.4 % with a threshold method [F] proves nothing here. Render a 620 px disc of sub-pixel pillars with radially varying fill fraction, a faint outermost zone (25–40 % of interior contrast), Gaussian blur of 0.5–3 px, Poisson noise, a plane gradient, dust blobs, a 60 µm lattice square 20 px outside the rim, one rim cut by the frame, and an ellipse with k = 1.01.
   - Pass: R within 0.05 %.
   - Outside-window rejection removes the lattice and dust rays.
   - Gates G4 and G8 trigger exactly on the cut and elliptical cases.
2. **Replay corpus.** In the sandbox, run `apply_challenge_start(inst, "um-lens-diameter")` on dev seeds 1, 2, 3, 4, 6, 7, then run the full pipeline. Save every frame, readout, t and write count.
3. **References.** None of these is ground truth.
   - (a) Varrun's 2R values from §1.
   - (b) Autos-based repeat: our measurement after the sandbox `autoFocus` and `autoStig` at the same view.
   - (c) **Stage-coordinate diameter.** Done at hfw 40 µm and focused. At 8 angles, detect the rim point, drive it within 20 µm of the frame centre, and record stage position + pixel offset. With offsets ≤ 20 µm, a pixel-scale error is negligible. Fit a circle to the 8 points to get D_stage. This tests the `pixel` scale against the stage scale.
4. **Calibration.**
   - Stage-shift test at mag 200: move ±200 µm in x and y, cross-correlate, compare with the readout `pixel`. Pass within 0.1 %.
   - Isotropy: the same lens at srot 0, 45° and 90°. √(ab) spread ≤ 0.1 % and k ≤ 1.003.
   - Magnification: hfw 1.4, 1.65 and 2.0 × D. Spread ≤ 0.15 %.
5. **Setting A/B.** On every dev seed, compare the lens recogniser hit rate on 6 kV BSE maps versus 1.5 kV ETD, and the measured D at 6 kV BSE, 15 kV ETD and 1.5 kV ETD.
   - Keep 6 kV BSE only if it recognises the lens on 6/6 seeds and its rim RMS is the lowest or within 20 % of the lowest.
   - The setting spread of D must be ≤ 0.15 %. A larger spread points to an edge-bloom bias, so use the BSE value.
6. **Go-live gate.**
   - 6/6 dev seeds within 0.5 % of reference (a) and within 0.3 % of (c).
   - All gates pass unaided.
   - Median t ≤ 90 s and maximum ≤ 150 s, with writes ≤ 70.
   - Fault injection passes: read timeouts, 503, frozen panel.
   - Then **one** untouched check on holdout seeds 5 and 10.
   - If our value differs from Varrun's by a consistent factor across seeds, stop and resolve scale or definition before going live.

## 7. Open questions

- Accuracy of the `pixel` readout at mag 170–250, and scan isotropy or distortion at low mag (§6 step 4). This is the dominant error term.
- Does the lens recogniser work on 6 kV BSE maps? It was only proven at 1.5 kV ETD [P]. Which setting gives the cleanest, bloom-free rim?
- Do the outermost zones on some seeds have very small pillars, and so weak rim contrast? If they fall below 0.35× of the typical rim amplitude, the outermost-first rule needs a lower threshold.
- Does the organisers' "outside diameter" match Varrun's fitted boundary? Is there any outer ring or frame around the pillar field?
- Is the focus optimum near `stage.wd`? There is one data point [G]. If not, centre the sweep on the start focus with ±600 µm, at a cost of 2 frames.
- Does a multi-control `set` count as one write, and does `mag` snap to discrete values? Always read `pixel` after setting.
- Stage-scale accuracy, which reference (c) assumes.
- Map frame positions (0, ±0.3 mm) and whether the lens on the scored seed can be centred within ±580 µm of travel.
