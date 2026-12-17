# um-pic-cladding: ratio of the cladding-window oxide wall height to the SiN waveguide block height, both measured from the buried-oxide floor (dimensionless)

Evidence tags as in the playbook: **[P]** measured live in the previous sandbox, **[F]** seen only on the fake instrument, **[G]** guess, to be checked offline before the scored run.

## 1. What is measured

**Measurand.** The answer is R = h_O / h_S, a bare ratio.

- **h_O** is the vertical height of the cladding-oxide wall that bounds the cladding window. It runs from the window floor, which is the buried oxide (BOX), up to the top surface of the cladding.
- **h_S** is the vertical height of the silicon-nitride waveguide block inside the same window. It runs from the same BOX floor up to the block's top surface.
- Both feet sit on the one BOX floor, so the floor is the common base. Which material is which:
  - The oxide step is at the window boundary.
  - The nitride step is at the boundary of the block inside the window.
  - Swapping them inverts the answer, so identity is gated (G3).
- **Which edges.**
  - Each height runs from the geometric top edge (where the top surface meets the wall face) to the geometric foot (where the wall face meets the floor).
  - Both are measured on straight walls parallel to the block's long axis.
  - The tapered ends of the block are excluded. The lessons' nitride label covers "block and tapers" [P].
  - Heights are full step heights. Nothing is taken at mid-height.
- **Edge convention** [G, refined in section 3].
  - Each wall's boundary positions come from a blurred piecewise step-plus-rim model fit, not from threshold crossings.
  - The remaining convention bias is removed to first order by subtracting the same wall's top-down (tilt 0) band.
  - E_out, E_pk and E_in are also logged at every boundary, as the playbook requires (7.5), so a second operator can switch convention without new code.

**Expected range.** Nothing was ever measured on this target. The lessons give only a recogniser that found the window live at 1.5 kV on seed 4 [P], and flat masks with no heights [P].
- h_S is assumed 0.2–0.8 µm and h_O 1–3 µm, which gives R ≈ 1.5–6 [G, typical SiN photonics stacks].
- R < 1 is not excluded.
- Until offline sandbox data exists, the plausibility window is 0.3–10 [G]. After the offline runs it becomes 0.3–3× the dev-seed range (playbook G9).

**Tolerance.** 4 % relative on R. There is no tolerance in metres, because pixel size and sin(tilt) cancel in the ratio.
- In practice the error budget is on the SiN band, the smaller of the two.
- At the planned sampling the projected SiN band is about 60 px. There, 4 % is 2.4 px of band error, and the design target (tol/4 = 1 %) is 0.6 px.
- With h_S = 0.3 µm [G], 4 % is 12 nm of true height.

## 2. Instrument plan

**Physics used** [P, measured view rule on soimems seed 6]: image = R(srot) · squash_y(cos θ) · R(rot) · (world + stage) + slide.

- A point at height z is displaced along the pre-srot y axis by z·sin θ.
- A wall parallel to the pre-srot x axis that faces the viewer therefore shows a face band of width h·sin θ along pre-srot y.
- With srot = +π/2 that band lies along image x, the fast-scan axis, and the wall edges are vertical in the image. That is the orientation the row-split sharpness score needs [P].
- One frame contains one oxide wall and one nitride wall facing the same way:
  - the window wall on the far side of the block from the viewer, whose face points toward the viewer;
  - the block's long wall on the viewer side.
  - The other two walls are hidden and appear only as occluding top edges.

**Fixed settings for the whole run.**

| Setting | Value | Reason |
|---|---|---|
| hv, detector | 1.5 kV, ETD (photonic canonical) | Only setting with flat brightness over 8 frames [P] |
| Measurement tilt | θ_m = 0.40 rad, ≤ start tilt 0.405 (playbook safety rule [G]) | sin = 0.389, cos = 0.921 |
| wd | never changed | safety |
| spot | start value 7 for align and map | Spot 4 for fine frames is an offline A/B test [G], adopted only if it lowers edge σ without SNR loss |
| Map and focus frames | res 512x384, dwell 6e-7 | Fast |
| Measurement frames | res 1024x768, dwell 1.5e-6 (frame ≈ 1.2 s), one frame per site, no averaging on one site (charging) | Full native resolution |

