# um-asic-pad: full side length of one square Al bond pad, out to the buried metal edge under the passivation (m)

## 1. What is measured

**Measurand.** The side length of one square aluminium bond pad, from outer metal edge to outer metal edge. This includes the ring of metal that lies under the passivation. Report it in metres.

The side is measured perpendicular to a pair of opposite edges. The two orthogonal sides are averaged, because the brief says the pad is square.

**What it is not:**
- **The bright passivation opening.** It is the inner, brighter square. It is smaller than the measurand by twice the rim width.
- **The lead.** It joins the pad on one side and is labelled background in the reference geometry [P]. In the seed images it sits below the pad at zero rotation [P]; we do not rely on which side.
- **Any bounding box.** A box includes the lead and is inflated by residual rotation.

**Edge convention (default).** The outer edge is the 50 % point (erf centre) of the step from the rim plateau to the surrounding background. Any narrow bloom line at that step is fitted as a nuisance term and excluded.
- This is **[G]**. It is a deviation from the playbook default (E_out) and is justified in section 3.
- E_out, E_pk and E_in of the outer bloom are recorded too, together with the opening edge, so the convention can be switched without new code.

**Evidence that the rim is the measurand:**
- At 15 kV ETD a fainter border is visible around the bright pad. At 5 kV BSE only the bright square shows [P].
- The team's reference geometry labels the full square including that border as `bond_pad` [P].

**Expected range.** Reference geometry fits on sandbox seeds 1, 2, 3, 4, 6, 7 give 67.0, 70.0, 80.9, 62.1, 70.0, 80.9 µm [P]. These are fits, not ground truth.
- Plausibility band for G9 (0.3-3× the range): 19-243 µm.
- Working prior: 60-85 µm.

**Tolerance.** 1.5 % relative, which is 0.93 µm at 62 µm, 1.05 µm at 70 µm and 1.21 µm at 81 µm. Design target (tol/4): 0.23-0.30 µm total error.

## 2. Instrument plan

**Assumptions behind the budget:**
- Writes are counted per control. Whether a multi-control set is one write is [G]; if it is, subtract about 15 writes.
- Frame time is about pixels × dwell plus overhead. Seconds per step assume no server stalls.

| # | Step | Settings | Writes | s |
|---|---|---|---|---|
| 0 | **Normalise.** Read schema (`res`/`detector` enums, `hv` max, `srot` range), `vacuum`, `beam`, `wd`, `wdMin`, `touchAlarm`, `frameTime`. Set geometry and beam. | `tilt=0, rot=0, srot=0, bsX=0, bsY=0`, **`hv=15000`, `detector=etd`**, `res=512x384`, `dwell=6e-7`, `mag=100` | 10 | 5 |
| 1 | **Column (playbook section 4).** Gun: ±δ probes, log-parabola, second round if below 90 %. Aperture and stigmator centre: trilaterate. Wait one frame before every panel read [P]. Re-read `gunTransmission` (free) after any later hv change. | at 15 kV, so the gun is aligned at the measuring voltage | ≤ 24 | 20 |
| 2 | **Map.** Two frames at stage (0, ±0.3 mm) [G], joined into a stage map. One brightness/contrast correction from frame percentiles (background ≈ 25 %, brightest pad ≤ 85 % of range) [G: knob response]. | mag 100, hfw 1.27 mm, native pixel 2.48 µm, so a pad is 25-33 native px | 4 | 8 |
| 3 | **Recognise and pick.** `bond_pad` recogniser with cutoffs 35/25/15 % and thin outlines removed first [P]. Choose pad **A** that has a same-row neighbour **B**. Store the A→B stage vector from the map. Move to A. | approach view **hfw 160 µm (mag 794)**, native pixel 312 nm | 2 | 4 |
| 4 | **L1 focus on A.** Row-split horizontal-derivative score S, decimated to native res. Frames at wd ± 0, 150, 300 µm, then 3 at vertex ± 50 µm, then 3 at vertex ± 15 µm. Vertex is taken from all 11 readings [P]. If the peak sits on a span edge, extend by 300 µm once. | centre on `wd` = 9.047 mm [G: asic seed 2 under this start had autoFocus 8.96 mm at 7.5 kV] | 11 | 11 |
| 5 | **Re-detect, centre, zoom.** Fit A's outer square at 160 µm and centre it (centring error below 1 µm [G]). Set hfw_meas = clip(1.7·D_coarse, 105, 140) µm. Take one 512x384 check frame and measure outer-edge σ, margins and rim presence. | 62 µm pad: hfw 105 (mag 1210, 103 nm). 81 µm pad: hfw 138 (mag 920, 135 nm). The pad is always about 600 px across. | 2 | 4 |
| 6 | **Conditional L2 / stig on A.** Only if the step-5 σ fails G5: 3 frames at f ± 40 µm, parabola on σ², set. Only if σ_x/σ_y > 1.5: probe `stigX`/`stigY` at 0, ±0.15, parabola on σ² of the worse axis. | 512x384, dwell 6e-7 | 0-8 | 0-12 |
| 7 | **Measure A (cross-check frame).** One fresh full frame. | **res 1024x768, dwell 2e-6** (about 1.6 s) | 2 | 3 |
| 8 | **Measure B (fresh pad).** Move by the A→B vector. Frame B1 at srot 0. If B's outer square is within 5 % of a frame edge, recentre (+1 write) and retake. Set `srot=π/2`, take frame B2. | same | 2-3 | 6 |
| 9 | **Compute, gate, submit.** | | 1 | 2 |
| | **Total** | | **58-75** | **63-80** |

