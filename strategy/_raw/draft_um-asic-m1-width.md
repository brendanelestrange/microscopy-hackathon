# um-asic-m1-width: lateral width of one M1 metal track in the first step of the ASIC stepped passivation window

Evidence tags: **[P]** measured live in the previous sandbox logs, **[F]** seen only on the fake instrument, **[G]** a guess that must be checked offline before the scored run. Nothing from the previous code is assumed to exist.

This is the shared **band-N procedure** for `um-asic-m1-width`, `-m2-`, `-m3-` and `-m4-width`, run here with **N = 1**. Only the rows of the table in section 2 change between the four challenges.

## 1. What is measured

**Measurand.** The width of one M1 metal track, seen top-down at tilt 0.
- The track lies in the first (leftmost) step of the stepped passivation window, where "left" is defined at zero stage rotation and zero scan rotation.
- Width is the perpendicular distance between the track's two long edges.
- M1 tracks run horizontally at zero rotation, many thin ones stacked up [P, Langa entry 5 and 7; SAM log 10]. The width therefore lies along world y.
- World y is the axis that stage tilt squashes by cos(tilt) [P, the view rule in SAM log 17]. At the start tilt of 0.394 rad, an unzeroed measurement would read 7.7 % short, which is about twice the tolerance. Tilt zeroing is therefore mandatory for M1.

**Edge convention.**
- Default: the intrinsic outer boundary of the track. This is the outer edge of the bright edge rim after the fitted blur is removed (rim-box model, section 3) [G].
- This is the playbook's E_out made independent of focus. It is identical to E_out when blur is small compared with the rim, and to the 50 % step point when there is no rim (BSE).
- Rim-centre and inner-edge widths are recorded in every run. The final convention is fixed by offline test T3 (section 6).

**Feature selection.**
- Measure all complete tracks in two fresh frames and take the median.
- If the tracks in view form two width clusters, report the majority cluster (section 3, step M9).

**Band geometry priors** (plausibility only, never coordinates):
- The window is a staircase of five equal 48 µm steps, in the order M1, M2, M3, M4, empty. It is about 240 µm wide in total [P, SAM log 20, geometry fitted on seeds 1-4, 6, 7].
- M1 and M3 tracks are horizontal; M2 and M4 tracks are vertical [P].

**Expected range: 0.25-1.0 µm [G].**
- Basis: the SAM log says that at challenge zoom (hfw 88-170 µm, pixel 86-166 nm) a track is "a few pixels" wide, which gives roughly 3-6 px, or 0.25-1.0 µm.
- M1 is expected to be the finest of the four bands [G].
- Track sizes differ between seeds [P].
- The fake instrument's +30 % result after band isolation [F] gives no information about the true width.
- The first offline task (T0) replaces this guess with measured values on seeds 1-4, 6 and 7.

**Tolerance.**
- 4 % of W: 10 nm at 0.25 µm, 20 nm at 0.5 µm, 40 nm at 1.0 µm.
- Design target: total error ≤ 1 % of W (q ≈ 0.88 if q is linear [G]).
- At the planned sampling (W ≈ 48 px), the tolerance is 1.9 px and the design target is 0.5 px.

## 2. Instrument plan

**Band-N parameters (everything else is identical for the four track challenges):**

| N | Challenge | Tol. | Tracks at srot 0 [P] | srot for focus F2/F3 and measuring | Width axis vs tilt | Left / right neighbour (identity anchors) |
|---|---|---|---|---|---|---|
| **1** | **m1-width** | **4 %** | **horizontal** | **π/2 (frame B: 3π/2)** | **world y, squashed by cos(tilt): tilt gate critical** | **window edge (outside, no texture) / M2 (vertical texture)** |
| 2 | m2-width | 4 % | vertical | 0 (B: π) | world x, first-order immune | M1 (H) / M3 (H) |
| 3 | m3-width | 2.5 % | horizontal | π/2 (B: 3π/2) | world y | M2 (V) / M4 (V) |
| 4 | m4-width | 2 % | vertical | 0 (B: π) | world x | M3 (H) / empty step |

Band centre in the window frame: x_N = x_left + (N − 0.5)·W_win/5, where W_win is the measured window width.

