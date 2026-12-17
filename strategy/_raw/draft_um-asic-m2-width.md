# um-asic-m2-width: width of one M2 metal track (2nd step of the stepped passivation window), in metres

Evidence tags as in the playbook: **[P]** measured live in the previous sandbox logs, **[F]** fake instrument only, **[G]** guess, to be checked offline before the scored run.

This is the shared **band-N procedure** for `um-asic-m1-width`, `-m2-width`, `-m3-width` and `-m4-width`, written out for N = 2. The table in section 2 lists what changes for other values of N.

## 1. What is measured

**Measurand.** The lateral width of one metal track in the M2 step of the passivation window. It is the distance across the track, perpendicular to its length, between its two metal/dielectric boundaries as seen from above.

- At srot = 0 and rot = 0, M2 tracks run up and down [P]. The width is therefore a distance along image x.
- One number is reported: the median over all whole tracks in the measurement view.
- Unit: metres.

**Edge convention.**
- Default: E_out, the half-maximum on the outer flank of the bright edge rim (playbook 7.5) [G].
- If the track shows no rim (flush, material contrast only, or BSE), E_out, E_pk and E_in coincide with the half-maximum of the material step.
- E_out, E_pk, E_in and the model step position are all logged. The convention is fixed by the offline invariance test (section 6, test T3) before going live.
- Whether the tracks are raised or flush with the dielectric is unknown [G]. This matters because a rim-based convention changed MEMS widths by about 6 % [P], which is more than this 4 % tolerance.

**Expected range: 0.2 to 1.0 µm [G].**
- Basis: "at challenge zoom a track is a few pixels wide" [P].
- Challenge zoom is an 88-170 µm field, so 86-166 nm per pixel.
- "A few pixels" read as 2-6 px gives 0.17-1.0 µm.
- The brief's guess that the lower layers are the finest [G] places M2 nearer the low end.
- Track sizes differ between seeds and layers [P], so this range is a prior and is never used as an answer unless everything else fails.
- Plausibility window (G9): 0.06 to 3 µm. The track width must also be smaller than the track pitch.

**Tolerance.** 4 % relative, which is 8 nm at 0.2 µm, 20 nm at 0.5 µm and 40 nm at 1.0 µm. Design target: total error ≤ 1 % (tol/4).

**Geometry prior [P].**
- The window is a staircase of five equal 48 µm steps: M1, M2, M3, M4, empty.
- It sat at the same place on 6 sandbox seeds. That position is used only as a sanity check, never as a coordinate.
- The M2 band is 48 µm wide. Its centre lies 72 µm right of the window's left edge.
- Its neighbours are M1 (tracks run sideways) on the left and M3 (tracks run sideways) on the right [P].

## 2. Instrument plan

**Band-N parameters** (shared procedure; only this table differs between N values):

| N | Track direction at srot 0 [P] | srot for focus and measurement | Identity signature, left / this / right | Band centre from window left edge |
|---|---|---|---|---|
| 1 | sideways | +π/2 (after the identity check) | outside window / H / V | 24 µm |
| **2** | **up-down** | **0 (no rotation)** | **H / V / H** | **72 µm** |
| 3 | sideways | +π/2 (after the identity check) | V / H / V | 120 µm |
| 4 | up-down | 0 | H / V / empty | 168 µm |

H means the tracks are horizontal and their image energy lies along ky. V means vertical tracks with energy along kx.

**What this means for N = 2:**
- No scan rotation is needed. "Left" stays left.
- The row-split sharpness S sees the tracks directly.
- The tilt squash (squash_y) never touches the measured x axis.

Common settings: hv 15 kV, ETD, spot unchanged (5), tilt 0, rot 0, srot 0. wd is never touched. `touchAlarm` is read after every stage move.

