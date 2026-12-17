# um-asic-m4-width: width of one M4 metal track in band 4 of the stepped passivation window (metres, 2 % tolerance)

Evidence tags follow the playbook. **[P]** means measured live in the previous sandbox logs. **[F]** means seen only on the fake instrument. **[G]** means a guess that must be checked offline.

This document is the shared **band-N procedure** for all four track challenges, written with N = 4. Section 2.0 lists the only parameters that change between M1, M2, M3 and M4.

## 1. What is measured

**Measurand.** The lateral width of one metal track in the M4 step of the stepped passivation window.
- Width is the distance between the two metal/dielectric boundaries of a track. It is taken perpendicular to the track's long axis, at the top surface as seen from above at tilt 0.
- At zero stage and scan rotation, M4 tracks run up and down the image [P]. Their width therefore lies along image x, the fast scan axis, with no scan rotation needed.
- Report one number in metres: the median width over all complete tracks in view, using the edge convention chosen offline (section 3, step 8).

**Which band.** The window is a staircase of five equal 48 µm steps: M1, M2, M3, M4, empty. It sits at world x = 300-540 µm on all six sandbox seeds [P, SAM log 20].
- M4 is therefore the world strip x = 444-492 µm. This is a validation label only; the scored layout is never assumed.
- Live, M4 is identified as the **track-bearing step adjacent to the empty step**. That rule does not depend on how the view is oriented (section 3, step 2).

**Edge convention: the main open risk.**
- At 15 kV ETD a raised metal edge shows a bright rim. Three positions are recorded per edge: E_out, E_pk and E_in (playbook 7.5).
- With BSE there is no rim and a single 50 % point E50 is recorded.
- Provisional submitted convention: ETD E_out on the metal stripe. This is the playbook default [G]. It reproduced the autos-based values within 0.3-0.9 % on MEMS [P], but no M4 data exist.
- The final choice comes from the invariance test in section 6, T3.
- All four widths (w_out, w_pk, w_in, w50) are logged on every run, so a second operator can switch convention without new code.

**Expected range [G].** M4 tracks have never been measured; the live run ended before the M2-M4 close-ups [P].
- Indirect evidence: at challenge zoom (86-166 nm pixels) a track is "a few pixels wide, finer than SAM's quarter-resolution mask" [P, SAM log 20]. That suggests sub-micrometre tracks.
- Track size differs by seed and by layer [P]. In real processes the top metal is usually the widest [G].
- Design range: **0.3-1.5 µm**. Plausibility gate: 0.1-5 µm.
- A sandbox prior is to be measured on dev seeds 1-4, 6, 7 (section 6, T0) before going live.

**Tolerance in metres.** 0.02·w. That is 6 nm at w = 0.3 µm, 10 nm at 0.5 µm, 20 nm at 1 µm and 30 nm at 1.5 µm. The design target for total error is tol/4 = 0.5 %, i.e. 2.5-7.5 nm.

## 2. Instrument plan

### 2.0 Band-N parameters (the only things that differ between the four track challenges)

| N | Layer | Tol. | Tracks at srot 0 [P] | Measurement srot | Identify as |
|---|---|---|---|---|---|
| 1 | M1 | 4 % | horizontal | +π/2 after centring | 4th step from the empty one (outer end of the window) |
| 2 | M2 | 4 % | vertical | 0 | 3rd step from the empty one |
| 3 | M3 | 2.5 % | horizontal | +π/2 after centring | 2nd step from the empty one |
| **4** | **M4** | **2 %** | **vertical** | **0** | **adjacent to the empty step** |

Rules shared by all four:
- Band identification and every stage move are planned at srot = 0.
- Only N = 1 and 3 rotate the scan, and only after the final centring. Their stage moves after that point use the rotated pixel→stage matrix.
- **For M4 the scan never leaves srot = 0**, which makes it the simplest of the four.

### 2.1 Step table

The canonical state is 15 kV, ETD, spot 5 (unchanged from start), tilt 0, rot 0, srot 0 and beam shift 0.

Time per write plus fresh frame at 512x384 is assumed to be about 1.2 s [G]. The real figure comes from replay timing.