**Canonical state:**
- 15 kV, ETD, per the playbook for asic. Pads are bright, the rim under the passivation is visible, and there is no charging [P].
- The start is 2.5 kV ETD. hv is set once in Stage 0, so the run never changes hv mid-run. The 3 µm image shift and the focus change on hv changes [P] are therefore avoided.
- **Pre-registered alternatives**, chosen offline by T3/T4 and never mid-run: 5 kV BSE (clear, no charging on asic [P]) and 2.5 kV ETD (the start state; M1 was located at this setting on seed 4 [P]).

**Pixel sizes:** hfw = 0.127/mag and pixel = hfw/1024 at every `res`. Always read the `pixel` readout one frame after a mag change.

| # | Step | hfw / mag / pixel | hv, det | res, dwell | srot, tilt, rot | Frames | Writes | s |
|---|---|---|---|---|---|---|---|---|
| 0 | Normalise: GET schema; read vacuum, beam, wd, wdMin, touchAlarm, frameTime; one set of tilt 0, rot 0, srot 0, bsX = bsY = 0, hv 15000, detector etd, res 512x384, dwell 6e-7, mag 100. Read touchAlarm after the stage rotates by 3.7 rad. | 1.27 mm / 100 / 1.24 µm | 15 kV ETD | 512x384, 6e-7 (frame 0.12 s [G]) | 0, 0, 0 | 1 | 3 (≤ 9 if every control is one write [G]) | 8 |
| 1 | Column: gun (2 rounds of parabolas on log transmission), then aperture and stig-centre trilateration with a one-frame wait before every panel read [P]. Re-read `gunTransmission` after step 0. | as 0 | 15 kV ETD | as 0 | 0 | 0 | ~6 | ≤ 25 | 25 |
| 2 | Map: 2 frames at stage (0, ±0.3 mm) [G], stitched. Contrast/brightness one-shot (section 3, M0). Window recogniser with cutoffs 35, 25, 15 % and thin outlines removed first [P]. | as 0 | 15 kV ETD | as 0 | 0 | 2-3 | 3 | 8 |
| 3 | Window view: move to the window centre. **F1 focus** on the vertical step boundaries and the window outline (S works at srot 0 because these edges are vertical). Then 1 band-ID frame. | 300 µm / 423 / 293 nm | 15 kV ETD | focus at 512x384, 6e-7; ID frame at 1024x768, 1e-6 (0.79 s) | 0 | 9 | 1 + 8 + 1 | 15 |
| 4 | Approach M1: move to the band centre x_1 and zoom. Re-detect both band edges in a fresh frame (G3), then re-centre the band to ±1 px. | 120 µm / 1058 / 117 nm | 15 kV ETD | 1024x768, 6e-7 (0.47 s) | 0 | 2 | 2 | 4 |
| 5 | Rotate the scan to π/2 and take one frame: orientation proof 2 (band edges now horizontal, tracks vertical). Move +12 µm along the tracks (world x) to focus site F and zoom to 30 µm. **F2 focus**, which also gives the coarse period p1 and width d1. | 30 µm / 4233 / 29.3 nm | 15 kV ETD | 512x384, 6e-7 | π/2 | 8 | 2 + 7 | 14 |
| 6 | Zoom to hfw_m = 21.3·d1, which puts 48 px across a track (section 3, M5). **F3 focus**: blur parabola, 4 frames, then set the vertex. | e.g. d1 = 0.5 µm → 10.7 µm / 11 900 / 10.4 nm | 15 kV ETD | 1024x768, 1e-6 | π/2 | 4 | 1 + 5 | 10 |
| 7 | *Conditional* stigmation, only if G5 fails after F3: probe stigX and stigY at ±0.15, fit parabolas on σ², set, then 2 F3 frames. | as 6 | | as 6 | π/2 | 6 | 8 | 12 |
| 8 | Move to site A: −12 µm along the tracks, which is the band centre. **Frame A.** | as 6 | 15 kV ETD | 1024x768, 2e-6 (1.6 s) | π/2 | 1 | 1-2 | 4 |
| 9 | Move to site B: −13 µm further along the tracks, with srot 3π/2 in the same set. **Frame B.** | as 6 | | as 8 | 3π/2 | 1 | 1-2 | 4 |
| 10 | Compute, apply gates, submit (orchestrator) | | | | | | 1 | 2 |
| | **Total** | | | | | ~35 | **65 (73 with stig)** | **~94 (106)** |