| # | Step | Field (hfw / mag / pixel) | res, dwell | Writes | Time |
|---|---|---|---|---|---|
| 0 | **Normalise.** Read the schema, vacuum, beam, wd, wdMin, frameTime. One set: tilt 0, rot 0, srot 0, bsX 0, bsY 0, hv 15000, detector etd, res 512x384, dwell 6e-7, mag 100. Set the HTTP timeout to about 10 s and retry reads and idempotent sets up to 3 times. | 1.27 mm / 100 / 1.24 µm | 512x384, 6e-7 | 1-3 | 5 s |
| 1 | **Column.** Gun parabola on log(transmission), 1-2 rounds. Aperture and stigmator centre by trilateration, waiting one frame before each meter read [P]. Gate G1. | as step 0 | as step 0 | 17-25 [P] | 20-30 s |
| 2 | **Map and recognise.** Two frames at stage (0, ±0.3 mm) [G]. Bond-pad recogniser (needed for step 3). Metal-window recogniser: cutoffs 35, 25, 15 % [P], thin outlines removed first [P]. Window width W must be 240 µm ± 5 %; step = W/5. If saturation > 1 % or the mean is outside 20-80 % of range, make one proportional brightness correction (0-1 write). | 1.27 mm | 512x384, 6e-7 | 2-3 | 8 s |
| 3 | **L1 coarse focus on the bond pad**, not on the band (see section 3, deviation 1). Move to the pad, 120 µm view. Centre the search on stage.wd [G]. 5 frames over ±300 µm, then 3 + 3; the vertex uses every reading [P]. Pad focus was within 17-21 µm of autoFocus [P]. | 120 µm / 1058 / 117 nm | 512x384, 6e-7 | 12-13 | 12 s |
| 4 | **Band approach and identity.** Move to window_left + 72 µm, vertically mid-window. One frame. Run the orientation-signature test, find the band boundaries, estimate pitch p0 and width w0. Re-centre the band in x to ±1 µm. Measure the band's vertical extent H_band. | 120 µm / 1058 / 117 nm | 1024x768, 1e-6 (≈0.8 s) | 3 | 5 s |
| 5 | **Sacrificial site S**, at band centre x and y0 + 20 µm (or +0.3·H_band if H_band < 80 µm). Mid focus L1.5: 5 frames over ±60 µm (30 µm steps), then 3 frames at ±10 µm; add 2 frames if the vertex is at the end of the sweep. Then stigmator: stigX and stigY at ±0.15 around current, parabola on 1/S, skip a knob with a flat response, set best, 2 refocus frames. Brightness check (0-1 write). | 30 µm / 4233 / 29.3 nm | 512x384, 6e-7 | 15-18 | 13 s |
| 6 | **L2 fine focus at measurement hfw** (rule below), still at S. 4 frames at Δf = −8, −3, +3, +8 µm around L1.5. Fit σ² from the edge estimator to a parabola; set the vertex. One check frame: σ and S for gate G5. | hfw_meas | 512x384, 6e-7 | 6 | 6 s |
| 7 | **Measurement site M**, at band centre x and y0 − 20 µm, never imaged at fine zoom. Move plus res 1024x768, dwell 2e-6. **Two ETD frames** (independent, not averaged). Then **one BSE frame** (detector bse, 1 write) for polarity and the cross-check. | hfw_meas | 1024x768, 2e-6 (≈1.6 s) | 3 | 8 s |
| 8 | Compute, gates, **submit** (orchestrator only). | | | 1 | 1 s |
| | **Nominal total** | | | **≈ 62-80** | **≈ 80-95 s** |

**Choosing hfw_meas.** Let m = min(w0, p0 − w0), the smaller of track and space, so the rule does not depend on polarity.

1. hfw_meas = clamp(1024·m / 40, 8 µm, 36 µm), aiming for 40 px on the smaller feature.
2. If that leaves m below 20 px (m < 156 nm), set hfw_meas = max(1024·m / 20, 5 µm).
3. Also clamp to the schema's maximum mag.
4. The 36 µm ceiling keeps the frame 6 µm inside the step boundaries at ±24 µm, which are parallel vertical edges and must not enter the profile.

| w0 (p0 = 2·w0) | hfw_meas | mag | pixel | w in px | Tracks in view |
|---|---|---|---|---|---|
| 1.0 µm | 25.6 µm | 4960 | 25 nm | 40 | 12 |
| 0.5 µm | 12.8 µm | 9920 | 12.5 nm | 40 | 12 |
| 0.3 µm | 8.0 µm | 15900 | 7.8 nm | 38 | 13 |
| 0.2 µm | 8.0 µm | 15900 | 7.8 nm | 26 | 20 |
| 0.12 µm | 6.1 µm | 20700 | 6.0 nm | 20 | 25 |