| # | Step | Settings | Writes | Time |
|---|---|---|---|---|
| 0 | Normalise | Read schema, `vacuum`, `beam`, `wd`, `wdMin`, `touchAlarm`, `frameTime`. One set: `tilt=0, rot=0, srot=0, bsX=bsY=0, hv=15000, detector=etd, res=512x384, dwell=6e-7, mag=100`. `wd` untouched. Tilt only decreases (0.471 → 0); read `touchAlarm`. | 1-3 (up to 9 if each control is a write [G]) | 5 s |
| 1 | Column align | Gun (log-parabola per knob, up to 2 rounds; start is 4 %), then aperture, then stig centre (trilateration, one-frame wait before each panel read [P]). Gate G1. | ≤ 25 | 25 s |
| 2 | Map | 2 frames at mag 100 (hfw 1.27 mm, 1.24 µm/px displayed, 2.48 µm native at 512x384), stage (0, +0.3 mm) and (0, −0.3 mm) [G]. Window recogniser (section 3, step 1). One step = 19 native px. | 2 | 6 s |
| 3 | Approach | Move to the map estimate of the M4 centre; mag 1058 (hfw 120 µm, 117 nm/px); one levels set (contrast/brightness so that the 1st-99th percentiles fall in 10-90 % of range; offline linear model, [G]). | 3 | 5 s |
| 4 | L1 coarse focus | Target: the **vertical step boundaries** of M4 at the 120 µm view, which are coarse edges. Do not focus on tracks: they alias at 117 nm px, the likely reason M2/M3 focus was 180-780 µm off [P/G]. Centre on `stage.wd` [G], 5 frames over ±300 µm, then 3 + 3, vertex from all readings [P]. | 11 | 15 s |
| 5 | Re-centre at 120 µm | Fit both M4 step boundaries (expect 48 ± 4 µm apart, about 410 px). Move so the band centre is at u = 512 within 2 µm. The 120 µm view also shows about 36 µm of M3 and of the empty step. | 1 | 3 s |
| 6 | Identity frames | mag 4233 (hfw 30 µm, 29.3 nm/px), res stays 512x384. Frame B_R centred on the M4/empty boundary; frame B_L centred on the M3/M4 boundary. Gives the coarse w0 and p0 from the M4 halves (15 µm each), polarity, and band identity. | 3 (2 moves + 1 levels) | 7 s |
| 7 | Sacrificial site F, L2a | Move to (x_M4c, y_c + Δy). Δy = max(hfw_m + 5 µm, 15 µm), limited so the view stays 5 µm inside the window height measured on the map. hfw 30 µm, S sweep on resolved tracks: 5 frames ±100 µm, then 3 frames, vertex. | 9 | 12 s |
| 8 | Fine focus and stig, L2b | mag = 0.127/hfw_m (rule in step 9 of section 3). Stig: `stigX` and `stigY` at ±0.15, σ² parabola, skip a knob whose response is flat, set (5 writes). Blur parabola on edge σ²: 3 frames at ±8 µm around the vertex, set (4 writes). | 10 | 15 s |
| 9 | Measure at fresh site M | Move to (x_M4c, y_c − Δy); `res=1024x768, dwell=2e-6` (frame about 1.6 s). Frames F1 and F2 (ETD, free). Then `detector=bse`, levels, `dwell=4e-6`, frame F3 (BSE, about 3.1 s). | 5 | 12 s |
| 10 | Compute and submit | Section 3; gates; submit. | 1 | 3 s |
| | **Total** | | **≈ 75** (cap 130 for repairs, never > 175) | **≈ 108 s** |

Budgets and deadlines:
- Tier B targets: submit by 120 s (decay 0.79), soft deadline 200 s, hard deadline 420 s, absolute deadline 540 s.
- Each of up to 2 repairs is capped at 30 s and 8 writes.
- Lessons for realism: align plus locate took 47-98 s live with server stalls [P]. Expect 110-150 s in practice.
- HTTP timeout 10 s, 3 retries on reads and idempotent sets (including `ReadTimeout`). Never auto-retry `submit`.

**Field of view and pixels across the feature** (hfw_m = clamp(18·w0, 4 µm, 30 µm)):

| w0 | hfw_m | mag | pixel | px per track | tracks in view if p = 2w |
|---|---|---|---|---|---|
| 0.3 µm | 5.4 µm | 23 500 | 5.3 nm | 57 | 9 |
| 0.5 µm | 9 µm | 14 100 | 8.8 nm | 57 | 9 |
| 1.0 µm | 18 µm | 7 060 | 17.6 nm | 57 | 9 |
| 1.5 µm | 27 µm | 4 700 | 26.4 nm | 57 | 9 |
| 2.5 µm | 30 µm (cap) | 4 233 | 29.3 nm | 85 | 6 |