- Changing hv shifts the image by up to 3 µm [P]; keeping one hv avoids that.
- Charging at tight views builds with every frame [P].

**Step table.** hfw → mag = 0.127/hfw, pixel = hfw/1024.

| # | Step | View | tilt / rot / srot | Frames | Writes | s |
|---|---|---|---|---|---|---|
| 0 | Normalise (playbook §3): schema, vacuum and beam check, one set of tilt 0, rot 0, srot 0, bsX/bsY 0, hv 1500, ETD, res 512x384, dwell 6e-7, mag 100 | 1.27 mm (1.24 µm) | 0/0/0 | 0 | 2 | 5 |
| 1 | Column align: gun → aperture → stig centre (playbook §4), gate G1 | mag 100 | 0/0/0 | ~10 | ≤ 25 | 25 |
| 2 | Map: 2 frames at stage (0, ±0.3 mm) [G], stitch, cladding recogniser (small solid rectangle wider than tall, cutoff ladder 35/25/15 % [P]) | mag 100 | 0/0/0 | 2 | 2 | 5 |
| 3 | Move to window centre; hfw 120 µm; L1 coarse focus: 5 frames over ±300 µm around `stage.wd` (9.297 mm) [G], then 3 + 3, vertex from all readings [P] | 120 µm (mag 1058, 117 nm) | 0/0/0 | 11 | 13 | 15 |
| 4 | One frame at 1024x768. Find the block inside the window, its long axis angle φ, the window walls parallel to it, and the gaps g. Set rot and srot = +π/2 so block walls are vertical in the image (sign of rot from offline test). Re-centre midway between the chosen window wall and block wall. Verify with a second frame: walls vertical within 1°. | 30 µm (mag 4233, 29.3 nm) | 0 / −φ (or −φ+π) / +π/2 | 2 | 4 | 6 |
| 5 | Stig and fine focus on flat ground, on a sacrificial stretch of the window wall ≥ 15 µm from the planned measurement sites. Probe stigX, stigY at current, ±0.15; parabola on edge σ² across x; skip a flat knob. Then a 3-frame blur parabola on focus (±4 µm). Store F0 and the stig values. | 10 µm (mag 12700, 9.8 nm) | 0 / set / π/2 | 7 | 8 | 10 |
| 6 | Tilt to 0.40. Compensate the slide 84.5 µm × sin 0.40 = 32.9 µm along pre-srot "up" with one stage move through the inverse view rule. Read `touchAlarm`. Re-detect and centre. Tilted coarse focus: 5 frames over ±15 µm around F0 + Δz_tilt (Δz_tilt ≈ 84.5 µm × (1 − cos θ) = 6.7 µm, sign from offline test [G]). | 30 µm | 0.40 / set / π/2 | 6 | 9 | 10 |
| 7 | Layout frame (1024x768, 1.5e-6). Identify the visible O and S bands (section 3.5), measure coarse bands, gaps and the coarse ratio R_c (fallback rung 3). Choose hfw_m. | 15 µm (mag 8467, 14.6 nm) | 0.40 | 1 | 2 | 4 |
| 8 | Wall O fine. Centre the O band (1). Set predicted focus Δf = Δs·sin θ for the move s along the tilt direction, plus the half-height difference (1). Sacrificial site: move along the wall by 1.2·hfw_m (this axis is the tilt axis, so focus is unchanged), 3-frame blur parabola ±2 µm (4). Two measurement frames at two fresh sites, each a further 1.2·hfw_m along the wall (2). | hfw_m | 0.40 | 5 | 8 | 14 |
| 9 | Wall S fine. Centre plus predicted focus (2). One σ-check frame; if G5 fails, run a 3-frame parabola. Two measurement frames at fresh sites (2). | hfw_m | 0.40 | 3 | 4 | 9 |
| 10 | Top-down reference b0. Tilt 0 (1). Reverse the slide (1). Re-detect and centre at 15 µm (2). Focus = F0 (1). Go to hfw_m, centre on wall O, 1 frame (2). Centre on wall S, 1 frame (1). Use fresh sites. | hfw_m | 0 / set / π/2 | 3 | 8 | 12 |
| 11 | Compute, gates, submit | | | 0 | 1 | 2 |
| | **Total** | | | ~48 | **~86** | **~117 nominal, plan 170** |