**If p0 is not resolved at 117 nm** (no spectral peak with SNR ≥ 5 in band 2):
- Take one 1024x768 frame at the 30 µm site S in step 5. Measure p0 and w0 there (29 nm pixel resolves p ≥ 0.12 µm).
- That frame also replaces the identity check from step 4 (section 5, G3).

**Time and writes.**
- Nominal ≈ 90 s and ≈ 75 writes. Realistic with server latency: 110-150 s [G]. The lessons: align + locate took 47-98 s [P].
- Tier B: target submit ≤ 120 s; soft deadline 200 s (stop repairing); hard deadline 420 s (submit best estimate); absolute 540 s.
- Optional repairs stop at 130 writes; never exceed 175 before submit.
- Repairs: at most 2, each costing at most 15 s and 10 writes.

**Dose rule.**
- Every focus and stigmator frame is taken at S. The two ETD frames and the BSE frame are taken at M, which is 40 µm away along the same tracks.
- Frame dose per area scales as 1/hfw². The 30 µm mid frames therefore deposit about 1/9 of the per-area dose of a 10 µm frame.
- Dose behaviour on asic at 15 kV is untested; MEMS fingers grew at 15 kV [P]. Hence the measurement is limited to 2 frames on a fresh site.

## 3. Measurement algorithm

**Deviations from the playbook, and why**

1. **L1 coarse focus runs on the bond pad, not on the band.**
   - Coarse focus on the M2 band ended 180-780 µm from autoFocus [P]. On the pad it ended 17-21 µm away on asic seed 2 [P].
   - The cause on M2 is unknown. Aliasing of fine tracks at 117 nm is one possible explanation [G].
   - At tilt 0 on a flat chip, focus transfers between pad and window to well within the L1.5 search span [G, tested in T5].
   - Fallback when no pad is recognised: S restricted to a ±20 px strip around the M1/M2 step boundary at −24 µm, after 2× decimation.
2. **Minimum width is 20 px, not the playbook's 40 px**, when 40 px would need hfw < 8 µm.
   - The track is fitted with a full model (rectangle convolved with a Gaussian, plus a rim), which is unbiased for w/σ ≥ 3.
   - The width runs along x, perpendicular to tracks averaged over about 730 rows. Random edge error is about 0.05-0.1 px per edge [G]. At 20 px that is 0.35-0.7 % per track, and the median over ≥ 6 tracks brings it to about 0.3 %. This is well under tol/4 = 1 %.
   - Pushing to 40 px at w = 0.2 µm needs a 5 nm pixel and about 0.5 µm depth of field. That risks a blurred frame, and a blurred frame is the larger error.
   - Hard floor: 12 px, with low confidence below 20 px.
3. **An extra BSE frame at M** (1 write, about 2.5 s, about 0.5 % of score).
   - The track/space polarity in ETD at 15 kV is unknown [G]. A polarity error gives an error of |p − 2w|/w, which fails the tolerance unless the duty is within 2 % of 0.5.
   - BSE is material contrast. Metal brighter than oxide is the physics expectation [G].
4. **Field ceiling 36 µm** keeps the parallel step boundaries out of the profile.
5. **Mid-focus step L1.5 at 30 µm.** This is the playbook's "3-4× hfw" intermediate step, made mandatory. Even the pad L1 residual (≥ 20 µm) blurs a 10 µm view by about 0.2 µm, which is more than the tracks.

Everything else follows the playbook's OPM (oriented-profile metrology).

**Identity: band-2 check (step 4, 120 µm frame, 117 nm pixel)**

1. Split the frame into vertical strips 34 px (4 µm) wide, overlapping by half.
2. Per strip: compute the 2-D FFT of the Hann-windowed strip. Drop |k| < 1/(8 µm) and above 0.45 cycles/px.
   - Ex = energy in the ±20° sector about kx; Ey = the same about ky.
   - O = (Ex − Ey)/(Ex + Ey).
