# um-tilt-height: true base-to-top height of a comb electrode finger, from the projected sidewall at two stage tilts

Evidence tags follow the playbook. **[P]** means measured live in the previous sandbox logs. **[F]** means seen only on the fake instrument. **[G]** means a guess that must be checked offline before the scored run.

## 1. What is measured

**Measurand.** The vertical extent *h* of one comb electrode finger, in metres. It is the true height perpendicular to the specimen plane, not the projected length.
- **Top:** the line where a long sidewall of the finger meets the finger's top surface.
- **Base:** the line where that same sidewall meets the trench floor.
- The brief says "an electrode finger" with no type restriction, so moving and fixed fingers both qualify. Both are cut from the same device layer, so they should have equal height [G]; this is checked offline in §6.

**What the measurement sees.** Tilting the stage by θ about an axis parallel to the fingers turns each long sidewall that faces the viewer into a bright band in the image.
- The band has width *h*·sinθ along the projected vertical direction.
- On one side of the band is the finger's top surface. On the other side is the dark trench floor, followed by the top edge of the neighbouring structure.

**Edge convention (primary)** [G]:
- *Top* = the steepest-gradient point between the top-surface plateau and the bright rim and wall band.
- *Base* = the steepest-gradient point between the wall band and the floor.
- Two alternates are also computed and logged at both tilts: rim peak, and half-maximum points.
- The final estimator (two-tilt slope, §3 step 8) cancels any tilt-independent offset in the convention. It also cancels most of any wall taper. This is why two tilts are used.

**If the base is stepped** (an undercut shadow line, or a second step below the wall, e.g. a pedestal or exposed buried oxide): *base* is the end of this finger's own bright wall band, i.e. the first transition. The second transition is logged as an alternative, and the question is listed in §7.

**Expected range.** No measured height exists anywhere in the lessons: no geometry fit, no repeat after the sandbox autos, and no trustworthy fake.
- Prior: 2-30 µm, typical of SOI device layers [G].
- Plausibility window: 1-60 µm [G].
- Geometry context from the lessons:
  - finger width 3.1-4.3 µm [P];
  - narrow gap 1.6-2.6 µm [P];
  - moving-finger pitch 13.5-20.0 µm [P];
  - wide gap = pitch − 2·width − narrow gap = 4.2 µm (seed 3), 4.7 µm (seed 4), 10.8 µm (seed 2). These are derived from the [P] values.
- "Side walls visible at 0.5 rad" in 120-240 µm views [P] only implies *h* ≳ 0.3 µm.

**Tolerance.** 3 % relative: 0.06 µm at h = 2 µm, 0.30 µm at 10 µm, 0.90 µm at 30 µm. Design target: total error ≤ 0.75 % (tol/4).

## 2. Instrument plan

Tier C: target submit ≤ 180 s, soft deadline 270 s, hard deadline 420 s, absolute 540 s. Writes: plan about 65, stop optional refinement at 130, never above 175 before submit. No LLM on the critical path.

**Geometry used throughout.** The view rule measured on seed 6 [P] is image = R(srot)·squash_y(cos tilt)·R(rot)·(world + stage) + slide. From it:
- With **rot = 0**, the tilt axis is world x, which is the finger direction. At srot = 0, rot = 0 the fingers are horizontal [P].
- Long sidewalls therefore project as bands along pre-srot y.
- With **srot = π/2**, that direction becomes image x, the fast scan axis. Band edges are then vertical lines, which suits both the row-split sharpness score S and row-averaged profiles.
- The tilt slide is 84.5 µm·sinθ along pre-srot y [P]: 20.9 µm at 0.25 rad, 36.8 µm at 0.45 rad.
- If the slide comes from the surface sitting 84.5 µm off the tilt axis, focus also moves by 84.5 µm·(1 − cosθ): 2.6 µm at 0.25 rad, 8.4 µm at 0.45 rad [G].