**Budget and site rules:**
- The time estimate assumes about 1.5 s per write-plus-frame cycle, based on the live MEMS pitch run: about 45 writes in 70-73 s [P].
- This is Tier B: target ≤ 120 s, soft deadline 200 s, hard deadline 420 s, absolute deadline 540 s. Write ceiling: stop optional work at 130 writes and never exceed 175.
- **Site layout along the tracks** (tracks run along world x, so stageX moves stay on the same tracks): F at +12 µm, A at 0, B at −13 µm from the band centre.
  - The measurement-magnification footprint along the tracks is 0.75·hfw_m (8 µm at hfw_m = 10.7 µm). The footprints of F, A and B do not overlap and stay ≥ 2 µm inside the ±24 µm band.
  - If hfw_m > 14 µm, the sites no longer fit along the tracks. In that case B is offset across the tracks (stageY) by 1.1·hfw_m instead.
- Lower-magnification frames (120 µm, 30 µm, short dwell) deposit at least 25× less dose per area than one measurement frame. They are accepted.
- **Rotation order and keeping the site:**
  - Mapping, band identification, F1 and band re-centring all happen at srot 0, where "from the left" is defined. The scan is rotated only after the band centre is fixed.
  - Scan rotation is assumed to turn about the image centre, so the site is kept [G]. Step 5's frame verifies this: the re-detected band edges must sit at the rotated positions within 1 µm. Otherwise re-centre (1 write).
  - All later moves are world-frame stage offsets, so no rotated stage formula is needed.
- **Focus spans:**
  - F1: 5 frames centred on `stage.wd` over ±400 µm (step 200 µm), then 3 frames over ±100 µm around the vertex. The vertex uses all readings [P]. If the maximum sits at an end of the span, extend the span by 400 µm on that side (2 frames).
    - Why centre on wd [G]: the start focus is 0.576 mm from wd. On asic seed 2, autoFocus was 87 µm from wd and 443 µm from the start focus [P].
  - F2: 5 frames over ±60 µm (step 30 µm), plus 2 frames over ±15 µm. S is computed on the vertical tracks.
  - F3: 4 frames at Δf = −6, −2, +2, +6 µm. Fit a parabola to σ² against focus.
  - Expected residuals [G, from blur diameter ≈ 0.01 × defocus]: F1 ≤ 30 µm, F2 ≤ 5 µm, F3 ≤ 1 µm. A 1 µm defocus gives about 10 nm of blur, about 1 px at 10.4 nm pixels.
  - L1 alone left up to 110 µm at close-up [P]. That is why F2 is mandatory before the measurement-magnification focus F3.
  - Focus is never taken on M1 tracks at srot 0: horizontal lines give S ≤ 4 [P].

## 3. Measurement algorithm

**Deviations from the playbook, and why:**
1. **Edge convention: E_out comes from a rim-box model fit, not from the raw blurred half-maximum.**
   - When the rim is narrower than the blur σ, the raw outer half-maximum moves out by about 1.18σ per edge.
   - At σ = 2 px and W = 48 px, that is +10 % on the width, which is 2.5× the tolerance.
   - The MEMS fingers (3-4 µm wide [P]) were 6-8× wider than M1 is expected to be, so the bias was hidden there.
2. **Three-stage focus (F1/F2/F3)** instead of L1 + L2. M1 is unresolvable at measurement magnification from an L1-level residual (see section 2).
3. **F1 runs at the 300 µm window view rather than the 120 µm view.**
   - At the start defocus, the band textures cannot be read, so band identification would fail before focusing.
   - The step boundaries are vertical, so S works at srot 0.
4. **Frame B is at a fresh site with the scan rotated by π.**
   - Rotating the scan swaps rising and falling edges in time, so any scan-direction lag or asymmetric rim cancels in the mean.
   - This is used as the G8 cross-check. Closure (W + G = p) is automatic when W and G come from the same edges, so it only checks segmentation.
5. **Manual contrast/brightness (M0).** The auto procedures are locked, and the playbook does not set these controls.

**Pipeline:**

**M0. Contrast and brightness (at most 3 writes per run).**
- After the map, if > 1 % of pixels are saturated at either end, lower contrast by 5 units.
- If the 1-99 percentile span is < 25 % of full scale, raise contrast by 5 units and recentre brightness.
- Re-check (free) at every new magnification, and adjust only on failure. The control units and linearity are [G].