Constraints on the field:
- If the track pitch is so large that fewer than 5 complete tracks fit, raise hfw_m until 5 fit, while keeping w ≥ 40 px.
- If both cannot hold, keep w ≥ 40 px and pool a second site.
- The 30 µm cap with ≤ 3 µm centring error keeps the view inside the 48 µm band (half-view plus error ≤ 18 µm < 24 µm). No band mixing.

### 2.2 Detector and kV decision

Decision: **15 kV for the whole run, with no hv change after Stage 0.** This avoids the image shift of up to 3 µm and the refocus that an hv change causes [P].
- ETD is used for map, focus and the primary measurement.
- BSE at the same 15 kV is used for one confirmation and polarity frame. A detector switch costs 1 write and is assumed not to shift the image [G]; this is checked by the F2/F3 registration.
- Evidence for this choice: 15 kV ETD is clear on the asic with no charging [P].

Switch the whole run to 5 kV BSE only if offline T2-T4 show one of the following:
- (a) The ETD/BSE polarity rule fails on any dev seed.
- (b) Every 15 kV convention differs from the invariant (geometric) value by more than tol/2. A plausible cause is 15 kV BSE edge broadening in Al [G].
- (c) Width grows by more than 0.3 % over the first two frames at 15 kV (dose growth was seen on MEMS at 15 kV [P], untested on the asic).

## 3. Measurement algorithm

**Deviations from the playbook**
- Two boundary identity frames (step 6), added because band misidentification is catastrophic. They cost about 3 s, which is 1.2 % of the score.
- L1 focus on step boundaries instead of the target feature.
- A two-level L2: 30 µm on tracks, then hfw_m on tracks.
- A same-kV BSE confirmation frame.
- No playbook rule fails here. Playbook section 10's "ETD default" is kept, and BSE is added at the same kV.

### 1. Window recogniser (map, srot 0)
1. Smooth with a Gaussian of σ = 2 native px.
2. Threshold at 35, 25 and 15 % of the background-to-brightest range, in that order [P]. The window sits at about 24 %.
3. Remove thin outlines (morphological opening with an 8 µm disk) before taking connected blocks [P].
4. Candidate: a block 200-280 µm wide whose column-mean profile shows 4 internal step edges (derivative peaks) with spacing 48 ± 4 µm.
5. Compute the band width only from columns that are more than 50 % inside the block. A lower cutoff caught the outline and shifted M4 by 14 µm [P].
6. Output the five step centres in stage metres: ΔstageX = −(u−512)·pixel.

### 2. Band identity (gate G3)
At the 120 µm view:
- Locate the two M4 step boundaries by fitting erf models to the column-mean profile.
- Classify the texture on each side: periodic or flat. Use the peak-to-median ratio of the 2-D power spectrum: periodic if > 8 [G].

At the 30 µm frames B_R and B_L, with tracks resolved:
- **B_R:** the half towards M4 must have a 1-D spectral peak with wavevector within ±10° of the x axis (vertical tracks). The other half must have no peak in any direction (empty).
- **B_L:** the M4 half has vertical tracks; the other half has horizontal tracks (M3, peak within ±10° of the y axis).

Pass rule:
- B_R pattern is required.
- Plus one of: the B_L pattern, or the empty step lying to the right at srot 0.

If the empty step appears on the left with G2 passing, trust the adjacency rule (M4 is always next to the empty step) and log `orientation_anomaly`.

### 3. Coarse estimate (from the M4 halves of B_R and B_L)
1. Decimate to native 512x384.
2. Compute the column profile and its autocorrelation, giving p0.
3. Take the half-maximum widths of the stripes, giving w0.
4. Polarity: see step 7.

### 4. Pre-processing of F1 and F2 (ETD, 1024x768 native)
- Convert to float64.
- Flag saturated pixels (≥ 65 000 or ≤ 50): G6 requires < 1 %.
- No global flattening. Plateau levels are fitted locally per edge.

