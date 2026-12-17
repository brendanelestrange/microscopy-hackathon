# um-lens-period: lattice constant (row spacing along a principal axis) of the uniform square pillar test lattice beside the metalens

## 1. What is measured

**Measurand.** The brief asks for the row spacing of the uniform square test lattice, along a principal axis.

- For a square lattice this is the lattice constant *a*: the centre-to-centre distance between adjacent pillar rows, measured perpendicular to the rows.
- It is not the diagonal row spacing (*a*/√2 ≈ −29 %), not a harmonic (*a*/2 = −50 %), and not a value squashed by residual tilt (×cos 0.45 = −10 %).
- Unit: metres.

**No edge convention is needed.** A period is the spacing of the pillar centres, and centres do not depend on where the edge is placed on the rim.

- Top, bottom or mid-height does not matter at tilt 0: every pillar is projected the same way.
- So the largest open risk in the playbook (section 8.4) does not apply to this challenge.

**Expected range.**

| Source | Value | Tag |
|---|---|---|
| Seed 2, full practice run / our estimator after the sandbox autos | 0.4497 / 0.4491 µm | [P] |
| Seed 4, same | 0.4684 / 0.4690 µm | [P] |
| Test lattice size | ≈ 59.8 µm square on seeds 1-4, 6, 7 | [P, SAM log entry 22] |
| Plausibility window (G9) | 0.135-1.4 µm (0.3-3×) | |
| "Surprise" flag only, never a block | 0.40-0.53 µm | [G] |

**Tolerance.** ±1.5 % ≈ ±6.9 nm at 0.46 µm (±6.7 nm at 0.45, ±7.0 nm at 0.47). The design target is a total error ≤ tol/4 ≈ ±1.7 nm (0.375 %).

## 2. Instrument plan

**Canonical state for this run.**
- 1.5 kV, ETD, `tilt = rot = srot = 0`, `bsX = bsY = 0`, spot left at 6.
- 1.5 kV is the only setting with flat brightness on the metalens test field over 8 frames (38 → 38 %). The start settings ran away (61 → 78 %) [P].
- Lens period was measured live at 1.5 kV ETD with a 15 µm view, reaching 0.13 % from the autos-based value [P, Langa entries 7 and 9].
- hv is set once, in step 0, so the hv-dependent image shift (up to 3 µm [P]) never happens mid-run.

**Pixel counts.**

| View | hfw | mag | Pixel | Lattice period in px |
|---|---|---|---|---|
| Map | 1.27 mm | 100 | 2.48 µm native at 512 res | field ≈ 24 px |
| Approach | 120 µm | 1058 | 117 nm (1024 res) / 234 nm (512 native) | 3.9 / 2.0, so the lattice is unresolved and looks like a grey square |
| Focus frames | 15.0 µm | 8467 | 29.3 nm native (512x384) | ≈ 15.7 |
| Measurement frames | 15.0 µm | 8467 | 14.65 nm (1024x768) | ≈ 31.4 |

At the measurement view: 32 periods across x, 24 along y, about 770 pillars per frame.

**Sites inside the square.** All offsets are relative to the square centre found at 120 µm, side *s* ≈ 60 µm. With srot = 0, tilt = 0, rot = 0, the stage moves by Δstage = −(image offset).

| Site | Offset (image x, y) | Use |
|---|---|---|
| S_f | (−0.25 s, −0.25 s) ≈ (−15, −15) µm | sacrificial focus site |
| S_m | (+15, +15) µm | measurement site |
| S_m2 | (+15, −15) µm | spare, fresh |
| S_m3 | (−15, +15) µm | spare, fresh |

- A 15 × 11.25 µm frame at ±15 µm keeps ≥ 7 µm from every edge of the square.
- Why separate sites: close-ups burned a dark mark into this lattice [P]. Every site is used for at most one purpose.

**Steps.** Writes assume one multi-control `set` counts as one write; the lessons counted the beam settings as one extra write [P]. The worst case, one write per control, adds about 15 writes and still fits.