**M1. Band identification (step 3 frame, srot 0, rot 0, tilt 0).**
1. Crop the window bounding box.
2. Remove thin outlines first: any bright structure ≤ 3 px wide around the window perimeter [P fix]. A low cutoff once shifted a band centre by 14 µm [P].
3. Per column, compute the texture energies Tx = mean |∂I/∂x| and Ty = mean |∂I/∂y| over the middle 60 % of rows.
4. Split the window into five equal segments of width W_win/5. Snap each boundary to the nearest brightness or texture step within ±3 µm.
5. Label each segment H (Ty/Tx > 1.5), V (Tx/Ty > 1.5) or E (both < 2× the noise floor).
6. Aliasing keeps the orientation of axis-aligned line patterns, so labels stay valid even if the tracks are under-resolved.
7. **Orientation proof (all three must hold):**
   - G2: readouts rot ≈ 0 and srot ≈ 0.
   - The sequence reads H, V, H, V, E from left to right. H, V, H, V, ? is also accepted if M1 alone is under-resolved; step 4 then decides.
   - W_win is 240 ± 12 µm and each segment is 48 ± 3 µm.
8. If the sequence reads E, V, H, V, H, the view is turned 180°: re-set rot, wait one frame, and repeat.

**M2. Identity re-check at the 120 µm view (step 4).**
- The band is 48 ± 2 µm wide (410 px).
- To its left: the window edge, then textureless passivation.
- To its right: V texture (M2).
- Inside: H texture, or flat if under-resolved. If flat, confirm M1 at step 5's 30 µm frame.
- Re-centre on the midpoint of the two band edges.

**M3. Geometry readouts.**
- One frame after the last change, read tilt, rot, srot and pixel.
- Require |tilt| ≤ 0.02 rad and |rot| ≤ 0.02 rad. srot must be within 0.02 rad of its target, compared modulo 2π.

**M4. Profile (every frame from step 5 on).**
1. Fit the track angle by maximising the variance of the column-mean profile under row shear over ±3°. Use 0.02° steps followed by a parabola, giving ±0.05° accuracy.
2. Shear the rows by sub-pixel linear interpolation.
3. Average rows 40-727 (688 rows) into P(x). Also form the top-half and bottom-half profiles P₁ and P₂ for the noise estimate.
4. At 512x384 (focus frames only), first decimate to native resolution: 2×2 block mean.

**M5. Coarse period and width (F2 frames at 30 µm).**
1. Compute the autocorrelation of P after a high-pass filter: subtract a running mean of width 5·p.
2. Take candidate peaks and apply the anti-harmonic rule: keep the longest period whose harmonic family is present [P rule from the grating].
3. Refine p with a parabola on the peak.
4. Estimate d1 from the DoG edge pairs (M7).
5. Measurement field: hfw_m = 21.3·d1 (W = 48 px).
   - If that holds fewer than 8 periods, use hfw_m = min(8·p1, 25.6·d1). This keeps W ≥ 40 px and accepts ≥ 6 periods.
   - Clamp to 3-30 µm, and keep mag within the schema maximum.
6. If no period is found at 30 µm (prominence < 5) but texture is present, zoom to 8 µm and repeat F2 (+6 writes, +10 s).

**M6. Polarity.** Decide which phase of the profile is the track.
- Cue (a): the phase with the higher plateau is metal [G; consistent with pads being bright [P]].
- Cue (b): fit the rim-box model under both phase hypotheses. The rims belong inside the raised feature, so choose the lower χ².
- If (a) and (b) agree and the plateau difference is > 3 SE: accept.
- Otherwise switch the detector to BSE at site A (1-2 writes). There material contrast decides (metal brighter [G]), and BSE becomes the measurement detector.
- The polarity of each setting is also fixed offline (T3). The live cues only guard against surprises.

**M7. Edge candidates.**
- Convolve P with a derivative-of-Gaussian kernel (σ_d = 1.5 px).
- Take extrema above 4× the derivative noise, where the noise is estimated from P₁ − P₂.
- Pair them into tracks: a rising edge followed by a falling edge, with polarity applied.