| # | Step | Settings | Writes | Time |
|---|---|---|---|---|
| 0 | Normalise | Read schema, `vacuum`, `beam`, `wd`, `wdMin`, `touchAlarm`, `frameTime`. One set: tilt 0, rot 0, srot 0, bsX = bsY = 0, hv 2500, detector etd, res 512x384, dwell 6e-7, mag 100 (hfw 1.27 mm, pixel 1.24 µm). Spot stays at 6 [G]. Read `touchAlarm` after the set. | 1-2 | 5 s |
| 1 | Column align | Playbook §4: gun parabola on log transmission (2 rounds allowed from 4 %), then aperture and stig-centre trilateration with a one-frame wait before every panel read [P]. Gate G1. | ≤ 25 | 20-25 s |
| 1b | Levels | One frame. Set brightness and contrast so the 1st and 99th percentiles fall at 5 % and 95 % of range. Linear model fitted offline [G]. | 1-2 | 2 s |
| 2 | Map | 2 frames at mag 100, stage (0, ±0.3 mm) [G]. Comb recogniser: densest patch of horizontal parallel lines filling the upper, middle and lower thirds [P]. | 2 | 6 s |
| 3 | Approach + L1 focus | Move to comb centre, mag 1058 (hfw 120 µm, pixel 117 nm), **srot = π/2**, all in one set. L1: 5 frames over stage.wd ± 300 µm [G], then 3 + 3, vertex from all readings [P]. Frames 512x384, dwell 6e-7. Fine-centre on the comb. | 13 | 15 s |
| 4 | Untilted geometry | Same 120 µm view, one frame at 1024x768, dwell 1.5e-6 (about 1.2 s). Outputs: pitch P₀ (comb fit over about 8 motifs), w₀, narrow and wide gaps, finger angle α_f, arm detection, and clearance *s* for every long wall (§3 step 2). If \|α_f\| > 0.05 rad, set rot = −α_f (1 write) [G]. | 0-1 | 3 s |
| 5a | Tilt A, coarse | Tilt **θ_A = 0.25 rad** and pre-compensate the predicted slide with a stage move from the inverted view rule. One set if a multi-control set is one write [G]. Read `touchAlarm` and `wd`. One frame at 120 µm, 1024x768, dwell 1e-6. Outputs: tilt check from P_A/P₀, visible wall side, occlusion test, h_coarse. | 1-2 | 4 s |
| 5b | Tilt A, fine | Centre the chosen wall band at u = 512. Zoom to hfw_meas from §3 step 4, typically 15-30 µm (mag 4200-8500, pixel 15-29 nm). 1 write. | 1 | 2 s |
| 5c | Focus at tilt A | 5 frames at 512x384, dwell 1e-6. Focus runs from f_top,pred − 4 µm to f_base,pred + 4 µm, where f_top,pred = f_L1 + eucentric shift [G] and f_base,pred = f_top,pred + h_coarse·cosθ (sign [G]). Fit σ² parabolas for the top edge and the base edge, then set focus to their midpoint. | 6 | 6 s |
| 5d | Measure at tilt A | 2 frames at 1024x768, dwell 2e-6 (about 1.6 s each). The second frame is free (acquire only). | 0 | 4 s |
| 6 | Tilt B | **θ_B = min(0.45, atan(0.75·s/h_A))**. Never above the start tilt 0.4755. Repeat 5a-5d: slide increment 84.5 µm·(sinθ_B − sinθ_A), eucentric focus increment from the same rule. | 9-10 | 18 s |
| 7 | Compute, gates, submit | §3 steps 7-9, §5. The orchestrator submits. | 1 | 1 s |
| | **Total nominal** | | **≈ 62-70** | **≈ 105 s** |

**Expected live time.** About 130-160 s once request overhead is included (lessons: MEMS pitch runs end to end in 70-73 s [P]). Score factor about 0.74.

**Settings fixed for this challenge:**
- 2.5 kV ETD. This is the playbook soimems state: no finger growth over 6 frames at 2.5 kV [P]; BSE made pads outshine the comb [P]; the edges are thin at low kV [P]. The 2.5 kV beam was never run live for height [P], so §6 tests it.
- No frame averaging beyond 2 frames. Row averaging along the finger replaces it: 768 rows correspond to 11-22 µm of finger length.
- Safety rules:
  - `wd` is never changed.
  - Tilt is never above 0.4755.
  - `touchAlarm` is read after every tilt or stage write.
  - If it fires, set tilt back to the last safe value at once and continue with the data in hand.

## 3. Measurement algorithm