**Choosing hfw_m (step 7).** hfw_m = clamp(1024 · bS_c / 60 px, 2.5 µm, 15 µm), where bS_c is the coarse projected SiN band in µm.
- The aim is a SiN band of 60 px (gate ≥ 40).
- Example [G]: h_S = 0.3 µm gives bS = 117 nm, so hfw_m ≈ 2.0 µm, clamped to 2.5 µm (pixel 2.4 nm, band 48 px, mag 50 800).
- If the schema's maximum mag is lower, use it and accept the reduced band (G4 falls back to ≥ 25 px with a confidence penalty).
- **Merge rule:** if O band, gap and S band all fit inside 0.7·hfw_m, steps 8 and 9 merge into one pair of frames. This saves about 10 s, and the ratio then comes from the same frame.
- **Ox band too long:** if the O band exceeds 0.8·hfw_m, wall O is measured at 2·hfw_m and each band is converted with its own readout pixel. The pixel ratio is known to 0.1 % (playbook §8.1).

**Budget.** About 86 writes against the playbook plan of ≤ 90 and the limit of 180. Optional repairs stop at 130 writes.

| Deadline | Action |
|---|---|
| Target submit 180 s (Tier C) | Decay 0.70 |
| t > 230 s at the start of step 10 | Skip step 10 and use the offline-calibrated b0 (rung 2) |
| Soft deadline 270 s | No more repairs |
| Hard deadline 420 s | Submit the best rung |
| Absolute 540 s | Submit whatever exists |

The lessons' comparable runs, lens period and grating pitch, took 113–154 s [P]. This run has about 10 more frames and two tilt changes, so the plan figure is 170 s [G].

## 3. Measurement algorithm

**Deviations from the playbook, and why.**
1. **Tilt is non-zero for measurement.** Allowed for heights (playbook §2.1). Tilt is still zeroed in Stage 0 for map and locate.
2. **Pixel size and sin θ cancel.** The ratio uses same-magnification bands, so the readout pixel is only logged and cross-checked, except in the two-magnification fallback.
3. **A tilt-0 reference frame is added at the end (step 10).** This is an extra tilt change and about 8 writes.
   - The playbook's single-view h = band / sin θ leaves a constant edge-convention offset δ in every band.
   - For the small SiN band this offset does not cancel in the ratio. δ = 3 px on a 60 px band is 5 %, which already exceeds the tolerance.
   - Subtracting cos θ times the tilt-0 band of the same wall removes both wall slope and most of δ (section 4).
4. **Stig and fine focus are done at tilt 0 before tilting (step 5),** because the surface is flat there. At tilt, focus is valid only along one line: the surface height changes by 0.42·hfw across the frame.
5. **The sacrificial focus site is displaced along the wall, which is the tilt axis,** so focus transfers exactly to the measurement site. Playbook §6 does not specify the direction.
6. **G8 is redefined.** There is no x/y symmetry or period, so the cross-checks are occlusion parallax, coarse versus fine, and site-to-site agreement.

**3.1 Geometry and formula.** Notation:
- u is the image coordinate along the band direction, in px.
- bθ is a wall's measured face band at tilt θ_m; b0 is the same wall's band at tilt 0, same magnification.
- r is the wall's horizontal run, where r = h·cot α for a wall at angle α.
- δ is the convention offset.