**M8. Rim-box edge model**, fitted per track on the window from mid-gap to mid-gap.
- I(x) = B + (T − B)·[Φ((x−e_L)/σ) − Φ((x−e_R)/σ)] + A·[Φ((x−e_L)/σ) − Φ((x−e_L−r)/σ) + Φ((x−e_R+r)/σ) − Φ((x−e_R)/σ)].
- Parameters: e_L, e_R, r ≥ 0, A, B, T, σ.
- Fitting: Levenberg-Marquardt (`scipy.optimize.least_squares`), initialised from M7. Fit once with a free σ per track, then refit with σ fixed to the frame median.
- Record per track:
  - W_out = e_R − e_L (default),
  - W_mid = W_out − r,
  - W_in = W_out − 2r,
  - raw half-maximum W_hm,
  - σ, χ²_red.
- With no rim (BSE), A → 0 and r → 0, so all conventions collapse to the 50 % step centre.

**M9. Selection.**
- Drop tracks whose edges are within 3σ + 5 px of the frame border.
- Drop fits with χ²_red > 3× the frame median, or with r > W/3.
- **Merged/split detector:**
  - flag any interval > 1.5× or < 0.5× the median;
  - flag a duty W/p outside 0.15-0.85;
  - flag a track count outside round(1024·pixel/p) ± 1;
  - flag a period from F2 (30 µm) and from the measurement frame that disagree by > 2 %.
- **Clustering:** sort the widths and split at the largest gap.
  - If both clusters have ≥ 3 tracks and their medians differ by > 10 %, report the larger cluster (more tracks over A + B together).
  - On a tie, report the cluster whose W + G matches the fundamental period [G]. Log it.
  - Otherwise use all tracks.

**M10. Convert.**
- w_i [m] = W_px · pixel_readout · cos(θ_skew) / cos(tilt_readout).
- 1/cos(tilt) applies because the width axis is world y. With |tilt| ≤ 0.02 rad the factor is ≤ 1.0002.
- Cross-check pixel_readout against hfw/1024 and 0.127/mag. Log any mismatch > 0.1 %; the readout wins.

**M11. Aggregate.**
- Per frame: the median of w_i, with SE = 1.4826·MAD/√n.
- Answer: the mean of A and B, with SE combined in quadrature.
- Typical count: 8-10 complete tracks per frame, so 16-20 tracks in total. The profile averages 688 rows.

**M12. Blur-invariance diagnostic** (free; uses the 4 F3 frames, whose σ differs).
- Regress W_out against σ. The intrinsic model should give a slope of about 0. Raw W_hm should show a slope of about +2.4 when the rim is narrow.
- If |slope_out·σ_A| > 1 % of W, report the value extrapolated to σ = 0 and lower the confidence.

**M13. Sanity before submit.**
- Assert 1e-8 < value < 1e-5 m and value < 0.85·p.
- Assert G9 (section 5).

## 4. Error budget

Reference case: W = 0.5 µm, pixel 10.4 nm, W = 48 px, tolerance 4 % = 20 nm = 1.9 px.

| Source | Size | Basis | vs tol. |
|---|---|---|---|
| Pixel scale (readout vs true) | ≤ 0.3 % | [G]; T7 checks it | small |
| Residual tilt (≤ 0.02 rad, world-y axis) | ≤ 0.02 % | cos; unzeroed start tilt would cost −7.7 % | small, guarded by G2 |
| Track skew after shear correction (±0.05°) | < 0.001 % | geometry | negligible |
| Random edge noise: about 0.1 px per edge per track, 0.14 px per width, over ~18 tracks | ~0.07 % | [G]: SNR of a 688-row average | small |
| Blur bias, intrinsic model, σ ≤ W/10 | ≤ 0.5 % | [G]; M12 checks it | small |
| Blur bias, raw half-max (not used) | +2.4σ ≈ +10 % at σ = 2 px | model arithmetic | would fail |
| **Edge convention (out vs mid vs in)** | r/W per step. MEMS: about 6 % at W = 3.1 µm [P]. M1: possibly 10-30 % [G] | rim width relative to a sub-µm track | **dominant; must be settled by T3** |
| Dose growth on a single fresh frame at 15 kV | unknown. MEMS: +15 % over repeated frames at 15 kV, 0 at 2.5 kV [P] | untested on asic | **settled by T4**; fresh sites limit it |
| Scan-direction asymmetry | cancelled to first order by the A/B mean (π rotation) | design | small |
| Stage drift during a 1.6 s frame | ≤ 0.2 % [G] | shows up as fitted skew | small |
| Width non-uniformity between tracks | absorbed by the median; CV logged | [G] | small unless bimodal |
| Wrong polarity (reporting the gap) | catastrophic | M6 with two cues plus BSE fallback | gated |
| Wrong band (M2 or empty) | catastrophic | M1/M2 orientation proofs | gated |