| # | Step | Settings | Writes | s |
|---|---|---|---|---|
| 0 | Normalise | GET schema; check `vacuum` and `beam`; read `wd`, `wdMin`, `touchAlarm`, `frameTime`. One set: tilt 0, rot 0, srot 0, bsX/bsY 0, hv 1500, detector etd, res 512x384, dwell 6e-7, mag 100. Wait one frame, read back tilt/rot/srot (G2) and `touchAlarm`. HTTP timeout 10 s, 3 retries on reads and idempotent sets, never on submit | 1-2 | 5 |
| 1 | Column align | Playbook section 4: gun (≤ 2 rounds, parabola on log transmission), aperture and stig centre (trilateration, one-frame wait before every panel read). Gate G1 | 18-24 | 25 |
| 2 | Brightness/contrast (new, the playbook is silent on it) | Autos are locked. Histogram of a fresh frame: target 1st percentile ≥ 3 %, 99th ≤ 95 %, saturation < 0.5 %, spread (p99 − p1) ≥ 30 % of range. One proportional correction of brightness then contrast. Response slope from the offline calibration [G] | 1-2 | 3 |
| 3 | Map | 2 frames at mag 100, stage (0, +0.3 mm) and (0, −0.3 mm), joined in stage metres | 2 | 6 |
| 4 | Recognise | Lens = largest disc (prior 309-437 µm diameter). Test field = solid square (side 45-75 µm, fill ≥ 0.85 of its bounding box, aspect 0.9-1.1), the nearest such square to the lens. The fill rule rejects the alignment cross. Brightness cutoffs 35/25/15 %, thin outlines removed first, empty map returns nothing [P] | 0 | 1 |
| 5 | Approach | Stage to square centre + mag 1058 (hfw 120 µm), res 512x384. Re-detect the square and centre it to ±2 µm | 2 | 5 |
| 6 | L1 coarse focus | Row-split sharpness S on the square's vertical edges. 5 frames at focus = `wd` + {−300, −150, 0, +150, +300} µm [G centre]; if the peak is at an end, add 2 frames further out. Then 3 frames at vertex + {−50, 0, +50} µm at res 1024x768. Vertex from all readings [P]. If S significance < 4 everywhere: do not move focus, use the lens edge instead | 8-10 | 15 |
| 7 | Square geometry | Re-detect the square in the focused 1024 frame: centre, side *s*, edge angle θ_sq. Place sites. Gate G3a | 0 | 1 |
| 8 | Go to S_f | Stage to S_f + mag 8467, res 512x384, dwell 6e-7. One brightness/contrast check on the frame (0-1 write) | 1-2 | 3 |
| 9 | L2 lattice focus (section 3.3) | Frames at focus offsets {0, −50, +50} µm about the L1 vertex. Extend to ±100, ±150 if fewer than 2 frames have signal. Then 2 frames at vertex ±15 µm. Per frame: lattice peak powers, angle θ, running period estimate | 5 (3-9) | 12 |
| 10 | Go to S_m | Stage to S_m, res 1024x768, dwell 1e-6 (frame ≈ 0.8 s). If \|θ mod 90°\| > 3°, set srot = −θ in the same set so one lattice axis lies on the fast scan | 1 | 3 |
| 11 | Measure | Wait frameTime + 0.05 s. Acquire frame A, then frame B (reads are free). Read `pixel`, `hfw`, `mag`, `tilt`, `srot`, `charging` after one frame. Compute, run gates | 0 | 5 |
| 12 | Repair (only on a failed gate) | Section 5: S_m2 / S_m3, srot + 90°, stig probe | 0-8 | 0-25 |
| 13 | Submit | Orchestrator only | 1 | 1 |

**Totals.**
- Nominal: ≈ 42-50 writes and ≈ 85 s.
- Worst case with repairs: ≈ 75 writes and ≈ 150 s.
- Budget: 180 writes and 600 s. The playbook deadlines apply: Tier A, target ≤ 90 s, soft 150 s, hard 420 s, absolute 540 s.
- The lessons' runs took 113-154 s, of which 20 of 37 frames were the close-up focus [P]. Step 9 replaces those 20 frames with typically 5.

**Shared with um-lens-pillar-diameter.**
- Steps 0-9 are identical: same hv, detector, recogniser, sites and L2 focus.
- The pillar task then zooms in on S_m.
- The lattice period from step 11 doubles as an in-frame scale check for the pillar task.

## 3. Measurement algorithm

### 3.0 Deviations from the playbook, and why

