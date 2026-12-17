# um-mems-width: top-down width of one comb electrode finger, edge to edge across the finger, in metres

Evidence tags follow the playbook: **[P]** measured live in the previous sandbox logs, **[F]** fake instrument only, **[G]** guess to be checked offline.

## 1. What is measured

**Measurand.** The lateral width of one electrode finger on the MEMS comb.
- Measured perpendicular to the finger axis, top-down at stage tilt 0.
- Measured in the overlap zone, where moving and fixed fingers interleave.
- Taken at least 2 µm away from any finger tip or root.
- Reported in metres.

**Edge definition (primary).** Each finger edge shows as a thin bright line (rim) [P].
- The edge is the **outer flank** of that rim, E_out: the 50 % point between the gap floor and the rim peak, on the side facing the gap.
- Width = E_out(right) − E_out(left) for the same finger.
- Evidence: this rule reproduced the autos-based value within 0.3-0.9 % on seeds 2, 3 and 4 (3.107 vs 3.115-3.129, 4.306 vs 4.304-4.315, 3.441 vs 3.401-3.414 µm) [P].
- That is repeatability, not truth. The convention is **[G] until experiment E1 (section 6) settles it**.
- Using the line centre (E_pk) instead makes the width about 6 % smaller on seed 4 [P]. That is three tolerances, which makes the convention the dominant risk.
- **Physics behind the choice [G].** Under ETD imaging, the bright band of a raised edge comes from SE escape near the edge. Its inner flank moves inward as kV rises; the outer flank stays at the geometric edge. The lessons report "thin edges at low voltage" [P], which is consistent with this.

**Which finger.** Measure all fingers in view, both types.
- Previous code found fingers as "the evenly wide intervals" and it worked on seeds 2-4 [P]. This suggests moving and fixed fingers have the same width.
- Reporting rule when they differ: section 3, step 12.

**Expected range.** 3.1-4.3 µm:
- seed 4: 3.11 µm [P]
- seed 3: 4.31 µm [P]
- seed 2: 3.44 µm [P]
- seed 1: "about 3.3 µm" from the SAM masks [P]

Plausibility window: 0.9-13 µm (0.3-3× the range). Context priors [P]:
- moving-finger pitch P = 13.5-20.0 µm
- narrow gap 1.6-2.6 µm
- the wide gap can come close to the width: seed 3 has g2 ≈ 4.24 µm against w = 4.31 µm

**Tolerance.** 2 % relative, which is 62 nm at 3.1 µm and 86 nm at 4.3 µm.
- Design target: total error ≤ 0.5 % (16-22 nm), giving q ≈ 0.88 if q is linear [G].

## 2. Instrument plan

**Start state:** 2.5 kV, ETD, spot 6, res 512x384, mag 840, tilt 0.502, rot 1.164, srot 0.949, stage (+0.376, +0.014) mm, wd 11.765 mm, focus 11.237 mm, beam shift about −13.6 / −10.1 µm.

The start hv and detector already match the soimems canonical state (2.5 kV ETD [P]). No hv change is needed, so there is no hv-induced image shift or gun re-check.

**Pixel sizes used:**

| View | hfw | mag | pixel (1024 px) | Finger across |
|---|---|---|---|---|
| align (start) | 151 µm | 840 | 148 nm | n/a |
| map | 1.27 mm | 100 | 1.24 µm | 2.5-3.5 px |
| locate / L1 | 120 µm | 1058 | 117 nm | 26-37 px |
| measure | 2.2·P = 29.7-44 µm | 4280-2890 | 29-43 nm | **72-148 px** (rim half-width about 90 nm = 2-3 px) |

**Steps.** Writes are given as nominal / worst case. The worst case assumes every control in a multi-control set is one write [G].