Once T3 and T4 are settled, the root-sum-square of the non-catastrophic terms is about 0.7 %, against a 4 % tolerance. That gives q ≈ 0.91 if q is linear [G]. The live risk is concentrated in the convention, the dose and identity, and each of those has a gate or an offline test.

## 5. Submit gates and fallbacks

The agent always submits. Gates decide only when to stop refining and which estimate to send.

| Gate | Pass condition (M1 values) | On failure (if t < 200 s and fewer than 2 repairs) |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | second align round. If the gun is < 50 % after 2 rounds, continue with 4× dwell |
| G2 geometry | \|tilt\| ≤ 0.02 rad, \|rot\| ≤ 0.02 rad, srot within 0.02 of its target (mod 2π), read one frame after each set | re-set, wait one frame, re-read (1 write) |
| G3 identity | M1 orientation proof; M2 neighbour check; band width 48 ± 2 µm; A and B both ≥ 2 µm inside the band; texture covers ≥ 80 % of the 30 µm frame | map recogniser retried once with the BSE detector; then take the leftmost fifth of the detected window at rot 0, confidence 0.3 |
| G4 sampling | W ≥ 40 px (target 48); ≥ 6 complete tracks per frame; 688 averaged rows | zoom in to restore 48 px, then F3 (4 frames) and re-measure at a fresh site |
| G5 sharpness | σ ≤ min(W/10, 3 px); S significance ≥ 10 | stigmation (step 7), then F3; then a fresh site |
| G6 stability | saturation < 1 %; `charging` readout off; mean brightness of A vs B differs < 5 %; skew of A vs B differs < 0.1° | M0 contrast fix; take a fresh frame C |
| G7 precision | combined SE ≤ 1 % of W (tol/4) | add frame C at a fresh site, srot π/2 (1-2 writes); answer = median of three |
| G8 cross-check | A vs B (π-rotated, different sites) within 1.33 % (tol/3); F2 vs measurement period within 2 %; W + G vs period within 1 %; M12 blur slope gives ≤ 1 % | frame C; answer = median of A, B, C. If the disagreement persists, submit with confidence 0.5 |
| G9 plausibility | inside 0.3-3× the offline M1 range from T0, and < 0.85·p | re-run M6 (polarity) and the M9 merged-track checks on the existing frames (free); one fresh frame |
| Merged-track | flags from M9 are absent | zoom 1.5×, F3, re-measure |
| Polarity | the two cues agree, plateau difference > 3 SE | BSE frame at the same site; BSE becomes the measurement detector |

**Locate failures:**
- Window not found on the map: try the other detector, then cutoffs 35/25/15 %, then the largest dim rectangular block wider than tall.
- No texture at 30 µm: zoom to 8 µm (M5).

**Submit ladder** (at the soft deadline of 200 s, at 130 writes, or when repairs are exhausted):
1. The gated mean of A and B.
2. Frame A alone, ungated.
3. The coarse width from the F2 frames at 30 µm (requires ≥ 15 px per track there, with the same model).
4. The M1 width at the 120 µm view, if resolved.
5. The median of the offline sandbox M1 range (T0).

Hard deadline 420 s: submit whatever rung is reached. `submit` is never auto-retried. On a timeout, read the run status first.

**Confidence** is the weighted fraction of gates passed: identity, polarity and G8 weigh 3×. It is calibrated offline and never blocks a submit.

## 6. Offline validation

Everything runs in the sandbox on dev seeds 1-4, 6 and 7, starting from `apply_challenge_start(inst, "um-asic-m1-width")`. Every frame and readout is recorded into a replay corpus, and all image code is tested on replays. The fake instrument is not used for width: it draws features about 10 % wider than its own truth [F].