**Deviations from the playbook, and why:**
1. **Measured tilted** (θ_A = 0.25, θ_B ≤ 0.45), because a top-down view has no height. Stage 0 still zeros everything for locate, because the recognisers were only proven untilted [P].
2. **srot = π/2 and rot = 0 during measurement**, so the projected vertical lies along image x.
3. **No cos(skew) factor** (playbook §7.3). The base corner sits exactly *h*·sinθ along the projected vertical d̂ from the top corner, whatever the in-plane wall angle. The quantity wanted is therefore the separation along d̂, not the perpendicular width (step 7).
4. **G2 tilt tolerance tightened from 0.02 rad to 1 mrad.** d(sinθ)/sinθ = cotθ·dθ = 2.07·dθ at 0.45 rad, so 0.02 rad would be a 4 % error.
5. **The band sampling minimum is raised from 40 px to 80 px at θ_A and 120 px at θ_B**, because two-tilt differencing amplifies noise by about 3×.
6. **Focus at mid-wall height, not at maximum S.** The top and base are h·cosθ apart in focus.
7. **Focus and measurement on the same wall**, not on a sacrificial site. At 2.5 kV six frames changed nothing [P]. Growth is policed by gate G6 instead.
8. **The playbook formula "height = projected / sin(tilt)" is kept only as a cross-check.** It is biased by any edge-convention offset or wall taper. The primary estimate is the two-tilt slope.

**OPM specialisation.**
- Orient: d̂ along image x.
- Profile: shear-corrected row average, in row bins.
- Estimator: the sub-pixel edge estimator. The period estimator is used only for P (tilt check).
- Formula: h = (Δ_B − Δ_A)/(sinθ_B − sinθ_A).

**Steps.**

1. **Pre-processing.**
   - Decimate frames acquired at 512x384 back to native resolution before computing S [G].
   - Measurement frames are native 1024x768.
   - Work in float, raw intensity, never a threshold mask (Otsu gave width +10-15 % [F]).

2. **Untilted geometry** (120 µm frame, fingers vertical).
   - Estimate the line angle to 0.05° by maximising profile variance over ±3°, then shear rows and average.
   - Take derivative-of-Gaussian (DoG, σ_d = 1.5 px) extrema to get all finger edges.
   - P₀: least-squares comb fit x_k = x₀ + k·P over same-type edges, with the anti-harmonic rule.
   - w₀, narrow gap g_n and wide gap g_w: medians.
   - For each long wall, the clearance *s* is the distance to the next top edge on that side, measured on a uniform segment at least 15 µm long.
   - **Arm check** (seeds 3 and 7 have thin arms under the fingers [P]): flag any gap containing an extra edge pair narrower than 0.5·w₀. Walls facing a flagged gap are excluded, or the affected rows are dropped.

3. **Visible side and site choice** (θ_A frame at 120 µm).
   - For each finger, test both sides for a band of width ≥ 3 px that is brighter than both the top plateau and the floor. All fingers must agree on the side (gate G3). This fixes the sign σ_t empirically.
   - Candidate walls: visible-side long walls. Half the fingers present their wide-gap wall [P geometry].
   - Choose the visible wall with the largest clearance *s* near centre. This is usually a wide-gap wall; it may be the outermost finger if that wall faces open space.
   - Occlusion test: the floor strip between the band end and the next top edge must be ≥ 8 px wide, with mean level below 0.7 of the band level. Geometry predicts a strip width of (s − h·tanθ)·cosθ; the base is visible only if h ≤ s/tanθ, which is 3.92·s at 0.25 rad and 2.07·s at 0.45 rad.
   - **h_coarse** = band·pixel/sinθ.
   - If occluded, record the lower bound h_lb = s/tanθ.

4. **Measurement field.**
   - L = w₀ + min(s, h_coarse·tanθ + 2 µm).
   - hfw_meas = clamp(max(2.0·L, 2.2·h_coarse·sinθ), 15 µm, 60 µm).
   - If the band would then be under 80 px, use hfw = max(1.3·L, 15 µm).
   - Seed 4 at h = 10 µm [G]: hfw 15.6 µm, pixel 15.2 nm, band 163 px at 0.25 rad and 286 px at 0.45 rad.
   - Seed 2: hfw 28 µm, band 89 px and 157 px.

5. **Focus on the tilted wall.**
   - In each sweep frame, fit σ (blur) of the top edge and of the base edge separately: erf fit over ±6 px.
   - Fit σ² against focus with a parabola for each edge. The vertices are v_top and v_base.
   - Set focus to (v_top + v_base)/2. Each edge is then defocused by about h·cosθ/2, roughly 45 nm blur at h = 10 µm [G], which is symmetric and nearly unbiased.
   - By-product cross-check: **h_focus** = (v_base − v_top)/cosθ [G]. Units and sign of `focus` are to be confirmed (§7).
   - Columns are at equal height along the tilt axis, so every row of the wall is equally in focus.
   - Optional stigmation: only if both σ values exceed 2 px at the vertex. Probe `stigX` and `stigY` at ±0.15, 4 writes, x-blur only (playbook §6).