3. Smooth O(x) over 3 strips. Band boundaries are the zero crossings.
4. Pass condition:
   - The centre segment has O ≥ +0.3.
   - Both neighbours have O ≤ −0.3. Relative contrast O_centre − O_neighbour ≥ 0.4 is accepted if buried M1 shows through at 15 kV [G].
   - The centre segment width is 48 ± 4 µm.
   - The map index agrees: centre ≈ window_left + 1.5·step, within ±6 µm.
5. The signature H / V / H belongs only to band 2; band 4 shows H / V / empty. A one-band slip therefore fails visibly.

**Profile (per frame, native 1024x768)**

1. Convert to float. Keep rows 16-751.
2. Estimate the track angle θ:
   - Shear each row by tan(θ)·(row − 384) px using linear interpolation.
   - Average the rows into a profile and maximise its variance over θ ∈ [−3°, +3°] in 0.25° steps.
   - Refine with a parabola to 0.02°.
3. Final profile P(x): the sheared row mean. Also keep 8 row-block profiles (about 92 rows each) for the error estimate and drift checks.
4. Use only the central 80 % of columns (x = 102 to 921). This guards against scan non-linearity at the frame edges [G].

**Period**

1. FFT of P with a Hann window, zero-padded 8×.
2. Anti-harmonic rule: take the longest candidate period whose harmonics 2 and 3 are present. This stops the ETD double rim from reporting p/2.
3. Refine by autocorrelation with a parabolic peak. Then do a least-squares comb fit x_k = x0 + k·p on the track centres.
4. p is a by-product, used for the gates.

**Edges and per-track model**

1. Smooth the derivative with a derivative-of-Gaussian, σ_d = max(1 px, 0.08·p_px).
2. Find alternating rising and falling extrema at least 0.15·p apart. Pair them into intervals.
3. **Polarity.** The track is the interval type that is brighter in the BSE frame.
   - Register BSE to ETD by profile cross-correlation, because a detector switch may shift the image [G].
   - The BSE plateau contrast between the two interval types must be ≥ 5 %.
   - The ETD-only rule found in test T4 is a provisional decision, and the fallback if the BSE contrast is below 5 %.
4. **Per-track fit.** Window = [xL − 0.4·space, xR + 0.4·space]. Model:
   I(x) = B + A·[Φ((x − xL)/σ) − Φ((x − xR)/σ)] + R·[G(x − xL; s) + G(x − xR; s)]
   - Φ is the normal CDF; G is a Gaussian rim term.
   - Keep the R term only if it lowers AIC by ≥ 10.
   - Fit by Levenberg-Marquardt on the raw profile.
5. From the fitted, noise-free curve compute E_out, E_pk, E_in on both sides, plus the step positions xL and xR. Also record σ.

**Number**

1. Per frame: w_px = median over whole tracks of (right edge − left edge), using the convention chosen offline.
2. Discard a track whose width is outside median ± 25 %. Fail the merged-track gate if more than 20 % of tracks are discarded.
3. Per-frame standard error = 1.4826·MAD/√n over tracks. Cross-check with the spread across the 8 row-block profiles.
4. Final width_px = mean of the two ETD frames, if they agree (G6).
5. Convert: width_m = width_px · pixel · cos θ.
   - `pixel` is the readout taken one frame after the last mag change. Cross-check it against hfw/1024 and 0.127/mag; if they differ by more than 0.1 %, log it and use the readout.
   - cos θ corrects a track skew of θ from vertical.
   - No tilt correction is needed: tilt = 0 is verified in G2, and tilt only squashes y anyway [P, view rule].
   - Square pixels are assumed [G, test T6].
6. Assert 6e-8 < width_m < 3e-6 and width_m < p_m before submitting.

## 4. Error budget

Example: w = 0.5 µm at 12.5 nm/px (40 px); tolerance 20 nm = 1.6 px.