| Test | What | Pass |
|---|---|---|
| T0 range | Track width on each seed from sandbox close-ups after the autos (autoFocus, autoStig), at 2 magnifications. Also measure Langa's `6_m1.png` if the zip is available. | Replaces the [G] range in section 1 and sets G9 |
| T1 unit tests | Synthetic profiles from the M8 model with σ = 0.5-4 px, r = 0-8 px, SNR 5-50, skew ±3°. Synthetic merged and split tracks. A 180°-rotated window that must fail the orientation proof. | e recovered within 0.1 px; skew within 0.05°; merged/split detected 100 %; rotated window rejected |
| T2 band ID | Band ID from all 5 asic challenge start states × 6 seeds, including at the 2.5 kV start | 30/30 correct band and side, checked against the SAM geometry files and by eye |
| T3 convention and setting | At one site per seed: W_out, W_mid, W_in at 15 kV ETD, 8 kV ETD, 2.5 kV ETD and 5 kV BSE, each at 2 magnifications (W = 30 and 60 px). Also the M12 slope on 4 defocused frames. Also polarity per setting. | The chosen convention and setting are the ones whose value is invariant across kV/detector and magnification within 1 %, and whose blur slope is about 0. Ties go to the playbook default (15 kV ETD). Record the alternative for operator 2 |
| T4 dose | 10 frames on one site at the measurement settings, for each candidate setting | width drift < 0.3 % per frame at the chosen setting, otherwise switch setting |
| T5 rotation and site | Image shift of the band edges on srot 0 → π/2 → 3π/2; stage-offset sign test at srot π/2 | shift < 1 µm; offsets land within 0.5 µm |
| T6 scale | 5 µm stage shift at measurement magnification, cross-correlated; srot 0 vs π/2 period on the same tracks | pixel_readout agrees within 0.3 %; isotropy within 0.3 % |
| T7 focus | F1 → F2 → F3 residual against autoFocus on 6 seeds | ≤ 1.5 µm after F3; σ ≤ W/10 in ≥ 5 of 6 without stigmation |
| T8 dry runs | Full pipeline from the challenge start state on 6 seeds, no submit | 6/6 within 2 % (tol/2) of the T0/T3 reference; all gates pass; median time ≤ 120 s and max ≤ 200 s; writes ≤ 90; 0 touch alarms |
| T9 holdout | One untouched run each on seeds 5 and 10 after everything is frozen | within 2 % of their autos-based reference; otherwise do not go live |

Go-live requires T1-T9 to pass and team agreement, then `--live --i-mean-it` and both prompts. The sandbox has dust and the scored specimens do not, so the sandbox is the harder case.

## 7. Open questions

**Sandbox experiments still needed:**
- **Edge convention** for top-down tracks: outer rim edge, rim centre or inner edge (T3). This is the largest open risk. It is also the pre-registered switch for a second operator, who would use W_mid with no code change.
- **Measurement setting:** 15 kV ETD, 5 kV BSE or 2.5 kV ETD. Rim width, dose growth at 15 kV on asic, and polarity per setting (T3, T4). The 15 kV map at mag 100 was never run live; T2 covers it.
- **Width range and uniformity:** the actual M1 width range per seed, and whether all M1 tracks in a band share one width. Power rails or alternating widths would change the M9 rule (T0).
- **Rotation and site:** whether srot rotates about the image centre (T5), and how long the stage takes to turn by 3.7 rad and level from tilt 0.39 rad.
- **Writes:** whether a multi-control set costs one write.
- **Instrument limits and behaviour:**
  - the maximum mag in the schema (≥ 24 000 is needed for W = 0.25 µm);
  - contrast/brightness units and linearity;
  - whether `wobble` must be on for `apMeta` to be live.
- **Rules:** the fair-use reading of the team hedge (organisers).

**Guesses this plan depends on:**
- The 0.25-1.0 µm range.
- Metal is bright.
- Blur diameter ≈ 0.01 × defocus.
- F1/F2/F3 residuals of 30/5/1 µm.
- Centring the focus search on wd.
- About 1.5 s per write cycle.
- Edge noise of about 0.1 px.
- Pixel scale within 0.3 %.
- q linear in error.
- Map frame centres at (0, ±0.3 mm).
- Contrast steps of 5 units.
- The rim-box model describes the simulator's edges.