1. **L2 focus metric.** L2 uses the power of the lattice Fourier peaks, not the row-split S or the edge-blur parabola.
   - The lattice is a 2-D target, and S is blind to horizontal edges [P].
   - Peak power integrates about 770 pillars, so it is immune to noise and to horizontal streaks.
   - log(peak power) is quadratic in defocus under a Gaussian blur [G, follows from the blur model], so a parabola is the right fit.
   - The (1,0), (0,1), (1,1) and (1,−1) peaks give four directional sharpness values per frame for free. This replaces a separate astigmatism probe.
2. **No mandatory stigmation.** A symmetric PSF, elliptical or not, changes peak amplitudes but not peak positions. Astigmatism matters here only if it kills the signal (G5).
   - Saving: 6-10 writes and 15-25 s, against a 1-2 % score gain if stigmation is skipped. This is the playbook's trade rule.
3. **2-D estimator instead of forcing orientation with srot.** The lattice basis comes from the 2-D spectrum.
   - srot is used only when |θ| > 3°, to keep one axis on the fast scan, where drift distorts the scale least.
   - That srot write is folded into step 10, so it costs nothing extra.
4. **Dwell 1e-6 instead of 1.5-3e-6.** This limits charging and burn. Period precision is not photon-limited with about 770 pillars (section 4).
5. **Manual brightness/contrast step.** It is added because the autos are locked and ETD at 1.5 kV changes the signal level from the BSE start.
6. **Stricter precision gate (0.2 % instead of tol/4).** The expected statistical error is about 0.02 %, so a value near tol/4 means something is broken.

### 3.1 Pre-processing (each frame, float64, 768 × 1024)

1. Mask saturated pixels (≥ 99.5 % of full scale); count them for G6.
2. Remove slow brightness gradients (charging, detector shading): subtract the image blurred with a Gaussian of σ = 64 px. Then divide by the global standard deviation.
3. **Geometry correction.** If the `tilt` readout t ≠ 0, map pixel coordinates r → r′ = R(srot)·diag(1, 1/cos t)·R(−srot)·r. This undoes the squash in the measured view rule [P].
   - At |t| ≤ 0.02 rad the correction is ≤ 0.02 %; it is applied anyway.
   - At srot = 0 it reduces to y′ = y / cos t.
4. Apply a 2-D Hann window.

### 3.2 Lattice basis (fundamental selection)

1. Take the 2-D FFT, zero-padded to 2048 × 2048, and compute the power spectrum.
2. Mask DC (|k| < 8 cycles per frame) and frequencies outside the plausibility band (periods 0.135-1.4 µm, expressed in px with the readout pixel).
3. **Peak list.** Local maxima with SNR ≥ 6, where SNR = peak power / median power in an annulus of ±10 % |k| that excludes peaks.
4. **Basis rule.** k₁ = the strongest peak among those within 3 % of the smallest-|k| peak. k₂ = the strongest peak satisfying both:
   - |k₂|/|k₁| ∈ [0.99, 1.01] (square lattice);
   - ∠(k₁, k₂) = 90° ± 1.5°.
5. **Diagonal check.** A peak at k₁ + k₂ must exist at |k| = √2·|k₁| ± 2 % and 45° ± 1.5°. If the shortest pair is at 60°, the field is not the square lattice: G3 fails.
6. **Anti-harmonic check.** This is the playbook's "longest period whose family is present", in 2-D.
   - Evaluate SNR at k₁/2, k₂/2 and (k₁ ± k₂)/2.
   - If any has SNR ≥ 6, the basis was a harmonic: replace it by the halves and repeat steps 4-6.
7. Lattice angle θ = atan2 of k₁ (mod 90°). Record which basis vector is closest to the image x axis; it is the fast-axis vector k_x, the other is k_y.

### 3.3 L2 focus loop (focus frames, 512x384 native, period ≈ 15.7 px)

1. Per frame, P_d = summed power in the 3 × 3 bins around each of the four direction pairs ±(1,0), ±(0,1), ±(1,1), ±(1,−1).
   - Signal present if SNR(1,0) and SNR(0,1) are both ≥ 6.