**Budget against limits:**
- Tier A: target submit ≤ 90 s, soft deadline 150 s, hard deadline 420 s, absolute 540 s.
- Writes: stop optional repairs at 130, never pass 175 before submit.
- Lessons for scale: align 70 s and locate 87 s on this exact start state, with server stalls [P].
- HTTP timeout about 10 s, with retries on read timeouts [P/G]. Never auto-retry `submit`.

**Safety:**
- `wd` is never written.
- Tilt only goes down, from 0.422 to 0.
- Read `touchAlarm` after every stage or tilt change.

**Dose:**
- A takes all the focus frames. B, the pad that is reported, gets 2 measurement frames only.
- Why: MEMS fingers grew 3.11 → 3.57 µm over repeated frames at 15 kV [P on MEMS]. ASIC growth at 15 kV is unknown [G].
- No charging was seen on ASIC [P].

## 3. Measurement algorithm

### Deviations from the playbook, and why

1. **The measuring voltage is set in Stage 0, not left at the start state (7.5 kV BSE).**
   - The rim is invisible at 5 kV BSE [P]. Keeping the start beam would measure the opening, a systematic miss.
   - Setting 15 kV before the gun step avoids re-aligning later.
   - Pads were found live at 7.5 kV BSE, and ETD maps of ASIC worked after the outline fix [P]. A 15 kV map was never run live [G]; it is tested offline on the 15 kV ETD recordings.
2. **The approach view is 160 µm, not 120 µm.**
   - At 120 µm the frame is only 90 µm tall, so an 81 µm pad would have 4.5 µm of margin.
   - Region centring was 7-9 µm off [P], so the pad would leave the frame.
3. **L2 fine focus is conditional, not mandatory.**
   - The playbook made L2 mandatory because a 15 µm view of a 1 µm grating was invisible after L1 [P].
   - Here the pixel is 100-135 nm and the outer edge is a step. A symmetric PSF does not move a step's 50 % point.
   - L1 on a pad reached 17-21 µm of autoFocus [P]. With the blur model (≈ 0.01 × defocus [G]) that is about 0.2 µm of blur.
   - G5 measures σ directly and triggers L2 if the blur could merge the opening and outer edges.