### 5. Orientation and profile
1. Find the skew angle θ ∈ [−3°, 3°] in 0.05° steps that maximises the variance of the column-mean profile, after shearing each row y by −y·tanθ with linear interpolation.
2. Compute the profile P(x), a 1024-sample mean over the sheared rows.
3. Also compute four strip profiles of 192 rows each.
4. Register F2 to F1 by profile cross-correlation, using a parabolic peak.
   - If the shift is < 1 px, average the two registered profiles for the final estimate, and keep the per-frame results for G6.
5. Distances along x are multiplied by cos θ. This is < 0.04 % at 1.5°, applied anyway.

### 6. Period
1. Autocorrelation of P − mean gives candidate peaks.
2. Anti-harmonic rule: take the longest lag whose harmonic family is present (playbook 7.4).
3. Refine with a least-squares comb fit, x_k = x0 + k·p, over all rising edges and separately over all falling edges.
4. p = the mean of the two fits. They must agree within 0.2 %.
5. Gate: p ≥ 20 px and ≥ 5 periods.

### 7. Polarity: which stripes are metal
Two independent tests:
- **(a) BSE frame F3:** the metal stripe is brighter, since Al (Z = 13) is above SiO₂ (mean Z ≈ 10) [G]. Require a plateau difference ≥ 5σ_noise.
- **(b) Empty-step reference:** from frame B_R, the stripe type whose plateau mean is closer to the empty-step floor (normalised by the metal-space contrast, with a margin of 0.25) is the space [G]. The empty floor's material is unknown, which is why this test is secondary.

Decision:
- If (a) and (b) agree, the polarity is fixed.
- If they disagree, use whichever rule offline T2 validated on 6/6 seeds and flag G3 polarity as weak.
- Polarity matters because a polarity error reports the space width. That error is |1−2d|/d, which exceeds tolerance unless the duty d lies within 0.495-0.505.

### 8. Edges (sub-pixel)
1. Smooth with a derivative of Gaussian, σ_d = max(1 px, 0.03·w px).
2. Find extrema, alternating rising and falling, with amplitude > 5× the noise of the derivative.
3. Fit each edge over a window of ±(4σ + rim width), with `scipy.optimize.least_squares`:

   I(x) = L_a + (L_b − L_a)·Φ((x − x0)/σ) + A·exp(−(x − x_r)²/(2s²))

   Here A = 0 is allowed; for BSE it is forced to 0.
4. From the fitted model, by bisection:
   - E_pk = x_r.
   - E_out = the point on the dielectric side of the rim where I = (L_space + I_peak)/2.
   - E_in = the point on the metal side where I = (I_peak + L_metal)/2.
   - E50 = x0 when A = 0.
5. Record σ for G5 and for the blur parabola in L2b.
6. Reject edges whose residual RMS exceeds 3× the noise.

### 9. Widths
1. For each complete metal track (both edges inside the frame and more than 3σ from the frame border):
   - w_out = E_out(falling) − E_out(rising), and likewise w_pk, w_in.
   - From F3, w50.
2. Space s = next rising − this falling, used for the closure check.
3. Convert with pixel = the `pixel` readout taken one frame after the last mag change. Cross-check against hfw/1024 and 0.127/mag; a mismatch above 0.1 % is logged and the readout wins.
4. Tilt is 0, and the view rule squashes only y [P], so x widths need no tilt correction even if a small residual tilt remains.

### 10. Aggregation
1. Per track, take the median over the 4 strips × 2 frames, giving 8 estimates per track.
2. w = the median over tracks; SE = 1.4826·MAD(tracks)/√n.
3. **Unequal tracks.** If MAD/median > 1.5 %:
   - Cluster the widths into 1 or 2 groups (largest gap > 3·MAD).
   - Report the median of the larger group, i.e. the typical M4 track. Ties go to the group nearer the band centre.
   - Log both groups, and treat this as a G7 failure that triggers a second site [G: the brief implies uniform tracks].
4. Closure check: w + s̄ = p within 0.5 %.

### 11. Output
- value = w in metres, for example 6.12e-7.
- Assert 1e-8 < value < 1e-3 and 0.1 µm ≤ w ≤ 5 µm.

## 4. Error budget

Sizes are relative to w; the tolerance is 2 %.

