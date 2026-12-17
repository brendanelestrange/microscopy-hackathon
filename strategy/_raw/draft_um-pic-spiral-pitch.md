# um-pic-spiral-pitch: radial centre-to-centre spacing of adjacent turns of the buried double spiral waveguide

Evidence tags as in the playbook: **[P]** measured live in the previous sandbox logs, **[F]** fake instrument only, **[G]** guess to be checked offline.

## 1. What is measured

**Measurand.** The spacing between the centrelines of two neighbouring waveguide lines of the buried SiN spiral, measured along the local radius of the spiral. The answer is in metres.

- **Edge convention does not matter.** This is a centre-to-centre spacing, so the same edge bias on both lines cancels. Line centre is the ridge or centroid of each line's profile. The E_out/E_pk/E_in question that dominates the width challenges does not apply.
- **Radial versus normal spacing.** The spacing is taken radially, then corrected to the local normal by cos ψ. Here ψ = atan(P/(2πr)) is the spiral's pitch angle. ψ is below 1°, so the correction is ≤ 1.5·10⁻⁴.

**Which spacing: the factor-2 decision.** The spiral is two interleaved arms [P, Varrun's photonic geometry fits, seeds 1-4, 6, 7]. Going outward along a radius, the lines alternate between arm A and arm B.

- **Primary answer: s, the nearest-neighbour line spacing.** For a uniform interleave, s = P/2, where P is the per-arm pitch. Three reasons, all [G] because no ground truth exists:
  1. The brief speaks of "the buried spiral waveguide", singular. A two-arm spiral is one waveguide that goes in on one arm and comes out on the other through a central S-bend. The turn of that waveguide radially next to a given turn is the other arm's segment.
  2. Where these briefs want a neighbour skipped, they say so explicitly: mems-pitch says "Skip the fixed finger between them". This brief does not.
  3. "Centre-to-centre spacing of adjacent turns" is the usual crosstalk spacing between neighbouring waveguides.
- **Pre-registered alternative: 2s, the per-arm pitch.** A second operator submits this only if the primary run comes back "value out of tolerance" and nothing else in the run is suspect.
- **If the run shows only one arm.** If the arm test (section 3, step 6) finds P/s ≈ 1, s is the turn spacing and there is no ambiguity.
- **If the interleave is non-uniform.** If the arm offset φ is outside 0.40-0.60, the answer is still the mean spacing P/2, and the result is flagged [G].

**Expected range: unknown. It must be measured offline before anything else.**

- The previous attempt never measured the live spiral spacing.
- Varrun's sandbox geometry [P] gives an inner radius of 60, 70 or 80 µm and 4 or 6 turns per arm, which means 8-12 visible lines.
- The spiral was labelled in 15 kV images 240 µm wide, so it is resolvable at 234 nm pixels. That suggests s ≳ 1.4 µm [G].
- The fake scene was solved at mag 2000 [F]. That says nothing about the real value.
- Working guess: s = 1.5-6 µm [G]. Offline step 6.1 replaces this with `S_PRIOR_RANGE` and `S_PRIOR_MEDIAN` from seeds 1-4, 6, 7.

**Tolerance.** 2 % relative, so 30-120 nm for s = 1.5-6 µm. Design target: total error ≤ 0.5 % (q ≈ 0.88, assuming q is linear in error [G]).

## 2. Instrument plan

**One beam setting for the whole run: 15 kV, ETD, spot 7 (start value).** It is set in Stage 0, before the gun is aligned.

- **Why 15 kV ETD.**
  - The spiral is clear at 15 kV. It is faint or invisible at 7 kV BSE, which is the start state [P].
  - Labels exist only for images taken at ≥ 10 kV [P]; the training settings put those at 15 kV ETD.
  - The photonic canonical 1.5 kV does not reach the buried layer [P].
- **Why never change hv after locate.** A voltage change shifts the image by up to 3 µm [P], and gun alignment may depend on hv [G]. Keeping 15 kV throughout removes both problems.
- **Charging risk is low at these views.** The charging readout stayed off at 100-240 µm views at 2.5-15 kV [P]. Charging was only seen at views of about 20 µm.
- **15 kV BSE** is tested offline as an alternative (section 6).

| # | Step | Settings | Writes | Time |
|---|---|---|---|---|
| 0 | Schema, readouts (`vacuum`, `beam`, `wd`, `wdMin`, `touchAlarm`, `frameTime`) | Pump or beam on if needed. HTTP timeout 10 s [G]; 3 retries on reads and idempotent sets, including ReadTimeout. Never auto-retry submit | 0 | 2 s |
| 1 | Normalise | tilt 0, rot 0, srot 0, bsX = bsY = 0, hv 15000, detector etd, res 512x384, dwell 6e-7, mag 100. Never touch `wd`. Read `touchAlarm` after the move | 1 (up to 9 if each control counts as a write [G]) | 3 s |
| 2 | Gun `gtX, gtY, gsX, gsY` | ±δ probes, parabola on log transmission, up to 2 rounds (start is 4 %) [P recipe] | ≤ 12 | 10 s |
| 3 | Aperture `apX, apY`; stigmator centre `scX, scY` | 3 probes plus start reading, trilaterate, verify. One-frame wait before every panel read (frozen meters) [P] | ≤ 12 | 12 s |
| 4 | Brightness and contrast | 1 frame; set so the 0.5-99.5 percentiles land at 5-95 % of range (linear model [G]) | 1 | 2 s |
| 5 | Map | mag 100 (hfw 1.27 mm, pixel 1.24 µm), 2 frames at stage centres (0, ±0.3 mm) [G]. Heater recogniser: patch of straight parallel lines [P at 7 kV BSE; at 15 kV ETD G, see 6.4] | 2 | 6 s |
| 6 | Approach heater | Move to the heater bbox centre; mag 1058 (hfw 120 µm, pixel 117 nm) | 2 | 3 s |
| 7 | L1 coarse focus | On heater edges with heater lines vertical in the image (srot = 0 if the heater is vertical at rot 0; otherwise rotate). Row-split sharpness S on native 512x384 rows. 5 frames over ±300 µm around `wd` [G], then 3 + 3; vertex from all readings [P] | 11 | 14 s |
| 8 | Coarse spiral frame | hfw_c = clamp(1.4·max(bbox_w, bbox_h/0.75), 250, 500) µm, pixel 245-490 nm. res 1024x768, dwell 3e-6 (2.4 s), 2 frames. Gives centre, r_in, r_out, s0, line count, heater angle and pitch, arm test, s_coarse | 2 | 8 s |
| 9 | L2 fine focus (sacrificial site) | Stay at the spiral centre: inner disc r < r_in has heater lines but no spiral. mag for hfw_m (step 10), 512x384, dwell 6e-7, heater vertical. S sweep: 5 frames over ±200 µm, then 3 over ±40 µm. Mandatory, because L1 was 180-780 µm from autoFocus on this target [P] | 9 | 11 s |
| 10 | North site | Stage move at srot = 0 to centre + r_mid·û. Here û is the heater-line direction and r_mid = (r_in + r_out)/2. Then srot so û lies along image +x: heater lines horizontal, spiral turns vertical. res 1024x768, dwell 3e-6. Re-check contrast | 3 | 4 s |
| 11 | North frames | hfw_m = clamp(25·s0, 1.2·(r_out − r_in) + 4·s0, 45·s0), limited to 30-160 µm. Pixel = hfw_m/1024, target ≥ 20 px per spacing (s0 = 3 µm gives hfw 75 µm, mag 1693, 73 nm, 41 px). 2 frames | 0 | 6 s |
| 12 | South site | Stage move by −2·r_mid·û, rotated back to srot = 0 for the move then restored, or moved directly with calibrated srot geometry (see 7). 2 frames | 1-3 | 7 s |
| 13 | Compute, gates, submit | Orchestrator submits | 1 | 2 s |

**Budget.** About 58-66 writes and about 90 s of steps. With 20-30 s of request latency the planned submit is at about 115 s (decay factor 0.79), well inside the Tier C target of 180 s.

**Repair budget.** One repair cycle is allowed: at most 40 s and 15 writes.

**Deadlines.**
- Soft deadline 270 s: stop refining.
- Hard deadline 420 s: submit the best estimate.
- Absolute deadline 540 s.
- Writes: stop optional work at 130; never pass 175 before submit.

**Moves and rotation.** All stage moves are computed in stage coordinates from the coarse frame (taken at srot = 0, tilt = 0, rot = 0) and executed at srot = 0. srot is changed only afterwards. This assumes srot rotates the image about the frame centre [G, checked in 6.5].

**Dose.**
- Focus frames land on the inner disc, which has no spiral.
- Each measurement site gets exactly 2 fresh frames.

**Astigmatism is not corrected.** This is a deliberate deviation, explained in section 3.

## 3. Measurement algorithm

**Deviations from the playbook, and why.**

1. **hv.** 15 kV ETD for all stages instead of the photonic 1.5 kV. The playbook's own exception for this target applies.
2. **No stigmation step.** The answer is a spacing between line centres. A symmetric PSF from residual astigmatism or defocus lowers contrast but does not move centroids. Residual stig shifts best focus by about 40 µm [P]. By the blur model that is 0.4 µm of blur at hfw 100 µm [G], against a target of ≤ s/4. This saves about 15 s (3 % of the score) and 6-8 writes. The gate on spiral visibility (G5) catches the case where blur actually matters.
3. **No anti-harmonic "longest period" rule from 7.4.** With two arms of slightly unequal contrast, that rule would return P = 2s, which is the factor-2 trap. The period is the comb fit over all detected lines at their nearest-neighbour index. The autocorrelation is used only as a cross-check.
4. **Polar unwrap with shear instead of a full radial average.** An Archimedean spiral averaged over 360° smears by a whole arm pitch and the lines disappear.
5. **"≥ 8 periods" relaxed.** The requirement becomes ≥ 5 spacings per site and ≥ 10 over both sites, because a 4-turn spiral has only 7 spacings.

**Steps (OPM specialisation: orient → 1-D → estimate → convert and gate).**

1. **Coarse frame analysis** (step 8; frames decimated to native 1024x768, the 2 frames averaged).
   - **Heater.** Take the 2-D FFT and find the angularly sharp peak (straight lines). That gives the heater angle α_h and heater pitch h. Spiral energy shows up as a broad ring instead.
   - **Annulus.**
     - Band-pass the image around 1/s using an oriented filter that rejects the α_h direction.
     - Smooth the local energy over 2·s0.
     - Threshold it to get the annulus mask.
     - Fit circles by least squares to the inner and outer boundaries. Outputs: centre (cx, cy), r_in, r_out, and circularity (x/y radius ratio, which also checks tilt and isotropy).
     - The centre must lie within 10 µm of the heater bbox centre [G: "around the heater's centre"].
   - **s0.** In ±8° sectors along ±û (radius parallel to the heater lines, so heater lines average out), take the profile and its autocorrelation. s0 is the first strong peak, refined by a parabola.
   - **Line count.** n = number of ridges between r_in and r_out.
   - If the spiral is unresolved here (s0 < 4 px), see G4 in section 5.
2. **Arm test** (coarse frame).
   - Polar unwrap the annulus at Δr = 1 px and Δθ = 1 px/r_mid.
   - In 72 sectors of 5°, fit a sinusoid at frequency 1/s0 to the radial profile and record its phase φ(θ). Skip sectors within 30° of the heater normal and interpolate across them.
   - Unwrap φ over 2π. The total phase advance in cycles equals P/s, the number of arms.
   - Expect 2.0. Accept [1.7, 2.3] as two arms and [0.85, 1.15] as one arm.
   - A centre error adds a once-per-turn modulation that integrates to zero, so the total advance is unbiased.
   - **s_coarse** (fallback value): de-shear the unwrap with the measured slope P/(2π), average the usable sectors, then comb-fit as in step 5.
3. **Measurement frames** (steps 11-12).
   - Average the 2 frames after checking their cross-correlation shift (< 1 px).
   - Predict the spiral centre in frame pixels from the stage move: it lies about r_mid/pixel off-frame along −x for north, +x for south.
4. **De-curve and de-shear.**
   - Polar unwrap the frame about the centre over r ∈ [r_in − 2s0, r_out + 2s0] and θ ∈ ±15° (central rows only). Δr = 1 px; bilinear sampling of native-resolution pixels.
   - Find the parameters that maximise the variance of the θ-averaged profile:
     - d, the centre distance, over ±10 µm;
     - k, the shear, over ±(P_max/2π), with c_y fixed at its prediction.
     - A straight-line model (R → ∞, plain 0.05° de-skew) is tried as well, in case the spiral has straight sides [G]. The better model wins.
   - Row weights equal the per-row power at 1/s0, so rows lying on top of heater metal, where the spiral is occluded, count less.
   - Heater lines run parallel to the radius here, so they become constant along r and drop out.
5. **Line centres and comb fit.**
   - High-pass the profile (subtract a Gaussian of σ = 2·s0).
   - Apply a matched filter: Gaussian with σ = line width/2, estimated from the autocorrelation peak width.
   - Find the extrema in [r_in + s0, r_out]. This excludes the inner S-bend.
   - Refine each extremum with a 5-point parabola, giving sub-pixel ridge centres x_k.
   - Polarity: use whichever extrema set has the lower comb residual. Ridges and gaps both repeat at s, so the spacing is unaffected.
   - Assign indices i_k = round((x_k − x_0)/s0) and fit x_k = x0 + i_k·s by least squares. s_site is the slope.
   - Diagnostics:
     - Residual RMS.
     - Trend of local spacings against i, to check whether the spacing is constant.
     - Interleave offset φ: fit the even and odd index sets separately with pitch 2s; φ = (x_odd,0 − x_even,0)/(2s).
     - θ-bin estimates: split θ into 3 bins of 10° and comb-fit each.
6. **Cross-check estimator.** Autocorrelation of the de-curved profile; peak near s0, refined by a parabola. Report the ratio A(2s)/A(s).
7. **Convert.**
   - s_m = s_px · pixel · cos ψ, with ψ = atan(2s/(2π·r_mid)).
   - `pixel` is the readout, read one frame after the last mag change. It is cross-checked against hfw/1024 and 0.127/mag; a mismatch above 0.1 % is logged and the readout wins.
   - Final value = mean of s_north and s_south when G8 passes; otherwise see section 5.
   - Units guard: assert 1e-7 < s < 3e-5 m.
   - If the arm test finds one arm, report s; if two arms, report s = P/2 (see section 1).

## 4. Error budget

| Source | Estimate | Basis |
|---|---|---|
| Pixel-scale error (readout vs true) | ≤ 0.3 % | [G]; stage-shift test 6.5 must show ≤ 0.3 % |
| Ridge-centre noise in the comb fit (n = 8-12, 0.1 px per ridge, 40 px per spacing) | ≤ 0.05 % per site | σ_s ≈ 0.1·√(12/(n(n²−1))) px |
| Centre and curvature model (δ = 5 µm at r = 100 µm) | ≤ 0.05 % | Second order in δ/r; tangential error absorbed by the shear |
| Pitch angle ψ | 0.015 %, corrected | Geometry |
| Residual tilt ≤ 0.02 rad (G2) | ≤ 0.02 % | 1 − cos; the uncorrected start tilt 0.585 rad would give −17 %, which G2 blocks |
| Scan non-linearity or drift along fast x | ≤ 0.3 % | [G]; measured in 6.5 (two positions in the frame) |
| Symmetric blur, astigmatism, defocus | ≈ 0 for centroids | Shifts all ridges equally |
| Real spacing variation across the radius | ≤ 0.3 % | [G]; trend diagnostic, median-based |
| Charging distortion | 0 when G6 passes; up to several % otherwise | [P] charging only at ~20 µm views |
| Voltage-change image shift | 0 | hv never changes after locate |
| **RSS** | **≈ 0.5 %** | Tolerance 2 %, so q ≈ 0.88 [G] |
| Wrong definition (s vs 2s) | 100 % | Dominant risk; handled by the section 1 reasoning and the pre-registered second operator, not by measurement |
| Heater period mistaken for the spiral | catastrophic | Blocked by orientation and the G3/G8/G9 checks |

## 5. Submit gates and fallbacks

**Gates and their repairs.**

| Gate | Pass condition | On failure |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | Second round. Below 50 % after 2 rounds: continue with 4× dwell |
| G2 geometry | tilt and rot readouts within 0.02 rad of 0; srot within 0.02 rad of commanded (read after one frame) | Re-set once, then continue and lower confidence |
| G3 identity | Heater found. Annulus with 40 µm ≤ r_in ≤ 120 µm [G], circularity within 1 %. 6-14 ridges with SNR ≥ 4 in the band. Measurement axis within 10° of û. Arm test in [1.7, 2.3] or [0.85, 1.15] | Heater not found: re-map at 7 kV BSE (the proven locate setting), then return to 15 kV and re-check the gun (free readout). Annulus not found: use the heater centre as the spiral centre |
| G4 sampling | s ≥ 20 px (15 px accepted in repair); ≥ 5 spacings per site, ≥ 10 total | Re-zoom with hfw_m recomputed from the measured s. If s0 was unresolved in the coarse frame: take a 150 µm frame at the north site to get s0, then continue |
| G5 visibility and sharpness | Final heater S significance after L2 ≥ 10. Spiral profile modulation ≥ 3σ of noise | Sequence: switch to BSE (1 write) → 2× dwell (6e-6) → average 4 frames → hv to schema max ≤ 20 kV with gun re-check [G] → one L2 repeat over ±60 µm |
| G6 stability | Saturation < 1 %; `charging` off; brightness change < 5 % between frames; shift < 1 px; the 2 frames' s agree ≤ 0.5 % | Move tangentially by 0.6 frame heights to a fresh site and re-acquire at half dwell |
| G7 precision | SE ≤ 0.5 %; comb residual RMS ≤ 0.05·s; θ-bin spread ≤ 0.5 % | Third site, median of three |
| G8 cross-check | s_north vs s_south ≤ 0.67 %; comb vs autocorrelation ≤ 0.67 %; s_coarse vs s ≤ 3 %; φ ∈ [0.45, 0.55] | North/south: third fresh site at north + 0.6 frame heights, take the median of three. φ outside range: flag only (section 1 branch) |
| G9 plausibility | s within 0.3-3× `S_PRIOR_RANGE`. Not within 3 % of h, h/2 or 2h unless the arm test and orientation checks pass | Recompute with heater-aligned sectors only; if it still fails, drop down the ladder |

**Policy.**
- All gates pass: submit immediately.
- A gate fails, t < 270 s and fewer than 2 repairs used: run that gate's repair only.
- Otherwise submit by this ladder:
  1. Gated mean of the sites.
  2. Ungated median of the site values.
  3. s_coarse from the whole-annulus unwrap (step 2).
  4. `S_PRIOR_MEDIAN`.
- Always submit before 420 s.

**Confidence** is the weighted fraction of gates passed, calibrated offline. It never blocks a submit.

## 6. Offline validation

1. **Prior range.** Run `apply_challenge_start(inst, "um-pic-spiral-pitch")` on photonic seeds 1, 2, 3, 4, 6, 7 and do full runs without submit, saving every frame and readout into the replay corpus. Measure s, P, r_in, r_out and n per seed. Set `S_PRIOR_RANGE` and `S_PRIOR_MEDIAN`.
2. **References** (none is ground truth):
   - Autos-based repeat: autoFocus and autoStig at the same sites, then the same algorithm.
   - Line-count consistency: (r_out − r_in)/(n − 1).
   - Varrun's geometry files, if they survive, for radius and turn count.
3. **Definition evidence.** On all six seeds:
   - The arm test must be unambiguous.
   - φ must sit in 0.45-0.55; this is expected if arm 2 is arm 1 rotated by π.
   - The spacing trend across the radius must stay within 1 %.
   - If any seed is non-uniform, revisit section 1 before going live.
   - Ask the organisers whether "adjacent turns" means neighbouring waveguide lines, if the rules allow clarification questions [G].
4. **Beam and recogniser.**
   - Run the heater recogniser on 15 kV ETD maps of all six seeds. Required: 6 of 6; otherwise map at 7 kV BSE.
   - A/B test 15 kV ETD, 15 kV BSE and 10 kV ETD on ridge SNR. s must agree across settings within 0.3 %, since a period should not depend on the beam.
   - Check whether charging appears at a 50-100 µm hfw at 15 kV.
5. **Geometry and scale.**
   - Stage-shift test at the measurement mag: 20 µm move, cross-correlation, readout pixel within 0.3 %.
   - Same structure placed at the left and right of the frame: scan non-linearity ≤ 0.3 %.
   - srot: rotation about the frame centre, and stage-move sign conventions.
   - Circularity of the inner boundary at tilt 0: isotropy within 1 %.
   - Whether a multi-control set counts as one write (check the ledger).
6. **Focus offset of the buried layer.** Sweep focus ±800 µm around the heater S optimum and record spiral ridge contrast. The prediction is that the optimum is the same within the depth of field [G]. If the simulator shows a consistent offset Δ, apply Δ after L2. This also explains, or fails to explain, the 180-780 µm disagreement between L1 and autoFocus seen before [P].
7. **Synthetic unit tests** (new generator: double Archimedean spiral, heater line overlay, noise, blur, rotation, off-frame centre, s/h ratios of 1, 2 and 0.5). Required:
   - s recovered within 0.2 %;
   - arm test returns 2;
   - never returns 2s or h;
   - centre errors up to 10 µm tolerated.
8. **Go-live gate.**
   - 6 of 6 dev seeds within 1 % (tol/2) of the autos-based reference.
   - North/south agreement on all seeds.
   - All gates pass.
   - Submit ≤ 180 s, writes ≤ 90.
   - Replays with injected timeouts and 503s still submit before 420 s.
   - Then one untouched run each on holdout seeds 5 and 10.
   - Scored run only with team agreement, `--live --i-mean-it` and both prompts.

## 7. Open questions

- **Definition.** Line-to-line s or per-arm 2s. The sandbox cannot settle this: there is no truth there. The primary choice and the second-operator alternative are pre-registered above.
- **Real spacing range** and whether it varies with seed or radius. Settled by 6.1.
- **Interleave.** Is it uniform (φ = 0.5), and is the spiral circular or rounded-rectangular?
- **Heater occlusion.** Does heater metal hide the spiral completely where they overlap? This decides how much the row weighting matters.
- **Beam.** Whether 15 kV BSE or a higher hv gives better ridge SNR, and whether the heater recogniser works at 15 kV ETD.
- **Focus offset.** Whether the simulator renders the buried layer with its own focus.
- **Gun.** Whether gun alignment survives hv changes; this matters only for the 7 kV re-map fallback.
- **srot.** Rotation centre and the stage sign at srot ≠ 0; write counting of multi-control sets.
- **Charging.** Behaviour at 15 kV on photonic for 50-100 µm views over 2-4 frames.
- **Contrast model.** The linear brightness/contrast model and the effect of spot 7 versus other spots on resolution of the buried layer.