4. **Default edge is E_50 of a buried step, not E_out.**
   - E_out was derived from topographic bright rims on MEMS fingers [P].
   - The pad's outer metal edge is seen through passivation as a level change. If a bloom line rides on it, that is the passivation surface step, whose offset from the metal edge depends on passivation thickness [G].
   - The 50 % point is invariant to blur and interaction-volume width, which is exactly what offline test 6.3(a) checks.
5. **The profile is reduced in short strips along each edge, not by averaging a whole row band.**
   - A square has four edges, and the lead breaks the invariance along one of them.
   - Each strip is still the OPM reduce-to-1-D step, done locally.

### OPM specialisation

**Orient.**
- `srot=0`, `tilt=0`, `rot=0` (G2 checks the readouts).
- Frame B1 measures the pad's x side along the fast axis. Frame B2 at `srot=π/2` measures the pad's y side along the fast axis.
- Each frame also gives the other side along the slow axis.

**Step by step, per frame:**

1. **Load and normalise.**
   - Load the uint16 768x1024 frame as float.
   - Read `pixel` p (m) after a one-frame wait following the last mag change. Cross-check it against hfw/1024 and 0.127/(mag·1024); log a mismatch above 0.1 %.
   - Fit a plane to pixels outside a 1.4·D box around the pad and subtract it (removes the slow background gradient). No thresholding is used for measurement.
2. **Coarse geometry (used only to place strips).**
   - Gaussian smoothing σ = 4 px, then a threshold at 15 % between the background mode and the brightest mode.
   - Morphological opening with a disk of radius 0.15·D_coarse px to cut the lead.
   - Take the largest component and fit `minAreaRect`: centre c, angle θ, side estimates a and b.
   - Reject the frame for re-centring if the rectangle is within 5 % of the frame border.
3. **Strips.**
   - For each of the four sides, place strips 24 px wide along the edge over the central 80 % of the side (corners skipped, 10 % at each end). That is about 20 strips per side at D ≈ 600 px.
   - Each strip profile runs along the outward normal n from 0.30·D inside to 0.12·D outside the coarse edge, sampled at 1 px by bilinear interpolation in the θ-rotated frame and averaged over the 24 px along the edge.
4. **Edge finding per strip.**
   - (a) Derivative-of-Gaussian with σ = 1.5 px. Find the outermost extremum where intensity drops outward with amplitude ≥ 5× the noise rms (noise from a background strip). This is the outer metal edge, s_out. The next inward extremum of the same sign is the opening edge, s_in.
   - (b) Fit the model over s_in − 8 px to s_out + 30 px:
     I(s) = B + (R−B)·Φ((s_out − s)/σ_o) + (O−R)·Φ((s_in − s)/σ_i) + Σ_{e∈{in,out}} a_e·exp(−(s−m_e)²/(2w_e²))
     - Levels: background B, rim plateau R, opening O.
     - Gaussian bloom terms have free positions m_e within ±3σ of their edge and w_e ≤ 4 px.
     - Use Levenberg-Marquardt initialised from (a).
   - (c) Record s_out (E_50, the default), the outer bloom peak m_out (E_pk), the half-max points of the bloom (E_in and E_out), s_in, σ_o and the residual rms. Also record the plain 50 % crossing between R and B without bloom terms, as a model-free check.
5. **Strip acceptance.** A strip is kept if all of these hold:
   - The fit converges.
   - (R−B) ≥ 4× noise rms.
   - (R−B) is within 0.5-2× the side's median.
   - s_out − s_in ≥ 4 px and ≥ 0.5 µm (two nested edges).
   - s_out is within 3·MAD (floor 1 px) of the side median.

   Strips crossing the lead have no outer step inside the window, or a step far outside it, and fall out here. A side needs ≥ 8 accepted strips and ≥ 60 % acceptance.
6. **Line fit per side.**
   - Convert the accepted (t, s_out) points to image coordinates.
   - Fit a total-least-squares line with Huber weights (k = 1.5·MAD) and iterate twice.
   - Output: angle φ_k, offset, residual rms and the standard error of the offset (rms/√n).