For a wall facing the viewer, bθ = (h sin θ + r cos θ)/pix + δθ and b0 = r/pix + δ0. Hence:

```
h = pix · (bθ − b0·cos θ) / sin θ                      (logged, used only for plausibility)
R = (bθ_O − b0_O·cos θ) / (bθ_S − b0_S·cos θ)           (submitted)
```

- θ and cos θ come from the tilt readout, read after one frame wait.
- If O and S were taken at different magnifications, each term is multiplied by its own readout pixel.

**3.2 Orientation.**
- In the step-4 frame (tilt 0, srot 0, 29.3 nm px), find the block's long-axis angle φ to 0.1°. Use the dominant gradient orientation over the block mask, then refine with a Radon variance maximum over ±3°.
- Set rot = −φ, or −φ + π, so the long walls are parallel to the pre-srot x axis. The sign is [G]; settle it with the offline test in §6.
- Of the two rot choices, take the one where the viewer-facing pair is closest together: the window wall on one side, the block wall on the other. This maximises the chance of the merge rule.
- Reject a choice where the gap between the facing window wall and the hidden block wall is < 2·h_S·tan θ_m [G h_S]. There the block would occlude the oxide foot.
- Rotation is about the image centre per the view rule (stage is added before R(rot)) [P model]. Verify in the step-4 confirmation frame and re-centre if off by > 0.1 hfw.

**3.3 Profile extraction** (per measurement frame, raw uint16, no thresholding).
1. Wall angle: maximise profile variance over ±3° in 0.05° steps inside a strip ±0.15·hfw around the predicted band.
2. Shear each row by its sub-pixel offset (linear interpolation) and keep only rows where the wall is straight. Fit a line to per-row DoG edge positions; drop rows with residual > 1 px. This excludes tapers, dust and defects.
3. Split the kept rows into 8 equal row-blocks. In the merged case this is about 96 rows each at 768 rows. Average each block into a 1-D profile P_k(u).
4. Multiply distances by cos(skew); this is ≤ 0.02 % at 1°.

**3.4 Band model fit.** Orient u so it runs from the top surface toward the floor. Fit by Levenberg–Marquardt:

```
P(u) = G_σ ⊛ [ T·1(u<a) + (W + k·(u−a))·1(a≤u<b) + F·1(u≥b) ]
       + A·exp(−(u−a)²/2w²)  [top-edge rim]  − D·exp(−(u−b)²/2σ²) [optional foot shadow, kept if AIC improves]
```

- Fit window: [a₀ − 10 px − 4σ₀, b₀ + 10 px + 4σ₀].
- Initial a₀, b₀ come from the strongest opposite-sign DoG extrema (σ = 1.5 px) bracketing the bright structure at the predicted position.
- Constraints: b ≥ a, σ ≥ 0.5 px, w ≥ σ.
- **Band = b − a in px.** These are the model's geometric step positions.
- Also log on the raw smoothed profile: E_out (half-max on the outer flank of the rim), E_pk (rim peak), E_in (half-max on the inner flank), and the foot half-max.
- At tilt 0 the same model gives b0. For a vertical wall b0 → about 0–2 px, and the rim term absorbs the bloom.
- **Unresolved:** if b − a < 2σ on a tilted frame, the band is unresolved. Zoom to hfw_m/2 once, if the schema allows it; otherwise go down the fallback ladder.

**3.5 Identification.** Done in the step-7 layout frame and re-checked in every fine frame.
- **Visible versus hidden.** A visible face band has bθ ≥ b0_coarse + 3 px at 14.6 nm. A hidden wall shows a single sharp occluding edge with band ≤ b0 + 1 px. This settles the tilt-direction sign empirically.
- **Oxide band (O).** The visible step whose top side is the large region outside the window outline found at tilt 0.
- **Nitride band (S).** The visible step whose top side is the block region.
- **Floor check.** The BOX floor is the region adjacent to each band's foot (u > b). Its mean intensity must agree at the two feet within 10 % (same material, same surface). It must also be continuous from the O foot to the hidden block-edge occlusion line, and from the S foot to the hidden window-edge line. If not, G3 fails.