| Source | Size | Basis | Control |
|---|---|---|---|
| Pixel scale (readout vs true) | ≤ 0.2 % | [G] | Offline stage-shift test T5 must show ≤ 0.3 % |
| Skew after correction | < 0.01 % | geometry | Angle to 0.05° |
| Edge noise, n ≥ 5 tracks, 768 rows × 2 frames | 0.1-0.3 % | [G], about 0.1 px per edge at 57 px | G7 SE ≤ 0.5 % |
| Residual defocus and astigmatism (σ ≤ w/10) | ≤ 0.3 % for E50; up to 1-2 % for rim conventions | [G] | G5, L2b blur parabola |
| Dose growth at 15 kV | unknown; MEMS grew 15 % over many frames at 15 kV [P] | [P/G] | Fresh site, 2 ETD frames; T4 must show ≤ 0.3 % |
| Drift and charging | < 0.1 %; no charging on asic [P] | [P] | G6 shift < 1 px |
| True track-to-track variation | unknown | — | Median; cluster rule |
| Edge convention (systematic) | 0-10 % between conventions (6 % on MEMS [P]) | [P] | Offline T3 must reduce the residual to ≤ 1 % |
| Band misidentification | catastrophic (layers differ in width [P]) | [P] | G3, two identity frames |
| Polarity inversion | catastrophic unless d ≈ 0.5 | geometry | Two polarity tests, G9 duty |

The random-like sources combine to about 0.4-0.6 % RSS, comfortably inside tol/4. The convention residual dominates: at 1 % the total is about 1.2 % (q ≈ 0.7 if q is linear [G]). The submit decision cannot fix this; only offline work (T3) can.

## 5. Submit gates and fallbacks