7. **World geometry.**
   - Map the line points through the inverse of the measured view matrix A = R(srot)·diag(1, cos tilt)·R(rot) [P rule, seed 6], using the readout angles.
   - At the intended zero readings A is the identity rotated by srot. The inverse also corrects a tilt that could not be zeroed.
   - Lines are then expressed in stage-aligned µm using p.
8. **Side lengths.**
   - For each opposite pair, compute the mean perpendicular distance from the sampled points of one line to the other over their common span, evaluated about the pad centre.
   - Gates: parallelism |φ_L − φ_R| ≤ 0.3°, orthogonality 90 ± 0.5° [G].
   - Each frame gives side_x and side_y; B1 and B2 give four values (each pad side once along the fast axis and once along the slow axis). Frame A gives two more.
9. **Scan-axis check.**
   - If the fast-axis values of B1 and B2 agree within 0.2 % with the slow-axis values, the final value is the mean of the four B values.
   - Otherwise use only the two fast-axis values.
10. **Uncertainty.** Combine the per-side SEs in quadrature for the mean. Report a spread equal to half the max-min of the four B values.
11. **Final value.** value_m = mean side (µm) × 1e-6. Assert 19e-6 ≤ value ≤ 243e-6 before submit.

**Expected precision.** About 20 strips × 24 lines per side, with per-strip edge noise of about 0.2 px [G], gives about 0.05 px per edge, about 8 nm on the side. Precision is not the problem; the convention and identity are.

## 4. Error budget

Reference case: 70 µm pad, hfw 120 µm, pixel 117 nm. Tolerance is 1.05 µm (1.5 %); the design target is 0.26 µm.

| Source | Size (µm on side) | % | Basis / control |
|---|---|---|---|
| **Identity: opening measured instead of full metal** | 2-10 | 3-15 | G3 nested-edge test; fatal if missed [G size] |
| **Edge convention on the buried step** (E_50 vs bloom peak vs foot) | 0.3-1.0 if wrong | 0.4-1.4 | Largest residual risk [G]; settled by test 6.3(a) |
| Pixel scale (readout accuracy, nonlinearity across 600 px) | ≤ 0.2 | ≤ 0.3 | [G]; stage-shift and srot-90 checks offline |
| Blur coupling of opening and outer edges | < 0.05 if rim ≥ 4σ | < 0.07 | G5 (σ ≤ rim/4) |
| Dose growth on B (2 frames at 15 kV) | ≤ 0.05 | ≤ 0.07 | [G from MEMS P]; A-vs-B check |
| Residual tilt 0.02 rad (G2 limit) | 0.014 | 0.02 | cos(0.02); A⁻¹ correction |
| Residual rotation | ≈ 0 | ≈ 0 | Per-edge line fit; a bounding box would cost 1.7 % at 1° |
| Lead contamination | ≈ 0 after strip rejection | — | Step 5 acceptance |
| Random (noise, strip fit) | 0.01 | 0.015 | n ≈ 20 strips per side |
| Drift and charging within a 1.6 s frame | ≤ 0.02 | ≤ 0.03 | No charging on ASIC [P]; G6 |
| **RSS, convention right** | **≈ 0.21** | **≈ 0.3** | q ≈ 0.9 [G linear q] |
| **RSS, convention off by one bloom width** | ≈ 0.6-1.0 | 0.9-1.4 | Inside tolerance but q ≈ 0.55-0.7, so the convention must be settled offline |

## 5. Submit gates and fallbacks

