# um-mems-pitch: centre-to-centre period of the moving-finger sub-lattice of the comb (metres)

Evidence tags as in the playbook: **[P]** measured live in the previous sandbox, **[F]** fake instrument only, **[G]** guess, to be settled offline before the scored run.

## 1. What is measured

**Definition.**
- The answer is the distance from one moving finger to the next moving finger, perpendicular to the finger length, in metres.
- In the overlap zone of the comb, moving (M) and fixed (F) fingers alternate: M, F, M, F, …
- One period P therefore holds two fingers and four edges: M-left, M-right, F-left, F-right.
- The sequence of edge intervals within one period is [w_M, g_1, w_F, g_2].
- **P = the distance between any edge and the 4th edge after it.** Equivalently, P = c_(k+2) − c_k for finger centres c.

**Why we never need to know which finger is moving.**
- The fixed fingers form a lattice with the same period P, because the two sets interleave over the whole comb.
- So "edge to 4th edge" gives P for any starting edge, whatever the finger type.
- This holds whether the fixed finger is centred (g_1 = g_2) or not, and for any finger widths.
- SAM finger-type classification (20-26 % confused [P]) is not used.

**Edge convention.**
- Irrelevant to first order. Every estimate subtracts positions of edges of the same type and polarity, so any convention offset and any symmetric blur cancel.
- We use the rim-peak position E_pk and log E_out and E_in as well.
- Measured at the finger tops: top-down, tilt 0, so the sidewalls are not imaged.

**Expected range.**
- 13.48, 14.48, 19.96, 15.97, 16.48 µm on sandbox seeds 4, 3, 2, 6, 7. These are Varrun's geometry fits; our live edge matching gave 13.476 / 14.487 / 19.949 µm on seeds 4 / 3 / 2 [P].
- Planning range: 13.5-20 µm.
- Plausibility range (0.3-3×): 4-60 µm.
- Soft "surprise" range: 11-24 µm. Outside it the result is logged, not blocked.

**Tolerance.**
- 1 % relative, which is 0.135 µm at P = 13.5 µm and 0.200 µm at P = 20 µm.
- Design target is tol/4: 34-50 nm.

## 2. Instrument plan

**Start state:** stage (0.316, −0.250) mm, tilt 0.419, rot 5.822, srot −1.037, 8 kV, ETD, mag 790, res 1024x768, gun about 4 %, start focus 11.575 mm, wd 11.151 mm.

**Decisions taken here (justified in section 3):**
- Measure in the 120 µm locate view.
- No fine focus, no stigmation and no fresh-site move unless a gate fails.
- 2.5 kV ETD.
- Confirmation frame taken at the same site, which costs no write.

| # | Step | Settings | Writes | s |
|---|---|---|---|---|
| 0 | Read schema and readouts (`vacuum`, `beam`, `stage.wd`, `wdMin`, `touchAlarm`, `frameTime`). Pump or beam on if needed. One set: `tilt=0, rot=0, srot=0, bsX=0, bsY=0, hv=2500, detector=etd, res=512x384, dwell=6e-7, mag=100`. Spot stays 6 [G]. Never touch `wd`. | — | 1 (up to 10 if each control counts [G]) | 5 |
| 1 | Column align: gun (`gtX, gtY, gsX, gsY`) by parabola on log transmission, at most 2 rounds. Then aperture (`apX, apY`) and stigmator centre (`scX, scY`) by trilateration. Wait one frame before every panel read [P]. Gate G1. | mag 100 | ≤ 22 (17-24 seen [P]) | 25 |
| 2 | Contrast and brightness by hand (autos are locked). From a mag-100 frame, adjust so the 1st-99th percentile spans 10-90 % of the 16-bit range and saturation is < 0.5 %. Linear model, at most 2 iterations [G: not in the lessons]. | mag 100, dwell 1e-6 | 1-2 | 3 |
| 3 | Map: 2 frames at mag 100 (hfw 1.27 mm, pixel 1.24 µm), stage at (0, +0.3) and (0, −0.3) mm [G]. Check readouts for G2. | 512x384, dwell 1e-6 | 2 | 5 |
| 4 | Comb recogniser: densest patch of parallel lines filling the upper, middle and lower thirds (rejects folded springs [P]). If two combs are found, take the higher score. From the patch, take the line angle θ_map (±2°) and the coarse period P_map (FFT, about ±5 %) [G]. | compute | 0 | 1 |
| 5 | Move to the patch centre. Set `mag=1058` (hfw 120 µm, pixel 117 nm) and `srot = θ_map + π/2`, so fingers run along image y and the pitch along the fast-scan x. If P_map > 20 µm, use hfw = 8·P_map (≤ 200 µm) instead. | 512x384, 6e-7 | 2 | 4 |
| 6 | Coarse focus L1: centre on `stage.wd` = 11.15 mm [G]. 5 frames over ±300 µm, then 3 + 3, vertex fitted from all readings [P]. Sharpness = odd/even row-split horizontal derivative, after decimating to the native scan resolution. Fingers are vertical, so expect S of about 42-55 [P]. If the maximum is at the window edge, extend 300 µm toward it (the start focus is 424 µm above wd) with 3 frames. | 512x384, 6e-7 | 11-14 | 20 |
| 7 | Check frame at best focus: overlap band, comb extent, residual skew. Re-centre only if the overlap band is < 100 rows or < 5 periods lie inside the comb (1 write, rotated stage mapping, sign verified offline). | 512x384 | 0-1 | 2 |
| 8 | Measure: set `res=1024x768, dwell=2e-6` (frame about 1.6 s). Wait 2·frameTime + 0.05 s (stale top rows [P]). Acquire frame A, then frame B with no writes. Read `pixel`, `hfw`, `mag`, `tilt`, `rot`, `srot` after frame A. | 1024x768, 2e-6 | 1 | 6 |
| 9 | Compute (< 1 s, no LLM), apply gates, submit `value` in m. | — | 1 | 1 |