**3.6 Combine.**
- Per wall, collect band estimates from 8 row-blocks × 2 frames = 16 values.
- Take the median, with standard error SE = 1.4826·MAD/√16. The same applies to b0, from 8 values.
- Compute R by the formula in 3.1 and propagate the SEs.
- Log h_O and h_S. Plausibility [G]: h_S 0.05–2 µm, h_O 0.1–10 µm.

**3.7 Independent cross-check: occlusion parallax.** Used when the gap fits in the frame.
- At tilt 0 measure the gap g₁ between the O wall line and the hidden-side block edge, both near-vertical, in one frame.
- At θ_m measure the distance D₁ from the O-band foot b to the block's occluding top edge.
- Then h_S·sin θ = g₁·cos θ − D₁ (sign convention per 3.5), all in px at the same magnification.
- Symmetrically, h_O·sin θ = g₂·cos θ − D₂, using the S foot and the hidden window wall's occluding top edge.
- This gives R_par from different edges than R. Gaps must fit within 0.8·hfw_m, or within 2·hfw_m using frames from step 7/10 at 15 µm.

**3.8 Units and output.** R is dimensionless. Assert 0.3 ≤ R ≤ 10 [G], tightened after the offline runs, then submit `value = R`.

## 4. Error budget

The design target is a total ≤ 1 % (tol/4). Sizes assume the SiN band ≈ 60 px and the O band ≈ 60·R px.

| Source | Size on R | Basis |
|---|---|---|
| Edge-fit noise: 0.1 px per boundary, 16 row-block estimates per wall | ≤ 0.2 % | [G], 0.14 px/√16 on 60 px; O band smaller |
| b0 noise (8 estimates, scaled by cos θ) | 0.2 % | [G] |
| Convention residual after b0 subtraction: δθ − cos θ·δ0, with δ ≈ 3 px → 0.08δ plus tilt/flat rim mismatch ≈ 0.5 px | 0.8 % (SiN), 0.2 % (O) | [G]; tested by the tilt-series invariance in §6. **Without b0 this term is about 5 %, which fails.** |
| Oxide versus nitride rim difference (different secondary-electron yield) | covered by per-wall b0; residual in the line above | [G] |
| Different wall slopes | removed by the r term; residual from b0 noise | [G] |
| Tilt readout error 0.005 rad | sin θ cancels; via cos θ·b0 < 0.05 % | [P view rule], [G] precision |
| Pixel calibration | cancels at the same magnification; 0.1 % in the two-magnification fallback | playbook §8.1 |
| Wall misalignment to the tilt axis ε ≤ 1° | cancels for parallel walls; < 0.02 % | geometry |
| Defocus across the band (top-to-foot Δz = h; blur ≈ 0.01·Δz) | 0.3 % | [G] blur model |
| Charging drift between frames (G6 caps the brightness change at 5 % and shift at 1 px) | 0.5 % | [G], [P] 1.5 kV flat at a wider view |
| Floor at different levels at the two feet (e.g. over-etch) | unknown, 0–3 % | [G]; G3 floor check catches only gross cases |
| Dose growth of features (MEMS grew at 15 kV, not at 2.5 kV [P]) | ≤ 0.3 % at 1.5 kV, one frame per site | [G] |
| **RSS** | **≈ 1.2 %** (≈ 3 % if the floor term is at its worst) | q ≈ 0.85 [G] |

The dominant risks are convention bias on the small SiN band and unknown floor geometry. Neither can be checked live; both are targeted by §6.

## 5. Submit gates and fallbacks