| Gate | Pass condition (this challenge) | On fail |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | Second round; below 50 % after two rounds, continue with dwell × 4 |
| G2 geometry | tilt, rot, srot readouts within 0.02 rad of intent (read after one frame) | Re-set once. If tilt stays nonzero, keep going: A⁻¹ correction plus the G8 rule |
| G3 identity | Map recogniser aspect 0.85-1.15. All 4 sides show two nested edges. Rim width 0.5 µm to 0.2·D, ≥ 4 px. Rim contrast (R−B)/(O−B) in 0.05-0.8 [G, calibrate offline]. Rim widths of opposite sides within 50 % | Rim retry (below) |
| G4 sampling | Outer square ≥ 5 % from every frame edge. D ≥ 400 px. ≥ 8 accepted strips and ≥ 60 % per side | Recentre and retake. If the pad does not fit, hfw × 1.25 |
| G5 sharpness | Outer σ_o ≤ min(0.3 µm, rim width/4). S significance ≥ 10 on the check frame | L2 on A (step 6), then return to B |
| G6 stability | Saturated pixels < 1 % (none in rim or background strips). `charging` off. Mean brightness B1 vs B2 within 5 %. Pad-centre shift vs prediction < 1 px after srot. B1 and B2 sides within tol/4 = 0.375 % | Third frame at srot 0; median of the three |
| G7 precision | SE of the mean side ≤ 0.375 % | Extra frame of B (practically never triggered) |
| G8 cross-check | x side vs y side within tol/3 = 0.5 %. Pad A vs pad B within 0.5 %. Parallelism ≤ 0.3°, orthogonality 90 ± 0.5° | See diagnosis rules below |
| G9 plausibility | 19-243 µm | Treat as identity failure: re-run the recogniser at 160 µm with the next cutoff |

**Rim retry (G3 fail), at most 25 s:**
1. Switch the detector to BSE at 15 kV (1 write; no gun or focus change expected [G]) and retake B1.
2. If there is still no rim, and the schema allows it, try hv 20 kV ETD: re-read the gun, refocus with 3 frames on A, re-centre (shift after hv change up to 3 µm [P on photonic]) and retake.
3. If there is still no rim, submit opening side + 2·r_prior, where r_prior is the median rim inset measured offline on dev seeds (section 6). This is low confidence, but the bare opening is certainly wrong.

**G8 diagnosis, x vs y:**
- If the longer axis follows the **scan** between B1 and B2, it is scan anisotropy: use only the fast-axis values.
- If it follows the **sample**, re-read tilt. If tilt is nonzero and cannot be fixed, submit the **longer** side, because projection only shortens.
- If tilt reads 0, look for a contaminated side (high strip residuals, low acceptance), drop that pair and use the other.

**G8 diagnosis, A vs B:**
- Prefer B, which is fresh.
- If A > B, log it as dose growth.
- If B looks anomalous (G3 marginal), take the pad on the other side of A as C, once (1 write and 2 s). Use the median of the three.

**Value ladder when time or retries run out.**
- Repairs stop at the 150 s soft deadline or after 2 repairs per gate. At 420 s, submit unconditionally.
1. Gated B value.
2. Ungated B value, fast-axis sides only.
3. A value from step 7.
4. Same algorithm on the 160 µm L1 frames.
5. Opening + 2·r_prior.
6. Map estimate, if D_map is within 50-100 µm.
7. 70.0 µm (median of the sandbox sides).

Confidence is the weighted fraction of gates passed and never blocks the submit.

## 6. Offline validation

1. **Synthetic unit tests** (numpy only, no instrument). Render pads with:
   - known side 60-85 µm and rim 0.5-6 µm;
   - rim contrast 0.05-0.6;
   - optional bloom on each edge, a lead on a random side 10-40 % wide;
   - rotation ±3°, blur σ 0.5-5 px, Poisson and Gaussian noise;
   - tilt squash cos(0.42) applied through the view rule.

   Pass criteria:
   - E_50 within 0.05 % of truth without bloom, and within 0.1 % with bloom.
   - The lead is always rejected.
   - The no-rim render fails G3 and never returns the opening as a gated value.
   - The tilted render fails G8 unless A⁻¹ is applied.

   The fake instrument has no rim [F], so it is not used for this challenge's accuracy.