6. **Edge positions per row bin** (measurement frames).
   - Split the 768 rows into 24 bins of 32 rows. Shear each bin by the fitted line angle and average.
   - Primary: DoG extremum (σ_d = 1.5 px) inside a window predicted from h_coarse, refined by a local erf fit (±6 px) on each transition. This gives x_top and x_base.
   - Secondary, a piecewise model fit to the window [x_top − 15 px, x_base + min(floor, 15 px)]:
     - top plateau T;
     - a Gaussian rim at the top corner;
     - a linear wall level W plus a slope term;
     - floor level F;
     - the whole convolved with a Gaussian of width σ.
   - The primary and secondary must agree within 0.5 px.
   - Also log the rim-peak and half-maximum variants of both edges.
   - Reject a bin if its floor strip shows an extra edge with amplitude above 30 % of the base edge (an arm), or if its Δ is more than 3 MAD from the median.

7. **Projected height per tilt.**
   - For each bin, Δx = x_base − x_top in px.
   - Line direction from a linear fit of x_top against row: angle γ from vertical, edge normal n.
   - d̂ = R(srot_readout)·(0, σ_t), taken from the readouts after a one-frame wait.
   - Separation along d̂: Δ = Δx·cosγ·pixel / |n·d̂|. At srot = π/2 exactly this reduces to Δx·pixel.
   - pixel = the `pixel` readout taken one frame after the last mag change, cross-checked against hfw/1024 and 0.127/mag. The readout wins if they differ.
   - Per tilt: Δ = median over bins and over walls (≥ 1, usually 1-3). Standard error = 1.4826·MAD/√n.
   - If G6 passes, average the two frames.
   - Single-tilt height: h_k = Δ_k / sinθ_k, with θ_k = the tilt readout.

8. **Combine.**
   - Model: Δ(θ) = c + d·cosθ + h·sinθ, where c is the edge-convention offset and d is taper or foot.
   - **Primary: h₂ = (Δ_B − Δ_A)/(sinθ_B − sinθ_A).** It removes c exactly and leaves 0.364·d at (0.25, 0.45).
   - h₂ is used only if sinθ_B − sinθ_A ≥ 0.15, i.e. θ_B ≥ 0.40.
   - If the tilt spacing is too small, choose the convention variant k (out, peak, in) that minimises |h_A^k − h_B^k| and use the inverse-variance mean of h_A^k and h_B^k.
   - Apparent offset c = (h_A − h_B)/(1/sinθ_A − 1/sinθ_B) is logged as a diagnostic.

9. **Output.**
   - value = h in metres, asserted to lie in 1e-6 to 6e-5.
   - Log every variant (h₂, h_A, h_B, h_focus, and all three edge conventions) so a second operator can switch convention without new code.

## 4. Error budget

Assumptions: h = 10 µm, θ_A = 0.25, θ_B = 0.45, hfw 20 µm (pixel 19.5 nm), bands 127 px and 223 px.

| Source | Size | Effect on single-tilt h_B | Effect on two-tilt h₂ |
|---|---|---|---|
| Pixel scale (readout vs real) | ≤ 0.1-0.3 % [G, stage-shift test §6] | 0.1-0.3 % | 0.1-0.3 % |
| Tilt readout offset (common), 1 mrad | | 0.21 % | 0.04 % |
| Tilt readout, independent 1 mrad at each tilt | | 0.21 % | 0.7 % |
| d̂ direction or line angle (srot error 0.01 rad, γ < 1°) | second order | < 0.05 % | < 0.05 % |
| Edge noise after 24 bins × 1-3 walls (≈ 0.15 px on Δ) | | 0.07 % | 0.25 % |
| Edge-convention offset c (rim, up to ±2 px) [G] | | ±0.9 % (±1.6 % at θ_A) | 0 (cancels) |
| Wall taper 1° (d = 0.17 µm) [G] | | +3.6 % | −0.6 % |
| Asymmetric blur at top and base (≤ 0.5 px) | | 0.2 % | 0.6 % |
| Drift between frames (gate < 0.5 px) | | 0.2 % | 0.4 % |
| Dose growth at 2.5 kV | no change over 6 frames [P] | < 0.1 % | < 0.1 % |
| Arm or occluded base taken as the base | gross, 10-50 % | caught by G4, G8 | caught by G4, G8 |
| Base definition (undercut or step) | unknown | §7 | §7 |
| **RSS, no taper** | | ≈ 1.0 % | ≈ 1.1 % |
| **RSS, 1° taper** | | ≈ 3.7 % (fails) | ≈ 1.3 % |