**Nominal totals.**
- About 42 writes (up to about 55 under per-control counting).
- 72 s of steps; target submit ≤ 90 s with server latency.
- Practice runs of this pipeline took 70-73 s [P].
- At t = 85 s and q ≈ 0.88: expected score about 740.

**Repair budget** (only on gate failure, at most 2 repairs):
- R1: fine focus and stigmation. About 12 writes, about 20 s.
- R2: fresh view. 1-2 writes, about 8 s.
- R3: zoom. 1 write plus 4 focus frames, about 12 s.
- Worst case about 150 s and about 85 writes.

**Deadlines.**
- Stop refining at 150 s (Tier A soft deadline).
- Hard submit at 420 s.
- Never exceed 175 writes before submit.

## 3. Measurement algorithm

**Deviations from the playbook, and why:**
1. **No mandatory L2 fine focus or astigmatism correction.**
   - Same-type edge differences cancel any symmetric blur.
   - Blur only has to keep neighbouring rim lines separable. Gate G5 is therefore σ ≤ min interval / 4, not feature/10.
   - Proven: live pitch runs at locate focus agreed with geometry fits within 0.05-0.1 % [P].
   - L2 runs only as repair R1.
2. **No move to a fresh site.**
   - At 2.5 kV, six frames changed finger width by 0.001 µm [P].
   - Even at 15 kV the growth was symmetric (width 3.11 → 3.57 µm), and symmetric growth cancels in P.
3. **Measurement view = locate view (120 µm).**
   - It gives 6-9 periods, finger 26-37 px and narrow gap ≥ 14 px across the planning range.
   - This meets every G4 minimum without a mag change and refocus.
4. **2.5 kV instead of the 8 kV start.**
   - 2.5 kV avoids BSE pad dominance and dose growth, and is the setting the proven MEMS runs used [P].
   - "Voltage changes the look, not the positions" [P], so the choice cannot bias a period.
   - It is set in Stage 0 before the gun step, so it costs no extra write. The hv image shift (up to 3 µm [P]) happens before mapping and is harmless.
5. **Added manual contrast and brightness step** (step 2). The playbook omits it, but the autos are locked and the beam current rises about 25× during align.

**Pipeline, from frame A (repeated identically on frame B):**

1. **Input.**
   - Float image I (768×1024) at native 1024x768, so no decimation.
   - Saturation fraction must be < 1 %.
2. **Skew.**
   - Shear angle φ ∈ [−3°, 3°] in 0.05° steps (start from the step-7 estimate).
   - For each φ, shift each row r by −r·tan φ with sub-pixel linear interpolation and average the columns.
   - Choose φ that maximises the variance of the high-passed profile (subtract a Gaussian of σ = 3·P_px).
   - Refine by a parabola on the 3 best values.