2. Fit log P_x and log P_y against focus with a parabola, using only frames with signal. The vertices are f_x and f_y. Do the same for the diagonals, giving f_d1 and f_d2.
3. Set focus = mean of the four vertices, the circle of least confusion.
   - Record the astigmatic split Δ = max − min of the vertices.
   - Δ > 30 µm is logged [G threshold]. Act on it only if G5 later fails.
4. Each focus frame also runs 3.2 and 3.4.
   - The running period estimate is ladder rung 3: about 0.1 % precise at 15.7 px per period, available about 60 s into the run.
   - The angle θ is used in step 10.

### 3.4 Period estimate: two independent estimators per axis

**Estimator A: maximum-likelihood frequency.**
- F(k) = Σ_r w(r)·Ĩ(r)·exp(−2πi k·r′), evaluated directly on the windowed image.
- Starting at the FFT peak, maximise |F(k)|² over continuous 2-D k: 3 × 3 evaluations at 0.1-bin spacing, a quadratic surface fit, 2 iterations.
- a_A = 1/|k| in px.

**Estimator B: projection comb fit.**
1. For axis direction k̂, project every unmasked pixel onto u = r′·k̂, with bins of 0.25 px.
2. Smooth the profile with a Gaussian of σ = a/8.
3. Rows are extrema of the projected profile; use the polarity with the larger mean extremum amplitude.
4. Refine each row centre by a 3-point parabola on the smoothed profile.
5. Drop the first and last rows, which are partial.
6. Least-squares fit u_n = u₀ + n·a_B. Standard error SE_B comes from the fit residuals.
7. Angle tolerance: projection smear = L·δθ must stay < a/10 ≈ 3 px over L ≈ 1024 px, so δθ < 0.17°. The angle from estimator A is good to about 0.02°.

**Uniformity tiles.**
- Repeat estimator A on 12 tiles (4 × 3 of 256 × 256 px, about 8 periods each).
- Per tile, record the period, the angle and P(1,0)/P(2,0). The (2,0) term depends on pillar diameter, so it detects varying pillars, as on the lens.

Both estimators are threshold-free and sub-pixel. This is the playbook's "period estimator" specialised to 2-D.

### 3.5 Convert and combine

1. `pixel` comes from the readout, read one frame after the last mag change. Cross-check against `hfw`/1024 and 0.127/`mag`; log a mismatch above 0.1 %, and the readout wins.
2. Per frame (A, B) and per axis (x = fast, y = slow): a = a_A·pixel. a_B is kept for the cross-check (G8i).
3. Fast-axis value a_x = mean of frames A and B. The same for a_y.
4. **Answer.**
   - If |a_x − a_y|/a ≤ 0.5 % (tol/3): submit (a_x + a_y)/2.
   - Otherwise submit a_x (fast axis, least drift) and run repair R4 if time allows.
5. Units assert: 1e-8 < value < 1e-3 m. Submit value in metres, e.g. `4.597e-07`.

## 4. Error budget

| Source | Estimated size | Basis |
|---|---|---|
| Statistical, comb fit (32 rows, row-centre noise ≈ 0.3 px) | SE ≈ 0.3·√(12/32³)/31.4 ≈ 0.02 % | computed |
| Estimator bias, Hann window + continuous ML peak | ≤ 0.05 % | [F/G], checked offline on synthetic lattices |
| Pixel-scale calibration (readout vs world units) | ≤ 0.3 % | [G]. Fake within 0.03 % [F]; live values self-consistent across zooms and focus [P]; stage-shift test offline (section 6) |
| Focus-dependent magnification | ≤ 0.1 % | [G]; previous lattice values agreed across focus settings [P] |
| Slow-axis drift / charging slide during a frame | ≤ 0.13 % on y (1 px per 768 rows); x ≈ 0 | G6 shift < 1 px; 1.5 kV flat [P] |
| Residual tilt ≤ 0.02 rad, after correction | ≤ 0.02 % | geometry |
| Angle / skew error ≤ 0.05° | ≈ 1e-6 | geometry |
| **RSS of continuous terms** | **≈ 0.35 %** | vs tol 1.5 %, tol/4 = 0.375 % |
| Tilt not zeroed (start 0.452 rad) | −10 % on y | gross: G2 must catch it |
| Diagonal picked | −29 % | gross: 3.2 diagonal check, G3b |
| Harmonic picked | −50 % | gross: 3.2 anti-harmonic check, G9 |
| Wrong field (lens, cross, edge of square) | unknown | gross: G3a, G3b uniformity tiles |