Two conclusions follow:
- The single-tilt answer is safe only if the sim's walls are vertical and the convention offset is small. Both are testable offline (§6).
- The two-tilt answer stays inside tol/2 under both assumptions. It is therefore primary, at a cost of about 18 s, which is about 3.6 % of the score.

## 5. Submit gates and fallbacks

**Gates.**

| Gate | Pass condition | On failure |
|---|---|---|
| G1 beam | Transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | Second round. If the gun is still below 50 %, continue with 4× dwell |
| G2 geometry | Tilt readout = set value ± 1 mrad. srot = π/2 ± 0.01. Fingers within 0.05 rad of the tilt axis. Tilt check: \|P_θ/P₀ − cosθ\| ≤ 0.2 % | Re-read after a one-frame wait. If the cos check fails, use θ_eff = acos(P_θ/P₀), flag, and lower confidence |
| G3 identity | Comb recognised (three-thirds rule). ≥ 3 parallel fingers with widths within 20 % of each other. Alternating narrow and wide gaps. Same visible side on every finger | Re-detect at 120 µm. If still failing, recogniser fallback (playbook §5) |
| G4 sampling and visibility | Band ≥ 80 px (θ_A) and ≥ 120 px (θ_B). Floor strip ≥ 8 px and within 4 px of (s − h·tanθ)·cosθ. ≥ 12 of 24 bins valid | See the occlusion actions below |
| G5 sharpness | σ_top and σ_base ≤ 2.5 px each and ≤ band/30. S significance ≥ 10 | Re-sweep focus with half the span (5 writes). Stigmate if both σ > 2 px |
| G6 stability | Two frames: Δ agrees within 0.5 px, mean brightness change < 5 %, shift < 1 px, ROI saturation < 1 %, no touch alarm | Saturated: contrast down one step (1 write). Growth: use the first frame only |
| G7 precision | SE(h) ≤ 0.75 % | Add a third frame (free), or add a wall |
| G8 cross-checks | h_A and h_B agree within 1.5 %. h₂ and h_B agree within 1.5 %. Walls agree within 1 %. Top-to-top distance across the gap = s·cosθ within 1 %. h_focus within max(25 %, 2.5 µm) | See the policy below |
| G9 plausibility | 1 µm ≤ h ≤ 60 µm. h ≤ s/tanθ_B | Investigate an arm or occlusion. If time is up, use the fallback ladder |

**Occlusion actions (G4).** At most 2 repairs, both before the soft deadline of 270 s.
1. Switch to the visible wall with the next-largest clearance. Options are the outermost finger, or the root region near a spine where the clearance is P − w. Move along the finger, which is the tilt axis, so height and focus do not change. Cost: 1-2 writes, 4 s.
2. Lower the tilt to θ = atan(0.7·s/h_lb). Never go below 0.10 rad: at 0.10 the band is 0.10·h, and the minimum band rises to ≥ 60 px. Then take the second tilt at the largest value that leaves the base visible.

**Policy.**
- If G1-G9 all pass, submit h₂ immediately.
- If G8 fails only on h_A vs h_B (a convention offset or taper), submit h₂. The disagreement is exactly what h₂ removes. Require SE(h₂) ≤ 1 %.
- If G8 fails because of h_focus alone, submit anyway and lower confidence. h_focus rests on [G] assumptions.
- Time rule: if t > 200 s after tilt A, skip tilt B. Submit h_A using the convention that the offline tests (§6) found unbiased.

**Fallback ladder** (submit the first available; never withhold an answer):
1. Two-tilt h₂, gated.
2. Single-tilt h_B or h_A with the best convention k, from the tilt that had a visible floor.
3. Coarse h from the 120 µm tilted frame, band/sinθ.
4. h_focus.
5. 1.15·h_lb from the occluded band [G].
6. 10 µm [G], used only if nothing at all was measured.

**Confidence.** A weighted fraction of gates passed, calibrated offline. It never blocks the submit.

## 6. Offline validation