3. **Band selection along the fingers.**
   - Split the sheared image into 16-row blocks. For each block, build the profile and count rim peaks per 100 px (rule in step 5).
   - **Overlap band** = the longest contiguous run of blocks at the maximum density plateau (4 edges per P).
   - **Tip bands** = adjacent runs at about half that density (2 edges per P).
   - Body and anchor (holes, solid) are blocks without a stable count.
   - Trim 1.5 µm (13 px) from each end of the overlap band. Require ≥ 100 rows.
4. **Profile.**
   - f(x) = per-column median over overlap-band rows of the sheared image. The median rejects rows touched by thin under-arms (seeds 3 and 7 [P]).
   - Restrict x to the comb extent, then detrend with a 2nd-order polynomial.
5. **Edge positions.**
   - Smooth: g = f ∗ G(σ = 1 px). Noise σ_n = 1.4826·MAD(diff f)/√2.
   - Rim peaks are local maxima of g with prominence ≥ max(5σ_n, 0.15·(p95 − p5)) and separation ≥ 5 px.
   - Sub-pixel: fit A·exp(−(x−x0)²/2s²) + b + c·x over ±4 px, seeded by the parabola vertex. Reject if s > 6 px or the fit fails.
   - Fallback when rims are absent (fewer than 3.5 peaks per expected period): extrema of f ∗ G′(σ = 1.5 px), with a 3-point parabola for sub-pixel position. The whole frame uses one estimator type, never a mix.
   - Output: edge list e_1 < … < e_n and blur σ (median fitted s).
6. **Motif check.**
   - Intervals I_i = e_(i+1) − e_i. Compute R_m = median_i |I_i − I_(i+m)| for m = 2…6.
   - Accept the 4-edge motif if R_4 ≤ 1.5 px and R_4 < 0.5·min(R_3, R_5).
   - If R_3 or R_5 wins, an edge is missing or extra (merged narrow gap, spurious line). The frame fails G3 → repair.
7. **Period, estimator 1 (comb fit).**
   - Least-squares fit e_(4k+j) = a_j + k·P_px with 4 free offsets a_j and one common slope.
   - Also fit each edge type j separately, giving P_j.
   - P_edge = common slope. Spread = max_j |P_j − P_edge| / P_edge. RMS residual r_rms.
   - SE = slope standard error from the fit, inflated by √(χ²/dof).
8. **Period, estimator 2 (autocorrelation).**
   - Autocorrelation of f (Hann window), searched over lags 0.8-1.2·P_edge.
   - Peak refined by a 3-point parabola, then by sub-pixel cross-correlation of f with itself shifted.
   - The structure repeats exactly at P, so this peak exists in both the symmetric and asymmetric cases. It does not depend on edge detection.
9. **Identity: 2 fingers per P, not 1.** The only way to report 2P is to apply step 7 to a tip band.
   - **Primary check:** the band used has the maximum edge density, and a band at half density is visible elsewhere in the frame.
   - **Secondary:** the motif has two distinct gaps (|g_1 − g_2| > 10 %), which a tip band cannot show.
   - **Tertiary:** if only one density level is in view, move 40 µm along the fingers (1 write) and recheck.
   - **Last resort:** choose between P_edge and P_edge/2 by the 11-24 µm prior, taking the value nearest 16.5 µm, and set low confidence.
   - **Tip-band cross-check (if ≥ 15 rows):** comb fit on its 2 edges per period gives P_tip. Its fingers must coincide within 2 px with alternate fingers of the overlap band.
   - **Sanity:** P_edge / median finger width must lie in 2.5-8. The prior gives 3.1-6.5; 2P would mostly fall outside.
10. **Conversion.**
    - P = P_px · pixel · cos φ. Use the `pixel` readout taken one frame after the last mag change; cross-check against hfw/1024 and 0.127/mag, log mismatches > 0.1 %, the readout wins.
    - Tilt: G2 requires |tilt| ≤ 0.01 rad, so the cosine error is < 5e-5 and no correction is applied.
    - If a residual tilt τ were forced on us, invert the measured view rule image = R(srot)·squash_y(cos τ)·R(rot)·world [P]. The pitch vector would be corrected as a world vector, not by a scalar 1/cos.
11. **Combine.** P_final = mean of P from frames A and B (comb fit). Assert 4e-6 < P_final < 6e-5 m. Submit in metres.
12. **Diagnostics (logged, not gated).**
    - P from the left half versus the right half of the frame (scan linearity).
    - E_out, E_pk, E_in positions; φ; σ; band rows.