| Gate | Pass condition (this challenge) | Repair if failed (only before 200 s, ≤ 2 repairs) |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | 2nd round; below 50 % after 2 rounds → continue with 4× dwell |
| G2 geometry | tilt, rot, srot readouts within 0.02 rad of 0 (read after one frame) | Re-set once |
| G3 identity | Recogniser finds 5 steps at 48 ± 4 µm; B_R pattern plus (B_L pattern or empty step on the right); polarity tests agree | Widen to hfw 300 µm (mag 423) on the window, re-detect the steps (2 writes, 5 s); repeat B_R/B_L |
| G4 sampling | w ≥ 40 px (30-40 px allowed with a flag), p ≥ 20 px, ≥ 5 complete tracks | Recompute hfw_m from the measured w; 3-frame L2b; re-measure |
| G5 sharpness | fitted σ ≤ 0.1·w (px); S significance ≥ 10 | L2b again at ±4 µm plus one stig retry |
| G6 stability | saturation < 1 %; F1/F2 mean brightness change < 5 %; shift < 1 px; widths agree within 0.5 %; `charging` off | Levels set; or a new fresh site (move y, 1 frame) |
| G7 precision | SE ≤ 0.5 %; MAD/median ≤ 1.5 % | Second fresh site (Δy on the other side); pool tracks |
| G8 cross-check | Comb-fit p vs autocorrelation p within 0.2 %; closure w + s = p within 0.5 %; ETD width (chosen convention) vs BSE w50 within 0.67 % after the offline-measured offset | No re-measure; submit the chosen convention and flag |
| G9 plausibility | 0.1 µm ≤ w ≤ 5 µm; 0.15 ≤ w/p ≤ 0.85; inside the 0.3-3× sandbox M4 range (T0) | Check polarity (use s instead of w only if T2's rule says so) |

**Policy**
- If all gates pass, submit at once. Expected around 110 s.
- Otherwise repair the failing gate only.
- At 200 s, or after 2 repairs, or at 130 writes, submit the best value from this ladder:
  1. Gated fine value, chosen convention.
  2. Fine value with G3 passed but G5, G7 or G8 failed, same convention.
  3. Coarse w0 from the 30 µm identity frames, if w0 ≥ 15 px (29 nm px means w ≥ 0.44 µm). Use the E_out-equivalent offset from T3.
  4. Median of the sandbox M4 range from T0. This is almost certainly wrong, but it beats nothing.
- At 420 s submit whatever rung is available.
- Confidence = weighted fraction of gates passed (G3 counts ×3, G8 ×2, others ×1), calibrated on replays. It never blocks the submit.

**Team hedge.** Pre-register the alternative convention for a second operator. Use w_pk if the primary was w_out, or BSE w50, according to T3's runner-up. That operator runs only if the first reply was "value out of tolerance".

## 6. Offline validation

Corpus: sandbox replays of `apply_challenge_start(inst, "um-asic-m4-width")` on dev seeds 1, 2, 3, 4, 6, 7, with every frame and readout saved. Holdout seeds 5 and 10 are used once, at the end. The fake instrument is used for plumbing only [F: wrong sizes].

- **T0 Prior.** Autos-based measurement of M4 width and pitch on each dev seed: after the sandbox autoFocus and autoStig, on a fresh site at hfw_m, all four conventions. This gives the sandbox range for G9 and the reference values. It is not ground truth.
- **T1 Locate and identity.** The map recogniser and G3 on all 6 seeds at 15 kV ETD, plus 7.5 kV BSE (the start detector). Pass: 6/6 correct band (checked by eye from the alternation and the empty step), M4 centre within 3 µm of the SAM geometry label (world x 444-492 µm) after transforming with the measured view rule [P].
- **T2 Polarity.** On each seed at fixed contrast and brightness, BSE intensity of the pad (pure Al), field passivation, the empty step, and both stripe types, at 15 kV and at 5 kV. Pass: the BSE "brighter = metal" stripe matches the pad level on 6/6 seeds, and the empty-step rule agrees on 6/6. Otherwise the failing rule is demoted.
- **T3 Edge convention.** Same tracks imaged at 2.5, 8 and 15 kV ETD and at 5 and 15 kV BSE, each at hfw_m and 2·hfw_m. Choose the convention with the smallest spread across the set (geometric edge); a rim constant in px means blur. Optional: tilt 0.4 rad with rot = π/2 (width along y), where the top width should scale as cos(tilt). Pass: the chosen convention's spread ≤ 1 % on 6/6 seeds; record its offset to BSE w50 for G8.
- **T4 Dose.** 8 frames on one spot at 15 kV and hfw_m. Pass: width change ≤ 0.3 % over the first 2 frames. Otherwise switch to 5 kV BSE (section 2.2).
- **T5 Scale.** Stage-shift test of 10 µm at hfw 30 µm, cross-correlated (pixel within 0.3 %). Pitch at 30 µm vs hfw_m within 0.3 %. Check whether a detector switch shifts the image (< 0.5 px).
- **T6 Focus.** L1 + L2 focus vs autoFocus. Pass: width at our focus vs the autos width within 0.5 % on 6/6 seeds. Separately, confirm that the step boundaries give an S significance ≥ 10 at the 120 µm view.
- **T7 Estimator unit tests.** Synthetic erf and rim profiles with known edges, noise and blur. Pass: edge bias < 0.05 px, harmonic rule correct, polarity logic correct, cluster rule correct.
- **T8 End-to-end replays** with fault injection (frozen meters, 503, `ReadTimeout`, a failure every 7th call). Pass on 6/6 dev seeds:
  - within 1 % (tol/2) of the T0 reference, chosen convention;
  - all gates pass;
  - median time ≤ 120 s and maximum ≤ 200 s;
  - ≤ 90 writes;
  - zero touch alarms.

  Then one untouched run each on holdout seeds 5 and 10 with the same pass rule.
- **T9 Measure the time model.** Use replay timings to replace the 1.2 s per write+frame guess and re-check the step budget.

## 7. Open questions

1. **Edge convention** (E_out, E_pk, E_in or BSE E50): the dominant systematic error, settled only by T3.
2. **Polarity:** does BSE "brighter = metal" hold in this simulator, and is the empty-step floor a valid space reference? (T2)
3. **M4 width and pitch range:** never measured. This sets hfw_m and whether 15 kV BSE broadening matters. (T0)
4. **Is 15 kV BSE usable**, and does a detector switch shift the image? (T3, T5)
5. **Dose growth on the asic at 15 kV.** (T4)
6. **Window height:** whether there is room in y for separate sacrificial and measurement sites at hfw_m up to 30 µm. If not, use one site with ≤ 2 extra frames and flag.
7. **Tracks of unequal width** within the band (power lines, end tracks), and whether "an M4 track" then means the typical one.
8. **Do the step boundaries make a reliable L1 focus target,** and does L2 then land within about 5 µm (needed for σ ≤ w/10 at w = 0.5 µm)?
9. **Writes:** whether a multi-control set counts as one write (ledger check), and the true seconds per write+frame.
10. **Lowering tilt from 0.47 rad to 0:** does it ever raise `touchAlarm`?
11. **Is q linear between tolerance and exact?** This affects the tol/4 design target only.