**A. Synthetic renderer (no sandbox).** Write our own renderer; the team fake's tilt model is wrong [P].
- Scene: a 2.5D extruded comb with height h, taper φ, a top rim, and optional arms under the fingers.
- Projection: the measured view rule [P] plus a z·sinθ term. Occlusion by ray casting.
- Imaging: Gaussian blur that grows with defocus, and shot noise.
- Sweep: h 2-40 µm, φ ±2°, rim 0-3 px, σ 0.5-3 px, gaps of seeds 2, 3 and 4.
- Pass criteria:
  - |bias of h₂| ≤ 0.5 %;
  - SE matches the observed scatter within a factor of 1.5;
  - the occlusion test and arm rejection catch 100 % of the cases built to break them.

**B. Instrument behaviour (sandbox, soimems dev seeds 1-4, 6, 7; never seeds 5 or 10).** Each item settles one [G]:
- Visible-wall sign σ_t as a function of the tilt sign and rot.
- Slide direction and size: 84.5 µm·sinθ.
- Focus change on tilting (eucentric prediction).
- The stage-move inverse of the view rule at nonzero tilt, rot and srot: is the stage frame the specimen frame?
- Whether a multi-control set costs one write.
- Tilt readout against the cos check from P to 1 mrad.
- Scale: a 20 µm stage-shift cross-correlation, within 0.3 % of the `pixel` readout.
- Brightness and contrast level model.
- Touch-alarm behaviour when tilting up to 0.4755 at the challenge wd.

**C. Reference height per dev seed (still not ground truth).** Use the sandbox autos for focus and stigmation.
- Take a tilt series at 0.10, 0.15, …, 0.45 rad. Fit Δ(θ) = c + d·cosθ + h·sinθ, with residuals ≤ 0.3 px.
- Fit at several sites: a wide-gap wall, an outer finger, the moving-body edge, the far wall of an etch hole, an anchor edge.
- Repeat at rot = 0 and rot = π, which shows opposite walls of the same finger.
- Repeat at 2.5, 8 and 15 kV ETD and 5 kV BSE. The geometry should be invariant; the look is not [P].
- Repeat at two magnifications.
- Outputs:
  - a reference h_ref per seed;
  - whether walls are vertical (d ≈ 0);
  - whether the fingers, body and anchors share one height, which decides whether the fallback sites are valid;
  - which edge convention is unbiased (c ≈ 0).

**D. End-to-end replays.** Use `apply_challenge_start` on dev seeds 1-4, 6, 7, saving every frame and readout into the replay corpus. Go-live criteria:
- h₂ within 1.5 % (tol/2) of h_ref on 6 of 6 seeds;
- all gates pass;
- t ≤ 180 s;
- ≤ 100 writes;
- zero touch alarms;
- occluded and arm cases on seeds 3 and 7 handled by the ladder without a gross error.

Then run one untouched check on holdout seeds 5 and 10. A scored run needs team agreement, `--live --i-mean-it`, and both prompts.

## 7. Open questions

1. **Base definition.** Does the sim render released fingers with an undercut or a visible step below the wall, i.e. a gap to the handle wafer? If so, is "base" the device-layer bottom or the floor? The tilt series in §6C will show whether a second transition exists.
2. **Wall taper.** Are the sim's walls vertical? If d ≈ 0 and c ≈ 0, the single-tilt answer is sufficient, and dropping tilt B saves about 18 s (about 3.6 % of the score).
3. **Typical h against the wide gap.** How often is the base occluded at 0.45 rad (h > 2.07·g_w), and is θ_A = 0.25 the best first tilt, or would 0.45 first be better?
4. **Sign conventions:**
   - σ_t, which side's walls are visible;
   - the direction of the slide;
   - the focus change on tilting;
   - the sign and units of `focus` against height, which h_focus depends on.
5. **Tilt readout accuracy.** Does the tilt readout equal the rendered tilt to 1 mrad, and is the stage-translation frame the specimen frame, as the view rule implies?
6. **Arms on seeds 3 and 7.** At what height do they sit, and how do they appear in the tilted floor strip?
7. **2.5 kV for height.** Is the wall-to-floor contrast at 2.5 kV ETD strong enough (floor shadowing), compared with the 7 kV start? Is there any dose growth on tilted walls?
8. **Touch-alarm model.** Does the alarm depend on tilt at an off-centre stage position (start stageX −0.376 mm)?
9. **Team hedge.** Organiser confirmation that a second operator may run a pre-registered alternative convention, e.g. the single-tilt rim-peak value [G].