| Source | Estimate | Control |
|---|---|---|
| Pixel scale (readout vs. true) | 0.1-0.3 % [G] | stage-shift test T6 |
| Random edge fit, median of ≥ 6 tracks, 2 frames | 0.2-0.4 % [G] | G7 |
| Blur bias of the model-fit width (σ ≤ w/4) | < 0.3 % [G] | G5 |
| Blur dependence of E_out (rim flank moves with σ) | ≤ 1 % at σ ≤ 3 px [G] | G5, T3 |
| Residual skew after shear | < 0.01 % | angle fit |
| Scan non-linearity (central 80 %) | ≤ 0.5 % [G] | T6 |
| Dose growth over 2 fresh-site frames | 0-1 % [G]; MEMS reached +15 % after many frames at 15 kV [P] | fresh site, G6 |
| Charging | none seen on asic [P] → < 0.2 % | G6 |
| Pixel anisotropy | ≤ 0.3 % [G] | T6 |
| **Root-sum-square of the controllable terms** | **≈ 1.0-1.5 %** | target tol/4 = 1 %, limit 4 % |
| Edge convention (E_out vs step vs E_pk) | 0-6 %; about 6 % on MEMS [P, analogous] | T3, the dominant open risk |
| Polarity wrong | catastrophic: \|p − 2w\|/w | BSE polarity gate |
| Band slip (M1 or M3 measured) | catastrophic; widths differ by layer [P] | signature gate G3 |
| Merged or unresolved tracks | catastrophic: +52 % seen [F] | G4 and merged-track gate |
| True track-to-track variation | unknown | median, CV gate |

At 20 px (0.2 µm tracks at 8 µm hfw is 26 px), the random term roughly doubles to about 0.8 %. That is still inside tol/4, which is the basis for deviation 2.

## 5. Submit gates and fallbacks

| Gate | Pass condition (N = 2) | If it fails (before the 200 s soft deadline, ≤ 2 repairs) |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | 2nd round. If the gun is still < 50 %, continue with dwell ×4 |
| G2 geometry | tilt, rot, srot readouts (read after one frame) within 0.02 rad of 0 | re-set once (1 write) |
| G3 identity | signature H / V / H as in section 3; band width 48 ± 4 µm; map index 2 | move ±48 µm to the neighbour whose signature matches. If unresolved at 117 nm: take 40 µm views (39 nm pixel) at offsets −48, 0, +48 µm (3 writes). If still ambiguous: map index (window_left + 1.5·step), low confidence |
| G4 sampling | min(w, p − w) ≥ 20 px (12-20 px accepted with a flag); ≥ 6 whole tracks in the central 80 %; p ≥ 8 px | hfw × 0.6, repeat L2 (5 writes) on a fresh part of S |
| Merged-track check | width CV ≤ 8 %; ≤ 20 % of tracks discarded; track count = span/p ± 1; 0.1 ≤ w/p ≤ 0.9; FFT period equals the median centre spacing within 2 % | if widths cluster near p or near 2× median: polarity flip suspected, so check BSE. Otherwise under-resolved: hfw × 0.6 and re-measure |
| Polarity | BSE plateau contrast ≥ 5 %; ETD provisional rule agrees | ETD and BSE disagree: use BSE [G], lower confidence. Polarity is irrelevant if \|w − (p − w)\|/w < 2 % |
| G5 sharpness | fitted σ ≤ w/4 and σ ≤ 3 px; S significance ≥ 10 | one more L2 with half the span (4 writes). Still failing: stigmator probe at hfw_meas (4 writes) |
| G6 stability | saturation < 1 %; brightness change < 5 %; image shift < 1 px; the two frame widths agree within 1 % | move to fresh site M′ = M − (hfw + 2 µm) in y, take 1 frame. A monotone trend across frames: use the first frame at each fresh site |
| G7 precision | standard error ≤ 1 % | add 1 frame at a fresh site |
| G8 cross-check | model-fit step width vs per-edge half-max median within 1.3 % (when σ ≤ w/6); comb-fit period vs FFT period within 0.5 %; BSE vs ETD width within 1.3 % for the chosen convention | no repair: log the disagreement and lower confidence |
| G9 plausibility | 0.06 µm ≤ w ≤ 3 µm and w < p | a value outside this means a harmonic or unit slip: recompute from the next period candidate |