2. **Replay corpus.**
   - Run `apply_challenge_start(inst, 'um-asic-pad')` on sandbox seeds 1, 2, 3, 4, 6, 7 and execute the full state machine with submit stubbed. Save every frame and readout.
   - Check the 15 kV ETD map recogniser on these maps and on the 600 µm-wide 15 kV ETD recordings.
   - Checks: pad found on 6/6, A→B neighbour move lands B inside the margin on 6/6, writes ≤ 90, time ≤ 90 s median.
3. **Edge-convention experiment, the deciding test.** In the sandbox, after autoFocus and autoStig, on a fresh pad per condition:
   - (a) kV and detector invariance: 10, 15, 20 kV ETD and 15 kV BSE. Compute E_50, E_pk, E_out, the foot and the opening for each. **Pass:** the default convention varies ≤ 0.2 % across conditions. If another convention is more invariant, it becomes the default.
   - (b) Two magnifications, hfw 105 and 140 µm. A physical rim stays constant in µm; blur stays constant in px. Pass: ≤ 0.2 %.
   - (c) Rotation invariance at srot 0, 45°, 90°. Pass: ≤ 0.2 %.
   - (d) Agreement with the reference fits (67.0 / 70.0 / 80.9 / 62.1 / 70.0 / 80.9 µm [P]), noting that they are not independent truth. Pass: within tol/2 = 0.75 % on 6/6.
4. **Scale calibration.**
   - Move the stage by 20 µm at hfw 120 µm and cross-correlate. The readout pixel must agree within 0.3 %.
   - Isotropy: the srot 0 vs 90° sides must agree within 0.2 %.
5. **Rim-inset prior for the fallback.**
   - Measure opening O and full side F on the 6 dev seeds and record r = (F−O)/2 and F/O.
   - Use whichever is more constant. Accept the fallback as useful only if its spread is ≤ 1.5 % of the side; otherwise keep it but mark it very low confidence.
6. **Failure injection on replays:**
   - start beam kept at 7.5 kV BSE, which must route to the rim retry;
   - pad cut by the frame edge, which must recentre;
   - tilt not zeroed, which G8 or A⁻¹ must handle;
   - a read timeout mid-focus, which must retry;
   - dose test: 15 extra frames on A, with A−B growth logged.
7. **Go-live gate.**
   - 6/6 dev seeds within 0.75 % of the reference, with all gates passing.
   - Median time ≤ 90 s and writes ≤ 90.
   - Convention test 3(a) passed.
   - Then one untouched run each on holdout seeds 5 and 10, with the same pass criteria.
   - Scored run only with team agreement, `--live --i-mean-it` and both prompts.

## 7. Open questions

1. Where the organisers place the metal edge on the buried step: the 50 % point, the bloom peak or the foot. Test 3(a) gives evidence but not truth. This is the dominant risk to q.
2. Does 15 kV BSE show the rim as a cleaner step than ETD? Does 7.5 kV (the start voltage) show it at all with ETD? If so, the hv change could be dropped.
3. Rim width and rim contrast per seed. The G3 thresholds (0.5 µm, 0.05-0.8) are [G].
4. Does focus at 15 kV match the wd-based prior (asic seed 2: wd 9.047 mm, autoFocus 8.96 mm at 7.5 kV)? Is the image shift after an hv change on ASIC similar to photonic's up to 3 µm?
5. Dose growth on ASIC at 15 kV. If it is absent, pad B could be dropped to save one move.
6. Are all pads within one seed the same size? Pad sides repeat across seeds (70.0 on seeds 2 and 6, 80.9 on 3 and 7), which hints at a discrete set [G]. It is not used for snapping.
7. Whether a multi-control set counts as one write, and whether `srot=π/2` is inside the schema range.
8. Brightness/contrast knob response at 15 kV ETD, needed for the one-step manual adjustment.
9. Is the `pixel` readout exact? Is there scan nonlinearity across 600 px or anisotropy between the fast and slow axes?
10. Is hv > 15 kV allowed, for the second rim retry?
11. Does a 15 kV, mag 100 map of ASIC (never run live) keep the pad recogniser working, given the outline glow with ETD [P]?