| # | Step | Settings | Frames | Writes | Time |
|---|---|---|---|---|---|
| 0 | Schema, readouts (vacuum, beam, wd, wdMin, frameTime, touchAlarm, pixel) | none | 0 | 0 / 0 | 2 s |
| 1 | Normalise | tilt 0, rot 0, srot 0, bsX 0, bsY 0, dwell 6e-7; keep mag 840, hv 2500, etd, res 512x384, wd unchanged. Read touchAlarm after one frame | 1 | 1 / 5 | 4 s |
| 2 | Column align at mag 840 | Gun: ±δ probes per knob, parabola on log(transmission), second round if < 90 %. Aperture, then stig centre: trilaterate from 3 probes plus the start reading. One-frame wait before every panel read [P] | 0 (meters) | 17-25 / 25 | 20 s |
| 3 | Map | mag 100, res 1024x768, dwell 6e-7 (0.47 s/frame); stage (0, +0.30 mm), then (0, −0.30 mm); join into a map in metres | 2 | 3 / 4 | 5 s |
| 4 | Recognise comb | Comb recogniser (densest parallel-line patch filling the upper, middle and lower thirds [P]). Pick the comb whose overlap zone is nearest the map centre. Estimate the finger angle θ and the coarse pitch from the map | 0 | 0 | 1 s |
| 5 | Approach | stage to the overlap-zone centre; mag 1058, srot = π/2 − θ (fingers vertical), res 512x384, dwell 6e-7 | 0 | 2 / 4 | 3 s |
| 6 | L1 coarse focus | Sharpness S, centred on wd = 11.765 mm: 5 frames at ±300 µm, then 3 + 3; vertex from all readings [P]. If the peak is at a range end, add 2 frames beyond | 11 | 11 / 13 | 12 s |
| 7 | Re-detect and plan sites | On the sharp 120 µm frame: overlap zone = rows with 4 rim lines per period; P0 from autocorrelation; finger-type cues (section 3, step 8b). Site M = centre of the overlap zone. Site F = M shifted across the fingers by 1.3·hfw_meas, toward the side with more comb | 1 | 0 | 1 s |
| 8 | Go to F | stage to F; mag = 0.127/(2.2·P0); res 1024x768, dwell 6e-7 | 1 | 2 / 3 | 2 s |
| 9 | Contrast check at F | If > 0.5 % of pixels are clipped, or the rim peak is above 90 % of full scale or the gap floor below 3 %: adjust contrast and brightness once [G step size] | 1 | 0-1 / 2 | 1 s |
| 10 | L2 fine focus at F | Metric σ² of the E_out flank fit, with S as fallback. 5 frames at Δf = −120, −60, 0, +60, +120 µm; then 3 at the vertex ±20 µm; then 3 at the vertex ±6 µm | 11 | 11 / 11 | 13 s |
| 11 | Astigmatism at F (conditional, see section 6, T6) | stigX ±0.25 and stigY ±0.25 (4 frames), parabola on σ²; set the vertices (clamp ±0.5 from start); refocus with 3 frames at ±6 µm. Skip a knob whose σ² changes < 15 % | 7 | 8 / 9 | 9 s |
| 12 | Go to M | stage to M; dwell 3e-6 (frame 2.36 s) | 0 | 1 / 2 | 2 s |
| 13 | Measure | 2 consecutive frames, 1024x768, 3 µs dwell, no averaging; read pixel, tilt, srot, rot after frame 1 | 2 | 0 | 6 s |
| 14 | Compute, gate, submit | section 3 and section 5 | 0 | 1 / 1 | 2 s |

**Totals.**
- Nominal: 57-66 writes, about 80 s of engine time. With request latency (assumed 0.3-0.5 s per call [G]) that is about **105 s**, inside the Tier B 120 s target.
- Worst case: about 90 writes.
- One repair loop (section 5): +4 to 8 writes, +12 to 20 s.
- Soft deadline 200 s, hard 420 s, absolute 540 s. Write stop at 130, never above 175 before submit.
- The previous width run took 101-118 s [P]. Expected score at 110 s with q ≈ 0.8: about 640.

**Frame budget on site M (dose rule).** M receives:
- the L1 frames at the 120 µm view, about 13× lower dose per area than one frame at measurement hfw;
- exactly 2 frames at measurement hfw.

At 2.5 kV, six frames moved the width by 0.03 % [P]. On seed 4, growth from 3.3 to 4.0 µm was seen after many frames on one spot, with the kV not recorded [P]. The protocol therefore never images M at measurement hfw before step 13.