The continuous budget is dominated by the unverified pixel scale. The expected q is about 0.88-0.95 if q is linear in error [G].

## 5. Submit gates and fallbacks

| Gate | Pass condition (this challenge) | On fail |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | 2nd round; if gun < 50 % after 2 rounds, continue with dwell ×4 on focus frames |
| G2 geometry | readouts after one frame: \|tilt\| ≤ 0.02 rad, rot and srot within 0.02 rad of intended | re-set (1 write) and re-read; never measure the y axis with tilt uncorrected |
| G3a identity, 120 µm | square side 45-75 µm, fill ≥ 0.85, aspect 0.9-1.1, beside a disc ≥ 250 µm diameter; S_m frame ≥ 5 µm inside every edge | R1 |
| G3b identity, 15 µm | basis at 90° ± 1.5°, \|k₁\|/\|k₂\| = 1 ± 1 %, diagonal peak present; ≥ 11 of 12 tiles with period within 0.5 % of global, angle within 0.3°, P(1,0)/P(2,0) within ×2 of the median | R2 |
| G4 sampling | period ≥ 20 px (expect 31), ≥ 15 periods on each axis (expect 32 / 24) | if the period is < 20 px, re-zoom to hfw = 30·a (1 write) |
| G5 sharpness | SNR of the (1,0) and (0,1) peaks ≥ 30 in the measurement frame | R3 |
| G6 stability | saturation < 1 %; `charging` readout off; mean brightness change A→B < 5 %; phase-correlation shift A→B < 1 px; a(A) vs a(B) within 0.2 % | dwell 6e-7, move to fresh S_m2 (1 write), repeat once |
| G7 precision | SE_B ≤ 0.2 % on the axis submitted | treat as G5 |
| G8 cross-check | (i) a_A vs a_B within 0.2 % on each axis; (ii) a_x vs a_y within 0.5 % | (i) treat as G3b; (ii) R4 |
| G9 plausibility | 0.135-1.4 µm; outside 0.40-0.53 µm only flags | re-run 3.2 with the anti-harmonic rule forced; if still outside, keep the value (scored seed may differ) |

**Repairs.** At most 2 repairs, and only while t < 150 s (soft deadline).

- **R1, no square at 120 µm.**
  1. Zoom out to 300 µm and re-recognise.
  2. Then switch to the other detector (BSE, still 1.5 kV).
  3. Then go to the best-scoring square candidate and mark low confidence.
- **R2, field not uniform.**
  1. Move to S_m3 (1 write) and repeat step 11.
  2. If it fails again, verify the position at hfw 30 µm (1 write, frame free).
- **R3, weak peaks.**
  1. If Δ > 30 µm or one direction pair is weak, run a stig probe at S_f: stigX then stigY at {−0.15, 0, +0.15} relative to the current value. Use the parabola on log P for the weak direction; skip a knob with a flat response. Then refocus with 2 frames (4-6 writes, about 12 s).
  2. If the peaks are still weak, measure at hfw 20 µm on a fresh site.
- **R4, x and y disagree.**
  1. On S_m2, set srot += 90° (1 write) and acquire 2 frames. The other lattice axis is now on the fast scan.
  2. If the two fast-axis values agree within 0.5 %, the slow axis was distorted: submit their mean.
  3. If they do not agree, submit the original a_x.

**Always submit.** Gates decide only which estimate to send, by this ladder:
1. Gated value from 3.5.
2. Ungated measurement-frame value (fast axis).
3. Running value from the L2 focus frames.
4. Sandbox prior 0.459 µm (note: about 2 % from both known seeds, so a near-certain miss; last resort only).

At the hard deadline of 420 s, submit the best available rung immediately.

## 6. Offline validation

**Synthetic, no instrument.**
- Lattices of discs with periods 0.40-0.53 µm, rotated 0-45°, with:
  - Gaussian blur up to σ = a/2, elliptical blur (astigmatism), shot noise at dwell 6e-7;
  - a slow-axis drift of 0-2 px per frame, a brightness ramp, saturation patches.