| Gate | Pass condition | On fail (t < 270 s, ≤ 2 repairs) |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | Second align round; continue with 4× dwell if below 50 % |
| G2 geometry | tilt readout 0.40 ± 0.02 (0 ± 0.02 in step 10); srot π/2 ± 0.02; walls vertical in the image within 1°; `touchAlarm` = 0 | Re-set the control (1 write). On a touch alarm, reduce tilt to 0.30, keep the formula, and log it |
| G3 identity | Window recognised in the map; block inside the window; O and S bands identified per 3.5; floor intensity equal at both feet within 10 %; R > 0 | Back to the 30 µm view, re-identify; try the other rot choice (2 writes) |
| G4 sampling | SiN band ≥ 40 px, O band ≥ 40 px and ≤ 0.8·hfw; ≥ 400 straight rows per wall | Change hfw per the 3.4 rules; if max mag is reached, accept ≥ 25 px with confidence × 0.7 |
| G5 sharpness | Fitted σ ≤ 0.1·SiN band and σ ≤ 3 px; row-split S significance ≥ 10 | 3-frame blur parabola at a sacrificial site along the wall, then re-measure at a fresh site |
| G6 stability | Saturated pixels < 1 %; `charging` readout off; mean brightness change between a wall's two frames < 5 %; registration shift < 1 px; the two frames' band values agree within 1.5 % | Move ≥ 1.2·hfw along the wall to a fresh site; if repeated, raise hfw by 1.5× (lower dose per area) |
| G7 precision | SE(R) ≤ 1 % | Add one more fresh-site frame per wall (2 writes, 3 s) |
| G8 cross-check | \|R − R_par\| ≤ max(1.3 %, 2.5·SE combined) when parallax is available; otherwise \|R − R_c\| ≤ max(3 %, 2.5·SE(R_c)) | Recheck identity (G3) and the b0 frames; if still inconsistent, submit R and log a confidence penalty |
| G9 plausibility | 0.3 ≤ R ≤ 10 [G], later 0.3–3× the dev range; h_S, h_O in range per 3.6 | Points to a swapped identity (submit 1/R only if G3 shows a swap) or a wrong band; re-run step 7 |

**Policy.** If all gates pass, submit immediately. Otherwise repair only the failing gate, within the soft deadline and retry limit.

**Fallback ladder.** Always submit something.
1. Gated fine R with the measured b0.
2. Fine R with b0 taken from the offline calibration: the median b0/σ ratio per material on dev seeds, times the live σ. Used when step 10 is skipped for time or fails.
3. Coarse R_c from the step-7 frame at 15 µm. For R_c, b0 comes from the step-4 frame (29.3 nm px), scaled by the pixel ratio.
4. R_par, if only the occluding-edge geometry was resolved.
5. Median R from the dev seeds, if the offline runs show it constant across seeds. The lessons say window and block positions are the same on all six sandbox seeds [P]; whether heights are too is unknown.

**Only one band resolved.**
- SiN band unresolved even at maximum mag: use rung 4 for h_S if parallax is available, otherwise rung 5.
- O band lost, e.g. its top washed out by charging: use R_par for h_O.

**Team hedge** (playbook §1). A second operator may run only after a logged failure is diagnosed offline, or with the pre-registered alternative: rung-2 b0, or the E_out-based band. Never reuse values from a scored run.

## 6. Offline validation

All on the sandbox with photonic dev seeds 1–4, 6, 7. Use `apply_challenge_start` for full runs, and save every frame and readout as a replay corpus. Never tune on seeds divisible by 5.

1. **Geometry tests**, once per specimen, before any full run.
   - Rot sign and rotation centre: does rot = −φ make the block horizontal pre-srot, and does rot rotate about the image centre?
   - Stage-move inverse at srot = π/2 and tilt 0.40: commanded centring error must be < 0.05·hfw.
   - Tilt slide on photonic: does 84.5 µm·sin θ, measured on soimems only, hold within 2 µm?
   - Focus change on tilting, Δz_tilt with its sign: predicted within 3 µm.
   - Which walls are visible for +tilt.