**Averaging.** 6-9 periods × 4 edge types = 24-36 edges per frame, 2 frames, each edge averaged over ≥ 100 rows.

## 4. Error budget

Tolerance 1 % (0.135-0.20 µm); design target 0.25 %.

| Source | Size (relative) | Basis |
|---|---|---|
| Pixel-scale readout versus true geometry | ≤ 0.2 % after offline check | [G]. Bounded by the stage-shift and two-mag tests (section 6). Geometry fits used the same scale, so they cannot catch it. |
| Residual tilt (≤ 0.01 rad) | < 0.005 % | 1 − cos 0.01 |
| Skew after correction (φ to 0.05°) | < 0.001 % | Uncorrected 2° would be 0.06 % |
| Edge localisation noise (0.2 px per edge, 30 edges, 6-9 period baseline) | ≈ 0.02 % | Comb-fit slope statistics [G] |
| Blur, edge convention, astigmatism, dose growth | < 0.02 % | Cancels in same-type differences. Residual only from focus varying across the field [G]. |
| Fast-scan nonlinearity | ≤ 0.1 % | [G]; left/right-half diagnostic, offline characterisation |
| Drift or charging during the frame | ≤ 0.05 % | Silicon at 2.5 kV showed no charging [P]; drift along slow scan appears as skew and is corrected |
| Pitch non-uniformity along the comb (truth defined as one value) | ≤ 0.05 % | Geometry fits are evenly spaced combs, worst misfit 0.29 µm in position [P]. Averaging 6-9 periods. |
| **RSS** | **≈ 0.24 %** | q ≈ 0.88 if q is linear [G] |
| Catastrophic: wrong motif (P/2, 2P), wrong band, missed edge | 50-100 % | Not budgeted; prevented by gates G3, G8 and the step-9 identity rule |

The live record of 0.05-0.1 % agreement on 3 seeds [P] is consistent with this budget, except for the common-scale term.

## 5. Submit gates and fallbacks

| Gate | Pass condition | On failure |
|---|---|---|
| G1 beam | Transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | Second round. If still < 50 % after 2 rounds, continue with dwell ×4. |
| G2 geometry | Readouts read after one frame: \|tilt\| ≤ 0.01 rad, \|rot\| ≤ 0.02, srot within 0.02 of target. Fingers within 3° of image vertical. | Re-set the controls (1 write) and recheck. If tilt cannot reach 0, use the view-rule inverse (step 10) and mark low confidence. |
| G3 identity | Comb recogniser score above threshold. 4-edge motif (R_4 ≤ 1.5 px and dominant). Step-9 rule passed. Width ratio 2.5-8. | R2: move 40 µm along the fingers, or to the other comb (1-2 writes), and re-measure. If R_3 or R_5 dominates, apply R1 or R3 first. |
| G4 sampling | ≥ 5 full periods inside the comb, overlap band ≥ 100 rows, finger ≥ 20 px, min interval ≥ 8 px | Fewer periods: re-centre or set hfw = 8·P. Min interval < 8 px: R3, hfw = 6·P (≥ 5 periods still visible). |
| G5 sharpness | Rim fit σ ≤ min interval / 4, peak prominence ≥ 5σ_n, S significance ≥ 10 | R1: L2 blur-parabola focus with 4 frames over ±40 µm at measurement hfw. Then probe `stigX`, `stigY` at 0 and ±0.15 (parabola on σ², skip a knob with a flat response), then 2 focus frames. |
| G6 stability | Saturation < 1 %, `charging` off, brightness change between A and B < 5 %, A-B shift < 1 px, P_A versus P_B within 0.25 % | Take frame C (no write) and use the median of 3. If drift persists, wait 2 s and repeat. |
| G7 precision | SE ≤ 0.25 %, spread of the four P_j ≤ 0.3 %, r_rms ≤ 0.5 px | Inspect for a mis-assigned edge: drop the worst edge type if it alone breaks the spread and the other three agree within 0.1 %. Otherwise R2. |
| G8 cross-check | \|P_edge − P_acf\| ≤ 0.33 %, and P_tip within 0.33 % when a tip band exists | R2 on a fresh view. If it repeats, prefer P_edge when G3 and G7 pass. |
| G9 plausibility | 4-60 µm | Recheck the motif (step 9). Outside 11-24 µm is logged only. |