- Adversarial cases:
  - weak fundamental with a strong 2nd harmonic;
  - diagonal-dominant spectra;
  - half lattice / half chirped-diameter "lens" frames;
  - a cross-shaped mark in view;
  - a hexagonal lattice.
- **Pass:** period within 0.05 % in focus, within 0.1 % at σ = a/3. Every harmonic and diagonal case is rejected or corrected. Every lens, cross and hex frame fails G3b. y-squash correction exact to 0.01 % for t ≤ 0.6 rad.

**Sandbox replay corpus.**
- From `apply_challenge_start(inst, "um-lens-period")` on dev seeds 1, 2, 3, 4, 6, 7, with every frame and readout saved.
- Seeds 5 and 10 are not touched until the final check.

**References.** None is ground truth.
1. Autos-based value: autoFocus + autoStig at a fresh site, then our estimator at hfw 15, 30 and 60 µm and at srot 0 / 90°.
2. **Stage-shift scale test.** At hfw 15 µm, centre the lattice corner (non-periodic, so there is no phase ambiguity). Move the stage by 5.000 µm in x and in y. Measure the image shift by phase correlation on the corner region. pixel_stage = 5 µm / shift.
   - Expect agreement with the `pixel` readout within 0.2 %. Stage units are the simulator's world units, the same units as the truth.
3. Self-consistency: the period at three mags and three focus offsets (±20 µm) agrees within 0.1 %.
4. Lessons values: seed 2 0.4491-0.4497 µm and seed 4 0.4684-0.4690 µm must be reproduced within 0.2 % [P].

**Fault injection** (fake and sandbox):
- one dropped request: timeout and retry must cost < 20 s;
- a stale first frame;
- start tilt left at 0.452: G2 must fire and the y-squash correction must be exact;
- L1 left 110 µm off: the L2 extension must recover.

**Go-live criterion.**
- 6 of 6 dev seeds within tol/4 (0.375 %) of the autos-based reference. This is stricter than the playbook's tol/2, because the method is cheap and Tier A.
- All gates pass on all 6.
- The stage-shift test agrees within 0.2 % on at least 3 seeds.
- t ≤ 120 s on at least 5 of 6, writes ≤ 70 on all.
- Then one untouched run on holdout seeds 5 and 10 with the same criterion.
- Then team agreement, the `--live --i-mean-it` flags and both prompts.
- **Second-operator hedge.** There is no edge-convention alternative to pre-register. A second run happens only after an offline diagnosis of a failed first run, which would most likely be a gross identity or harmonic error.

## 7. Open questions

All of these are [G] until a sandbox experiment settles them.

1. **Lattice orientation at rot = 0.** Is the lattice aligned with the stage axes? The design handles any angle, but the srot fold-in in step 10 must be checked for its sign convention.
2. **Pillar contrast at 1.5 kV ETD with dwell 1e-6 at 15 µm.** Do the (1,0) peaks reach SNR ≥ 30? Langa's runs used 1.5 kV but did not record dwell. The SAM log saw pillars "hard to see" at 2.5 kV in an 8 µm view.
3. **Burn at 1.5 kV.** Does it occur? It was seen at higher kV with autos [P]. Is the 120 µm L1 dose harmless to S_f and S_m?
4. **Focus search and blur model.**
   - Is `wd` a good centre for the L1 search? Only one data point, on asic [P].
   - Does blur ≈ 0.01 × defocus hold? It sets the ±50 µm L2 step and the signal window.
5. **Brightness/contrast.** What is their response (units per % mean level) after switching to ETD at 1.5 kV? This is needed for step 2.
6. **Write accounting.** Is a multi-control `set` one write in the ledger?
7. **Scale vs focus.** Does the `pixel` readout or the true scale change with `focus`? Is `mag` quantised? The readout is used, so this matters only for logging.
8. **Gun alignment and hv.** Does gun alignment done at 1.5 kV hold for the whole run? hv is never changed later, so this is low risk.
9. **Lens lattice period.** Does the lens share the test lattice's period? If so, a mis-sited frame on the lens might still give the right number. We still require G3a/G3b rather than rely on it.
10. **Organiser truth.** Is the truth the nominal design period, in the same world units as the stage? The stage-shift test assumes so.
11. **Linearity of q.** Is q linear between tol and exact? This affects only the expected-score estimate (about 700-780 points at 90-110 s).