**Safety.** Never write `wd`. Tilt only goes down, from 0.502 to 0. Read `touchAlarm` after steps 1, 3, 5, 8 and 12. HTTP timeout 10 s [G], 3 retries on reads and idempotent sets. `submit` is never retried blindly.

## 3. Measurement algorithm

Deviations from the playbook come first, then the steps.

**Deviations from the playbook, with reasons.**
1. **Align at the start mag 840, not mag 100.** The aperture meter reports image swing in pixels [P]. At mag 100 the same misalignment gives about 8× fewer pixels, so the 0.5 px gate would correspond to about 4 px at measuring magnification [G, from the meter's units]. Cost: +1 write, because mag 100 moves to step 3.
2. **Map at res 1024x768, not 512x384.** At mag 100 and 512x384 the native sample is 2.48 µm, and fingers of 3-4 µm alias. At 1024x768 the frame still takes only 0.47 s.
3. **L2 focus frames at 1024x768, not 512x384.** The focus metric is the blur σ of a rim whose half-width is about 90 nm. At 512x384 the native samples would be 58-86 nm. Cost about 4 s.
4. **Stig probes at ±0.25, not ±0.15.** Live astigmatism errors were 0.12-0.31 knob units [P]. ±0.15 would often fail to bracket the optimum.
5. **G5 tightened** from σ ≤ feature/10 (310 nm) to σ ≤ 2.5 px and ≤ 1.3× the best σ seen at F. The edge convention hinges on resolving a rim about 90 nm wide.
6. **Closure (G8) is a check on edge assignment only.** Width plus gap is unchanged by a symmetric shift of the edge convention, so closure cannot validate the convention.

**Steps from raw frames to one number.** Inputs: frames I₁ and I₂ (768×1024, float), the readout `pixel` p (m), and readouts tilt, srot, rot.

1. **Saturation.** Count pixels at 0 and at 65535. Above 1 % fails G6.

2. **Skew.**
   - Split rows into 16 strips of 48 rows; build each strip's column profile.
   - Cross-correlate each strip profile with the centre strip (parabolic sub-pixel peak).
   - Linear fit of shift against row gives the slope; θ = atan(slope), to better than 0.05°.
   - Shear every row by −(r − 384)·tan θ with cubic interpolation.
   - Correction factor for distances along x: cos θ.

3. **Row blocks.**
   - Split the sheared image into 32 blocks of 24 rows and build each block's profile f_b(x).
   - Reject a block if its normalised correlation with the median profile is below 0.98. This catches tips, roots, dust, and the thin arms seen on seeds 3 and 7 [P] if they cross the gaps.
   - Also reject blocks whose gap-floor level deviates by more than 3 MAD.
   - Need at least 16 valid blocks (384 rows).
   - The mean profile f(x) is taken over the valid rows.

4. **Rim lines.**
   - Smooth f with a Gaussian of s = 1 px.
   - Rim candidates: local maxima with prominence ≥ 30 % of the median rim-to-floor contrast.
   - Expected: 4 per period.

5. **Period.**
   - Start from the autocorrelation peak near P0, using the anti-harmonic rule: take the longest lag whose harmonics are all present.
   - Assign rims to 4 classes by position modulo P.
   - Least-squares comb fit: x_{c,k} = x_c + k·P, with P common to all classes.
   - Comb residual RMS is checked by G8.
   - Extra edges (arms running parallel inside gaps [G]) are the weakest candidates that do not fit a class within 0.03·P. They are dropped.

6. **Edges.** For every rim, on every valid block profile and on the mean profile:
   - **E_out.** Fit an erf to the outer flank:
     - model f(x) = L + (H − L)·Φ(±(x − e)/σ);
     - window from the gap-floor plateau to the rim peak, at least 6 px wide;
     - initial L = median of the central 50 % of the gap interval, H = rim peak;
     - E_out = e. Also record σ.
   - **E_pk.** Vertex of a parabola through the 3 samples around the smoothed maximum.
   - **E_in.** Linear-interpolated crossing of (peak + finger-top plateau)/2 on the inner flank.
   - Keep all three positions for every rim, so a second operator can switch convention offline.

7. **Intervals.** Between successive rims, measured peak to peak, each period holds four intervals a, b, c, d.

8. **Finger or gap.** Brightness is never used for this: fingers can image darker than gaps [P].
   - (a) The finger pair is {a, c} or {b, d}, whichever has the smaller relative difference. Accept it if the other pair differs by at least 2× more.
   - (b) Tie-break 1, tips: in the 120 µm frame, a finger interval ends in a U where its two rim lines join; a gap interval opens out.
   - (c) Tie-break 2, polarity: the steep flank of a rim faces the gap and the gradual flank faces the finger [G].
   - (d) Finger type: each finger's root body. A body with a periodic hole texture (7.2 µm holes [P]) is moving; a solid body is the anchor.

9. **Per-finger width.** For each finger i:
   - w_i = (E_out,right − E_out,left)·p·cos θ, taken as the median over valid blocks.
   - The mean-profile fit must agree with the block median within 0.2 %.
   - Gaps are computed the same way, for closure and to share with um-mems-gap.

10. **Outliers.** Drop fingers with |w_i − median| > 3·1.4826·MAD. Expect about 4-5 fingers in view (2.2 periods, 2 fingers per period).

11. **Second frame.**
   - Repeat steps 2-10 on I₂.
   - If w(I₂) − w(I₁) > +0.5 %, suspect dose growth and use I₁ alone.
   - Otherwise use the mean of the two.

12. **Type rule.** Let d = relative difference between the moving-type and fixed-type medians.
   - d ≤ 4 %: report the mean of the two type medians. Whichever type is meant, the error is at most d/2 ≤ 2 %.
   - d > 4 %: report the moving-finger median [G]. The other challenges on this comb all refer to moving fingers.
   - If the type is unknown and d > 4 %: move along the finger axis by 60 µm at the 120 µm view (1 write, 1 frame) to see the roots, then decide.

13. **Units and geometry.**
   - value_m = w_px·p·cos θ.
   - p is the readout pixel taken after the frame. Cross-check it against hfw/1024 and 0.127/mag; above 0.1 % mismatch, log it and keep the readout.
   - No tilt correction: G2 requires tilt ≤ 0.02 rad, and cos(0.02) = 0.9998.
   - The width lies along the fast-scan axis, so pixel anisotropy along y does not enter.
   - Assert 1e-7 < value < 1e-4 m.

**Statistics.** Each finger's value combines ≥ 16 blocks × 24 rows × 2 frames, and there are 4-5 fingers. Random edge noise is about ≤ 1 nm [G], so systematics dominate.

**Shared with um-mems-gap.** Same frames and site protocol, same convention. Gap = E_out(next finger, left edge) − E_out(this finger, right edge) across the narrow-gap interval. As a result 2w + g1 + g2 = P holds by construction.

## 4. Error budget

Relative to w ≈ 3.1 µm; tolerance 2 % = 62 nm.

| Source | Size | nm | Basis |
|---|---|---|---|
| Edge convention, if unsettled | **6 %** | 190 | E_pk vs E_out on seed 4 [P]. Fatal; must be removed by E1 |
| Residual convention doubt after E1 passes | ≤ 0.7 % | 22 | [G]: spread across kV of the chosen convention |
| Blur shift of the E_out 50 % point (σ ≤ 2.5 px) | ≤ 0.3 % | 9 | [G], measured in E3 |
| Pixel scale (readout vs true) | ≤ 0.2 % | 6 | [G], stage-shift test T4 |
| Scan nonlinearity or drift across the frame | ≤ 0.2 % | 6 | [G], bounded by the comb residual in G8 |
| Dose growth (2 frames at measurement hfw + about 11 at 120 µm, 2.5 kV) | ≤ 0.1 % | 3 | 0.03 % over 6 frames [P] |
| Sub-pixel fit and noise | ≤ 0.1 % | 3 | [G], synthetic test T1 |
| Tilt residual ≤ 0.02 rad | 0.02 % | 1 | geometry |
| Skew after shear correction | < 0.01 % | < 1 | geometry |
| Upsampling | 0 | 0 | native 1024x768 |
| Moving vs fixed type ambiguity | 0 if equal; ≤ d/2 under the rule | n/a | types inferred equal [P] |

**Totals.**
- RSS without convention: about 0.45 %.
- With the post-E1 convention residual: about **0.85 %**. That is tol/2.4, giving q ≈ 0.79 if q is linear [G].
- If E1 does not settle the convention, the budget is dominated by a two-valued 0 or about 6 % risk. That cannot be gated live, which is why the second-operator hedge exists.

## 5. Submit gates and fallbacks

The agent always submits. Gates only decide whether to spend one repair loop.

| Gate | Pass condition | On failure |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px at mag 840, stig shift ≤ 0.3 px | One more align round. If the gun is still < 50 %, continue with dwell 6e-6 for measurement |
| G2 geometry | readouts after one frame: tilt ≤ 0.02 rad, rot ≤ 0.02, srot = π/2 − θ ± 0.02 | Re-set (1 write). Never measure tilted |
| G3 identity | 4 rims per period; finger pair resolved by rule 8a or a tie-break; P within 2 % of P0; P in 4-60 µm | Fresh site M' (other side of F), 1 move + 2 frames |
| G4 sampling | finger ≥ 40 px; ≥ 1 full motif plus repeat edge; ≥ 16 valid blocks | Adjust mag to 2.2·P (1 write), re-acquire |
| G5 sharpness | E_out σ ≤ 2.5 px and ≤ 1.3× the best σ at F; S significance ≥ 10 | One L2 refine at F (3 frames, ±6 µm), then measure a fresh site M' |
| G6 stability | saturation < 1 %; charging off; brightness change between frames < 5 %; image shift < 1 px; w₁, w₂ agree within 0.5 % | Clipping: contrast −10 % at F, then M'. Growth (w₂ > w₁): use w₁ and flag. Shift: use w₁ |
| G7 precision | standard error over blocks and fingers ≤ 0.5 % | Add the second frame's blocks; if still failing, use M' |
| G8 cross-check | (a) closure \|2w + g1 + g2 − P_comb\|/P ≤ 0.3 %; (b) comb-fit residual RMS ≤ 0.2 % of P; (c) same-type finger spread (max − min) ≤ 1.5 %; (d) block-median vs mean-profile fit ≤ 0.2 % | Re-run edge assignment with stricter block rejection (correlation 0.99). If still failing, use M' |
| G9 plausibility | 0.9 µm ≤ w ≤ 13 µm and 0.1 ≤ w/P ≤ 0.4 | Recheck the interval assignment (a fingers/gaps swap is the likely cause); swap and recompute |

**Policy.**
- All gates pass: submit at once.
- One failure: at most 2 repair loops, and only while t < 200 s and writes < 130.
- Then submit by this ladder:
  1. gated value;
  2. best ungated value from a frame at measurement hfw;
  3. E_out width from the sharp 120 µm frame (26-37 px per finger; error about 1-2 % [G]);
  4. 3.44 µm, the median of the sandbox widths [G].
- t ≥ 420 s: submit the best available estimate immediately.
- Confidence (for the logs only) = weighted fraction of gates passed.

**Team hedge (pre-registered).**
- Operator 1 submits E_out, or the E1 winner.
- Only if the server answers "value out of tolerance", operator 2 runs the E1 runner-up convention (default E_pk), using the same code with a different flag.
- Nothing from operator 1's scored run is fed to operator 2.

## 6. Offline validation

Everything uses sandbox replays on dev seeds 1, 2, 3, 4, 6, 7. The fake instrument draws fingers about 10 % wider than its own truth [F], so it is used only for plumbing, timing and outage tests, never for width.

**T1 synthetic profiles (unit tests).**
- Model: step plus rim, with a known geometric edge, rim half-width 2-4 px, blur σ 0-4 px, Poisson-like noise, skew up to 1°, g2 ≈ w (the seed-3 case), parallel arms inside gaps, a crossing arm band.
- Pass: E_out bias ≤ 0.1 %, finger/gap assignment correct in 100 % of cases, arm blocks rejected.

**E1 convention: kV and detector invariance. This is the decisive experiment.**
- Per seed, after the sandbox `autoFocus` and `autoStig`, one frame each on fresh equivalent overlap-zone sites at hfw 33 µm: 2.5, 5, 8, 15 kV ETD and 5 kV BSE.
- Compute w_out, w_pk and w_in, and for BSE the 50 % width of the erf step.
- Hypotheses and their signatures:
  - **H-out** (bloom grows inward): w_out is constant with kV, w_pk and w_in shrink with kV, and BSE agrees with w_out.
  - **H-pk** (line drawn centred on the edge, widening with kV): w_pk is constant, w_out grows, and BSE agrees with w_pk.
  - **H-wall** (rim is a sloped sidewall): the rim width in µm is constant with kV; w_out is the base width and w_in the top width.
- Pass: the chosen convention's spread across kV ≤ 0.5 % on ≥ 5 of 6 seeds, and it agrees with BSE within 1 %.
- If H-wall wins, the team decides top vs base before going live. That decision is logged as [G].

**E2 magnification.** hfw 20, 33 and 60 µm. The E_out to E_pk offset must be constant in µm (physical), not in px (blur).

**E3 defocus.** At the L2 vertex ±3, ±6 and ±10 µm, record w_out against σ. This sets the G5 σ limit as the largest σ with |Δw| ≤ 0.3 %.

**T4 calibration.**
- Stage shift of 20 µm, measured by cross-correlation: agrees with the readout pixel within 0.3 %.
- At srot = π/2, confirm the sign and rotation of the stage-move mapping used in steps 8 and 12.

**T5 dose.** At 2.5 kV, 10 frames on one site at measurement hfw. Width drift per frame must be ≤ 0.05 %. This confirms the two-frame cap is generous.

**T6 stig value.** On each seed, measure with and without step 11.
- If width changes < 0.2 % and σ < 10 % on all seeds, drop step 11 (saves about 9 s, about 1.8 % of score).

**T7 full dry runs.** `apply_challenge_start` with this challenge's start controls, on 6 dev seeds, through the full state machine.
- **Reference:** our measurement with the chosen convention on a fresh site after the sandbox autos.
- **Weak independent check:** Varrun's geometry fit, ±0.24 µm.
- **Continuity:** seeds 2-4 must reproduce 3.44, 4.31 and 3.11 µm [P] within 0.5 % under E_out.

Pass criterion for going live:
- 6 of 6 seeds within 1 % (tol/2) of the reference;
- all gates pass on ≥ 5 of 6 seeds;
- median time ≤ 120 s and maximum ≤ 150 s;
- writes ≤ 90;
- no touch alarms;
- an outage-injection run (every 7th request fails) still submits before 200 s.

**Holdout.** Then exactly one untouched run each on seeds 5 and 10. Both must pass the same criterion. If either fails, the challenge stays off the scored queue until the cause is fixed and re-validated on dev seeds only.

**Locate check.** The comb is found and M lands in the overlap zone on 6 of 6 dev seeds, checked against the SAM geometry files rather than by eye.

## 7. Open questions

1. **Edge convention (E1):** H-out, H-pk or H-wall. If H-wall, does the organiser mean top or base width? This is the largest single risk.
2. Do moving and fixed fingers have identical widths on all seeds? This is inferred from the previous code's "evenly wide intervals" rule [P], but never measured per type.
3. Does the aperture wobble meter scale with mag (the reason for aligning at mag 840)? Does `wobble` need to be switched on for the meter to be live?
4. Is a multi-control `set` one write or one per control? This decides whether the worst case is 66 or 90 writes.
5. Focus centre: is autoFocus near `wd` on soimems for all 6 seeds? There is one asic data point and one MEMS anecdote. Is ±300 µm around 11.765 mm safe given the start focus of 11.237 mm?
6. Stage-move sign and rotation at srot ≈ π/2; stage repositioning error when returning from F to M.
7. Orientation of the thin arms on seeds 3 and 7: parallel inside gaps, or crossing under the fingers? It decides which rejection path (step 5 or step 3) does the work.
8. Is T6 strong enough to drop astigmatism correction for this 1-D target?
9. Brightness and contrast units and response, for the clipping repair in step 9.
10. Real request latency and stage-move time, which fix the 105 s estimate.
11. Is q linear between 0.5 and 1? This only affects the expected score, not the plan.
12. Is a second operator running a pre-registered alternative convention within the rules? Confirm with the organisers before relying on it.