**Policy.**
- All gates pass → submit at once. Expected near 85 s.
- Otherwise repair only the failing gate, at most 2 repairs, before 150 s.
- Then submit the best value by this ladder:
  1. Gated P (mean of A and B).
  2. Best ungated comb fit: largest n edges, with the 4-edge motif.
  3. P_acf, with the step-9 prior rule choosing between P and P/2.
  4. Coarse P_map from the mag-100 map FFT (about ±5 %, almost surely outside tolerance).
  5. 16.5 µm.
- Confidence (logged, calibrated offline) = weighted fraction of gates passed. It never blocks a submit.

**Team hedge.** A second operator runs only after the failure cause is reproduced and fixed offline. The convention does not matter for this challenge, so there is no alternative-convention hedge here.

## 6. Offline validation

1. **Replay corpus.**
   - `apply_challenge_start(inst, "um-mems-pitch")` on sandbox dev seeds 1, 2, 3, 4, 6, 7.
   - Full pipeline; every frame and readout saved.
   - References: Varrun's geometry fits 19.96 / 14.48 / 13.48 / 15.97 / 16.48 µm, plus a seed-1 value derived from the approved seed-1 masks [P].
   - **Pass:** 6 of 6 within 0.5 % (tol/2), all gates pass, median t ≤ 90 s, max ≤ 150 s, writes ≤ 60.
   - Then one untouched check on holdout seeds 5 and 10, same criterion.
2. **Gate soundness (no false passes).** On replayed profiles, inject these perturbations:
   - one edge deleted;
   - a spurious line added;
   - narrow-gap rims merged;
   - a symmetric synthetic comb (g_1 = g_2);
   - a tip-band-only crop;
   - blur σ up to 5 px;
   - skew ±3°;
   - a stretch of 0.5-2 % along x.

   **Pass:** every perturbed case either stays within 0.5 % of the reference or fails at least one gate. The rate of wrong value with all gates passing must be 0 over ≥ 200 cases.
3. **Scale.**
   - Move the stage 20 µm along image x at hfw 120 µm and cross-correlate (stage as reference). Agreement with the `pixel` readout within 0.3 %.
   - Same comb at hfw 100, 120 and 160 µm: P agrees within 0.2 %.
   - Left versus right half of the frame within 0.2 %.
4. **Beam invariance.** Same site at 2.5 kV ETD, 8 kV ETD and 5 kV BSE: P agrees within 0.2 %. This confirms that the hv choice cannot bias the answer.
5. **Geometry.**
   - Verify the srot sign, that rotation is about the frame centre, and the rotated stage-move mapping (centre a feature in 1 move at srot = π/2 within 2 µm).
   - Verify tilt reaches 0 with no touch alarm from the start wd.
6. **Instrument behaviour.**
   - Ledger count for one multi-control set.
   - Frame freshness after a `res` change.
   - Read-timeout injection: retries on reads and idempotent sets, never on submit.
7. **Fake instrument.** Regression only [F]. The fake was fine for pitch once the motif was correct (−0.2 / +0.2 % [F]); the +19.8 % run-length failure must not recur.

## 7. Open questions

1. Is the `pixel` readout accurate to ≤ 0.2 % against the true geometry? All our references share the image scale. The stage-shift test assumes the stage is calibrated [G].
2. Are the fingers horizontal at rot = 0 and srot = 0 on scored layouts? The step-4 angle measurement covers either case, but the srot sign convention must be verified.
3. Is the tip band visible in a 90 µm-tall frame? Finger length and overlap length are unknown [G]. This decides whether the primary or the tertiary identity check is used.
4. Is focus centred on `stage.wd` better than the start focus? There is one data point (asic seed 2) [G]. It decides the step-6 window.
5. Does one multi-control set count as one write, and does `fastMove` exist as a boolean?
6. Does the manual contrast/brightness model converge in ≤ 2 writes after the beam current rises about 25×?
7. Is fast-scan linearity across 1024 px better than 0.1 %? Check with the left/right half diagnostic on all dev seeds.
8. Is the comb pitch identical on the left and right combs and uniform along each comb? If the scored truth is a design value and our view covers only 6-9 periods, a local deviation is not caught.
9. Does gun alignment done at 2.5 kV stay valid? hv is set before the gun here, so no later hv change is planned.