**Submit policy.**
- All gates pass: submit immediately.
- Otherwise, at the soft deadline, or after 2 repairs, or after 130 writes, submit from this ladder:
  1. Gated fine value.
  2. Ungated fine model-fit value.
  3. Width from the 30 µm frame at S, if ≥ 8 px there.
  4. Width from the 120 µm frame, if p0 was resolved.
  5. 0.5 × p0, if only the period is known.
  6. 0.5 µm (prior median; almost certainly wrong, but costs nothing).
- Always submit a value. A wrong answer and no answer both score 0.
- Never auto-retry `submit`: on a timeout, read the run status first.

## 6. Offline validation

There is no ground truth for track widths: Varrun's asic geometry labels whole bands, not tracks [P]. All tests use sandbox replays of `apply_challenge_start(inst, "um-asic-m2-width")` on dev seeds 1, 2, 3, 4, 6, 7, saving every frame and readout. The fake instrument is not used for widths [F].

| Test | What | Pass |
|---|---|---|
| T1 identity | Signature on 6 seeds from the start state. Also centre deliberately on bands 1, 3, 4 and check the gate rejects them | 6/6 correct; 0 false accepts |
| T2 reference | After the sandbox autoFocus and autoStig, measure w at 3 magnifications (w = 20, 30, 50 px) on fresh sites | spread of the chosen convention ≤ 1 % |
| T3 convention | kV and detector invariance: 2.5, 5, 8, 15 kV ETD and 5, 15 kV BSE on the same tracks. Also two magnifications (rim width in µm vs px). Optional: rot = π/2 so tracks are horizontal, tilt 0.3 rad; the top width should scale as cos(tilt) | the convention whose value varies ≤ 1.5 % is adopted; if none does, report the conflict to the team before going live |
| T4 polarity and contrast | ETD 15 kV vs BSE: which interval is metal; does buried M1 show through; does the detector switch shift the image | a polarity rule that holds on 6/6 seeds |
| T5 focus | Pad L1 vs autoFocus at the band; residual after L1.5 and after L2; width vs Δf of ±2 µm | L1 within 60 µm; L2 within 1 µm; width change ≤ 1 % inside L2 accuracy |
| T6 scale | 20 µm stage-shift cross-correlation; isotropy (srot 0 / 90° on the pad); non-linearity across columns | pixel readout correct within 0.3 %; anisotropy ≤ 0.3 % |
| T7 dose | 10 frames at hfw_meas on one spot, 15 kV ETD | width drift ≤ 0.5 % over the first 2 frames |
| T8 A/B detector | Full pipeline at 15 kV ETD vs 5 kV BSE | keep 15 kV ETD unless 5 kV BSE wins on G5 and T3 with equal time |
| T9 dry runs | Full state machine from the start state, timed, with write counts | ≤ 150 s, ≤ 100 writes, all gates pass |

**Go-live gate.**
- 6/6 dev seeds within 2 % (tol/2) of the T2 reference with the adopted convention.
- All gates pass and T9 is met.
- Then one untouched check on holdout seeds 5 and 10.
- No parameter is changed after the holdout check.
- Scored runs need team agreement, `--live --i-mean-it` and both prompts.

## 7. Open questions

- **Edge convention** of the organisers: E_out, step centre or E_pk (T3). Are tracks raised or flush?
- **Actual M2 width and pitch** on dev seeds. If w < 0.12 µm, is the schema's maximum mag high enough for 20 px?
- **Polarity** of metal in 15 kV ETD, and whether buried M1 shows through the M2 band (T4).
- **Why L1 on M2 ended 180-780 µm from autoFocus** [P]. Does focus transfer from pad to window within 60 µm (T5)?
- **Window height H_band.** Is there room for sites S and M 40 µm apart along the tracks? Do tracks run the full height?
- **Dose growth** at 15 kV on asic (T7).
- **Image shift after an hv change** on asic (seen up to 3 µm on photonic [P]) and after a detector switch.
- **Write accounting.** Is a multi-control set one write? Is `fastMove` available?
- **A 15 kV map at mag 100** has never been run live [G]. Do the recognisers still find the pad and window?
- **Spot size.** Would spot 3 lower σ by ≥ 20 % without shifting the image [G]?
- **Linearity of q** between exact and tolerance [G], which affects how much a further 0.5 % of accuracy is worth against time.