2. **Synthetic profile unit tests.** Rendered step + rim + shadow profiles with known h, slope, σ and noise. The 3.4 fit plus the b0 subtraction must recover R within 0.5 % for σ ≤ 3 px and SiN band ≥ 40 px. The fake instrument's tilt model is wrong [P] and is not used.
3. **Reference ratio per dev seed** (not ground truth).
   - Use the sandbox autos for focus and stig, at 1.5 kV.
   - Take a tilt series θ = 0, 0.15, 0.25, 0.35, 0.40 at hfw_m, and fit band(θ) = h sin θ + r cos θ + δ per wall.
   - R_ref = h_O/h_S comes from the slopes and is independent of δ.
   - Repeat with the other rot choice, which uses the other wall pair; the two must agree within 1 %.
4. **Invariance checks.**
   - The 2-tilt estimate h(θ) must be constant within 1 % across 0.25–0.40.
   - It must be the same at hfw_m and 2·hfw_m.
   - It must be the same at 1.5 kV and 2.5 kV ETD.
   - A convention that fails these is not the geometric edge (playbook §8.4).
   - Also run the step-10-skipped path and confirm rung 2 stays within 2 %.
5. **Charging and dose test.** Six frames on one spot at hfw_m and at tilt 0.40: brightness change < 5 % and band constant within 0.5 %. If this fails, decide frame counts and site spacing here, not live. A/B spot 7 against spot 4 on σ and SNR.
6. **Go-live criterion.**
   - Full start-state runs on all 6 dev seeds: R within 2 % (tol/2) of R_ref.
   - All gates pass with no manual input.
   - Median time ≤ 180 s and maximum ≤ 270 s; writes ≤ 110; zero touch alarms.
   - Fallback rungs 2 and 3 each within 4 % of R_ref on at least 5 of 6 seeds.
   - Then one untouched run each on holdout seeds 5 and 10, with the same pass criterion.
   - The scored run needs team agreement plus `--live --i-mean-it` and both prompts.

## 7. Open questions

**Sandbox experiments still needed.**
- What exactly the "oxide wall" is. It might be the window perimeter, as assumed here, or a free-standing oxide ridge inside the window. The identification in 3.5 must be checked by eye on all dev seeds.
- Whether the window floor at the oxide-wall foot and at the block foot is the same BOX level. If the floor is not BOX (a partial etch), "from the buried oxide" cannot be measured directly. That would need a hidden-edge parallax to a known BOX feature, which is not designed.
- Whether the simulator renders wall faces, rims and foot shadows on photonic at tilt. Wall faces were seen on soimems at 0.5 rad [P]; photonic is unknown. Also whether wall slopes differ between oxide and nitride.
- Real heights, and therefore hfw_m, the maximum usable mag, and whether 1.5 kV ETD resolves a ~100 nm projected band at 2–3 µm hfw.
- Charging at 2–5 µm views. The 1.5 kV flatness was shown only at the grating test view [P]. Whether the tilted geometry changes it.
- Whether stage tilt up to 0.40 is touch-alarm safe at wd 9.3 mm, and how far the tilt readout lags.

**Guesses register.**

| Guess | Where used |
|---|---|
| h_S 0.2–0.8 µm, h_O 1–3 µm, R 1.5–6, plausibility window 0.3–10 | §1, G9 |
| Edge offset δ ≈ 3 px; 0.1 px edge precision | §4 |
| Blur ≈ 0.01 × defocus | §4, §6 focus plans |
| Δz_tilt = 84.5 µm·(1 − cos θ) and its sign; the slide coefficient holds on photonic | step 6 |
| L1 centred on `stage.wd` | step 3 |
| Map frame centres (0, ±0.3 mm) | step 2 |
| Frame overhead 0.3–0.5 s per request; 170 s total | §2 budget |
| Spot 4 sharper than 7 | §2 fixed settings |
| rot sign; rotation about the image centre | §3.2 |
| q linear between 1 and 0.5 | §4 q estimate |
| Constant R across seeds (rung 5) | §5 |
| Safety of tilt ≤ start value | §2 fixed settings, G2 |
