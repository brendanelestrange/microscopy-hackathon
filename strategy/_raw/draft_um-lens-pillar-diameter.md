# um-lens-pillar-diameter: top diameter of one pillar in the uniform square test field beside the metalens, in metres

## 1. What is measured

**Feature.** The test field is the uniform square pillar lattice next to the metalens.
- It is about 59.8 µm square on every dev seed [P].
- It is not the lens. Lens pillars vary in size, so they are a trap.
- It is not the alignment cross, which counts as background [P].

**Quantity.** The diameter of the flat top face of one pillar, seen top-down at tilt 0.
- In a top-down view the top face and the base of a pillar are concentric. "Top" only matters if the sidewall is visible as a band, i.e. the pillar is tapered or has a footing.
- If the pillar is tapered, the top edge is the inner boundary of that band.
- If the sidewall is vertical, the top edge is the single geometric edge. In SE contrast the bright edge rim lies inside it.
- Which case the simulator renders is unknown [G]. Section 6 settles it offline, and it becomes the config constant `PILLAR_EDGE`.

**Answer.**
- The field is uniform, so the answer is the median over about 100–200 pillars. Section 5 checks the per-pillar spread so that "a single pillar" and "the median" agree.
- Units: metres, e.g. `2.5e-07`.

**Expected range.**
- Lattice period p = 0.449–0.469 µm (lens-period runs on seeds 2 and 4 [P]). Pillars must not touch, so D < p.
- Plausible metalens fill: D/p ≈ 0.3–0.75, giving D ≈ 0.14–0.35 µm [G]. Planning value: D ≈ 0.25 µm [G].
- The D/p ratio is measured on dev seeds 1–4, 6 and 7 before going live (section 6).

**Tolerance.**
- 3 % relative: 4.2 nm at D = 0.14 µm, 7.5 nm at 0.25 µm, 10.5 nm at 0.35 µm.
- Design target: total error ≤ tol/4, i.e. ≈ 1.9 nm at 0.25 µm, which gives q ≈ 0.88.

## 2. Instrument plan

Imaging state, kept for the whole run:
- hv 1.5 kV, ETD, `tilt = 0`, `rot = 0`, `srot = 0`, `bsX = bsY = 0`.
- 1.5 kV was the only setting where test-field brightness stayed flat over 8 frames (38 → 38 %) [P]. The lens-period lattice was measured at 1.5 kV ETD at a 15 µm view [P].
- At the start voltage of 5 kV, pillars are clear but the view charges, and 10 µm close-ups burned a mark into the lattice [P].
- Not changing hv after Stage 0 avoids the image shift of up to 3 µm and the refocus that an hv change causes [P].

Magnification is mag = 0.127 / hfw. The pixel size is read from the readout one frame after every mag change.

Sites, relative to the field centre C found in step 6 (stage µm):

| Site | Offset | Used for |
|---|---|---|
| S (sacrificial) | (−15, −11) | mid-view and close-up focus and stigmation |
| A (measure) | (+15, +11) | two frames |
| B (measure) | (+15, −11) | one frame |

- An 8 µm × 6 µm field at A or B stays ≥ 10 µm inside the square.
- The 30 µm mid-view at S spans x from −30 to 0 µm, so it never overlaps A or B.

| # | Step | Settings | Writes | Time |
|---|---|---|---|---|
| 0 | Normalise. Read schema (check max mag ≥ 20 000), vacuum, beam, `wd`, `wdMin`, `touchAlarm`, `frameTime`. Then one set. | `tilt 0, rot 0, srot 0, bsX 0, bsY 0, hv 1500, detector etd, res 512x384, dwell 6e-7, mag 100`. Never touch `wd`. Read `touchAlarm` after the set. | 1–3 | 5 s |
| 1 | Column. Gun parabola on log(transmission); aperture and stig-centre trilateration with a one-frame wait before every panel read [P]. | Playbook §4, gate G1 | ≤ 25 | 20 s |
| 2 | Map. Two frames, pixel 1.24 µm. Frame centres (0, ±0.3 mm) [G]. | mag 100, 512x384, 6e-7 | 2 | 6 s |
| 3 | Recognise. Lens = largest disc of 300–450 µm diameter. Test field = uniform square of 50–70 µm side within 1.5 lens diameters of the lens edge. Reject crosses (two thin bars) and outlines. Brightness cutoffs 35 / 25 / 15 % [P]. | analysis | 0 | 1 s |
| 4 | Approach the field centre. | mag 1058 (hfw 120 µm, pixel 117 nm) | 1–2 | 3 s |
| 5 | L1 coarse focus on the square's own edges (vertical edges at srot 0). Row-split sharpness S on frames decimated to native 512 columns. 5 frames over `wd` ± 300 µm, then 3 + 3; vertex from all readings [P]. Peak on the span edge: extend ± 300 µm once. Set brightness/contrast from this frame (mean 35–50 % FS, < 0.5 % saturated), 1–2 writes. | 120 µm, 512x384, 6e-7 | 11 + 2 | 15 s |
| 6 | Fine centring. Fit the four square edges at 120 µm. C = intersection of the mid-lines, precision about 0.5 µm. | analysis | 0 | 1 s |
| 7 | Mid focus at site S. A pillar at a 29 nm pixel is still resolved as texture (period ≈ 16 px, 8 native px). S curve half-width ≈ 46 µm defocus [G, blur ≈ 0.01·defocus]. 5 frames at ±120 µm (60 µm steps), then 3 at ±20 µm around the vertex. From the best frame take a coarse fold (§3) → coarse D_c and p. | hfw 30 µm (mag 4233), 512x384, 6e-7 | 2 + 8 | 13 s |
| 8 | Close-up focus at S, blur parabola. Set hfw_m = clamp(32·D_c, 5 µm, 10 µm), i.e. 8 µm (mag 15 875, pixel 7.8 nm) for D = 0.25 µm. Check the brightness histogram: the rim p99.9 must stay < 0.95 FS, otherwise lower contrast (1 write). 5 frames at focus z0 + {−6, −3, 0, +3, +6} µm. Fold each frame, fit blur σ² (§3), set the vertex of σ²(z). Required precision ±0.5 µm [G]. Depth of field is about 1 µm at an 8 µm view [P]. | hfw_m, 512x384, 1e-6 | 1 + 1 + 5 | 9 s |
| 9 | Stigmation, only if the fitted blur ellipse has σ_maj/σ_min > 1.15. Probe stigX at ±0.15 and stigY at ±0.15 (4 frames). Fit a parabola of σx² + σy² per knob, set both, clamp to ±0.4 of the start. Then 3 focus frames at ±2 µm. Skip a knob whose response is flat (< 10 % change). | same | ≤ 8 | 10 s |
| 10 | Measure site A. Move (1 write), set res and dwell (1 write). Wait `frameTime + 0.05`, discard nothing, take frames A1 and A2 (≈ 1.6 s scan each). Read `charging`, `pixel`, tilt/rot/srot readouts (free). | hfw_m, **1024x768**, dwell 2e-6 | 2 | 6 s |
| 11 | Analyse A1 (§3, ≈ 2 s CPU). Move to site B, take B1. Skip B if t > 160 s. | same | 1 | 6 s |
| 12 | Gates (§5), submit. | | 1 | 1 s |

Budgets:
- Writes ≈ 75–85 of 180. Optional repair stops at 130.
- Time ≈ 100 s of instrument steps plus request latency. Target submit ≤ 125 s (Tier B, score factor 0.78).
- Soft deadline 200 s, hard deadline 420 s, absolute deadline 540 s.
- Per-frame overhead of about 1.2–1.5 s per set + wait + read is [G]. Measure it in the sandbox.

Settings at the measurement site:
- Pixel ≈ 7.8 nm, D ≈ 32 px, p ≈ 59 px.
- Pillars per frame ≈ (8 × 6 µm) / p² ≈ 220, of which ≈ 180 are complete.
- No frame averaging: the lattice fold does the averaging.
- Dose at A and B: 2 frames and 1 frame of 1024x768 at 2 µs, 1.5 kV.

## 3. Measurement algorithm

**Deviations from the playbook, with reasons.**
1. Profile type: OPM's "reduce to 1-D" becomes a 2-D lattice fold, a super-resolved average pillar, followed by a radial model. A single 0.25 µm disc has too few edge pixels for sub-nm precision. Folding 180 pillars is the cheap precision the brief invites.
2. Focus has three levels (120 → 30 → 8 µm) instead of two. With depth of field ≈ 1 µm, a two-level search cannot get from the ≤ 110 µm L1 residual [P] to ±0.5 µm.
3. Stigmation for a 2-D target reads both blur axes from the fitted 2-D blur ellipse of the fold, instead of repeating at srot + 90°. This saves about 6 frames, and the fold measures σx and σy directly [G].
4. Edge convention: the playbook default is E_out for raised features [G]. Here "top" is defined by the model R_top (below). E_out, E_pk and E_in are still logged.
5. hv is not switched for measurement: 1.5 kV is used for the whole run.

**Steps for each measurement frame**, using a native 1024x768 frame so there is no interpolation.

1. **Flatten.** Compute I' = I / G(I, σ = 2p) · mean(I). Do not threshold anything.

2. **Lattice from FFT.**
   - Apply a Hann window and take |FFT|.
   - Search the annulus of periods 0.35–0.65 µm. k1 = strongest peak; k2 = strongest peak at 90° ± 10° from k1.
   - Refine each peak by a Gaussian fit on the log of the 3×3 neighbourhood. Invert to real-space lattice vectors a1 and a2.
   - Anti-harmonic rule: if a peak exists at k/2 with ≥ 20 % of the amplitude, use it.

3. **Pillar centres.**
   - Build an initial fold using the FFT lattice to get a template.
   - Normalised cross-correlation with the template.
   - Peak per lattice site, refined to sub-pixel by a 2-D parabola.

4. **Lattice fit.**
   - Least squares r_ij = r0 + i·a1 + j·a2 + (row-linear drift term).
   - Report the residual RMS. Also fit a1 and a2 separately in 2×2 tiles to detect drift or charging distortion.
   - Scale anisotropy: the lattice is square [P, brief of um-lens-period]. If |a1| and |a2| differ by more than 0.2 %, apply the affine that makes them equal, preserving the mean along x, and log it.

5. **Select pillars.**
   - Drop pillars within 0.6p of the frame border.
   - Drop pillars with correlation < 0.7 × median (defects, dust in the sandbox, burned spots).
   - Drop pillars whose centre residual is > 0.1p.

6. **Fold.**
   - For every pixel within 0.5p of a kept centre, take the offset from that pillar's measured centre.
   - Accumulate into a 2-D grid with 0.25 px bins: mean image P(dx, dy) and count map N.
   - The lattice is generically incommensurate with the pixels, so the bins fill. Require ≥ 90 % of bins with N ≥ 10. If this fails, change mag by +1.3 % (1 write) and retake.

7. **Model fit on P (primary).** Use weighted least squares (`scipy.optimize.least_squares`).
   - Profile p(r) = B + A_t·[r < R_t] + A_e·exp(−(R_t − r)/λ)·[r < R_t] + A_s·[R_t ≤ r < R_b]. The second term is the SE edge-bloom inside the top face; the third is the visible sidewall band.
   - Render p(r) on a 0.25 px grid.
   - Convolve with a 2-D Gaussian of covariance Σ (σx, σy, ρ). Pixel integration is absorbed in Σ (box ≈ pixel/√12 = 2.3 nm).
   - Two variants:
     - V0: vertical wall, R_b = R_t, A_s = 0.
     - V1: free sidewall band.
   - Use V1 only if BIC improves by > 10 and R_b − R_t > max(σx, σy).
   - Start from 3 values of R_t (0.25p, 0.35p, 0.45p); keep the lowest cost.
   - Outputs: R_t, R_b, σ_maj, σ_min, the parameter covariance, and residual RMS / noise.

8. **Model-free radial profile.**
   - Azimuthally average P in 0.25 px radial bins.
   - Apply a derivative of Gaussian (σ_d = 1 px). Extract:
     - E_in: half-level between the top plateau and the rim peak, inner flank.
     - E_pk: rim peak.
     - E_out: half-level between the rim peak and the substrate, outer flank.
   - All are found by linear interpolation of the smoothed profile at the half level.
   - Repeat in 4 sectors (0°, 45°, 90°, 135°, each ±22.5°) to get directional diameters for roundness.

9. **Per-pillar values (for the spread gate only).**
   - Radial profile of each pillar from its own pixels.
   - Edge at the configured convention, with the offset between the folded model R_t and the folded model-free E_conv applied.
   - Gives D_i.

10. **Convert.**
    - D_px = 2·R_t, or 2·E_conv if `PILLAR_EDGE` selects a model-free edge.
    - D = D_px × `pixel`, using the readout from after the last mag change.
    - Cross-check against hfw/1024 and 0.127/mag: a mismatch > 0.1 % is logged and the readout wins.
    - Tilt: if |tilt readout| > 0.005 rad, scale the axis perpendicular to the tilt axis by 1/cos(tilt). At ≤ 0.02 rad the effect is < 0.02 %.
    - Scan rotation is 0 and irrelevant to a circle.

11. **Combine.**
    - D = mean(D_A1, D_B1), the two fresh frames.
    - A2 is used only for the dose and stability gate.
    - Standard error = bootstrap over pillars within each frame, combined with half the A1–B1 difference.

12. **Units check.** Assert 5e-8 < D < 4.5e-7 and D/p < 0.95, then submit `value = D` in metres.

**Which number is "top".**
- `PILLAR_EDGE = model_Rt`: top = R_t. If V0 is chosen this is the geometric edge, outside the inner bloom. If V1 is chosen it is the inner edge of the sidewall band.
- This is the default [G], pending the tilt test in §6.
- Pre-registered alternative for a second operator: `E_out`, the outer half-level, which is the base edge for a tapered pillar. It is logged every run, so switching needs no new code.

## 4. Error budget

Sizes for D = 0.25 µm, pixel 7.8 nm. Tolerance 3 % = 7.5 nm; design target 0.75 % = 1.9 nm.

| Source | Estimate | Basis | Control |
|---|---|---|---|
| Pixel scale (readout) | ≤ 0.2 % [G] | Lens period agreed with autos-based values to 0.13 % across zooms [P] | Cross-check hfw/mag; offline stage-shift test |
| Scan anisotropy, drift | ≤ 0.2 % after correction | Square lattice used as internal standard | Lattice tiles; affine fix |
| Statistics (≈ 180 pillars, 2 sites) | ≤ 0.2 % [G] | Per-pillar edge noise of about 2 % / √180 | Gate G7 |
| Blur bias after model fit | ≤ 0.3 % [G] | Threshold bias ≈ σ²/(2R): 0.9 nm (0.7 %) at σ = 15 nm; the fit removes most of it | Gate σ ≤ D/10 |
| Astigmatism residual | ≤ 0.3 % [G] | Elliptical blur, fitted per axis | σ_maj/σ_min ≤ 1.3; x vs y diameters |
| Focus residual (±0.5 µm) | absorbed in fitted σ | Blur ≈ 0.01·defocus [G] | Blur parabola |
| Dose growth or charging | ≤ 0.3 % at 1.5 kV [G] | MEMS grew 15 % at 15 kV but not at 2.5 kV [P]; 1.5 kV metalens brightness flat [P] | Fresh sites; A1 vs A2 |
| Tilt residual | < 0.02 % | cos(0.02 rad) | G2 |
| Brightness clipping | 0 if gated; otherwise up to several % | Clipped rims bias half-levels | Saturation gate |
| **Subtotal without convention** | **≈ 0.65 % RSS (≈ 1.6 nm), q ≈ 0.89 [G]** | | |
| **Edge convention** | **5–12 %, binary** | A 15 nm rim or band moves the diameter by 30 nm. On MEMS, line centre vs outer side was a 6 % difference [P] | Section 6 tests decide `PILLAR_EDGE` before going live. This is the dominant risk. |

## 5. Submit gates and fallbacks

**Gates**, checked on A1 and B1. "Pass" means all of them.

| Gate | Pass condition |
|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px |
| G2 geometry | tilt, rot and srot readouts within 0.02 rad of 0, read after one frame |
| G3 identity | Two FFT peaks at 90° ± 1° with \|a1\|/\|a2\| = 1 ± 1 % and p in 0.40–0.55 µm. Lattice present in all 4 tiles. No straight edge longer than 2 µm in view (square border, cross). Robust per-pillar CV of D_i ≤ 5 %, which rejects lens pillars whose size varies. |
| G4 sampling | D ≥ 30 px; ≥ 60 complete pillars kept; fold coverage ≥ 90 % of bins with N ≥ 10 |
| G5 sharpness | σ_maj ≤ D/10 (≤ 3.2 px at D = 32 px); σ_maj/σ_min ≤ 1.3; fold model residual RMS ≤ 1.5 × noise |
| G6 stability | Saturated pixels < 1 % (rim p99.9 < 0.95 FS). `charging` readout off. Mean brightness A1 vs A2 within 5 %. Lattice shift between frames < 1 px. D_A1 vs D_A2 within 0.75 % (tol/4). |
| G7 precision | Standard error of D ≤ 0.75 % |
| G8 cross-check | D_A1 vs D_B1 within 1 % (tol/3). Sector diameters 0° vs 90° (and 45° vs 135°) within 1 %. If V0 is chosen, model R_t vs model-free edge position under the same convention within 1 %. |
| G9 plausibility | D/p in 0.25–0.9 and inside 0.3–3× the dev-seed D range |

**Repairs.** At most 2 repairs, and only while t < 200 s and writes < 130. Each repair ends with a re-measure on a new fresh site at (−15, +11) or (0, ±20) µm, 2–3 writes.

| Failure | Repair |
|---|---|
| G5 (blur, ellipse) or G8 sector mismatch | Back to S: stigmation probes plus 3-frame focus touch-up (≈ 12 s, 7 writes) |
| G6 drift or charging | Dwell 1e-6 and 3 registered frames combined before folding (+5 s); a fresh site |
| G6 dose growth (A2 > A1) | Use B1 only, plus one more fresh site |
| G3 fails | Back to the 30 µm view and re-centre on the square. If the lattice is not in the square, run the locate fallback: four 120 µm views around the lens perimeter (4 writes) looking for a uniform square with a lattice FFT. |
| G4: D < 30 px | Reduce hfw_m by the needed factor, down to 5 µm (1 write) |
| Fold coverage fails | Mag +1.3 % |
| Pillars invisible at 1.5 kV (fold contrast-to-noise < 10) | Switch to the offline-chosen alternative (2.5 kV ETD [G]), re-centre (shift up to 3 µm [P]), redo step 8 |

**Submit ladder.** Always submit something.
1. Gated D.
2. Ungated D from the best single fresh frame.
3. Coarse D_c from the 30 µm fold with the blur-corrected fit (expected ±5 % [G]).
4. D = k·p_live, where k = median D/p over dev seeds (section 6) and p is from any live lattice frame.
5. D = k × 0.459 µm, if no lattice was ever seen.

## 6. Offline validation

- **Fake instrument.** Use only for code-path tests. Its pillars gave −66 to −72 % and ×129 errors [F], and its tilt model is wrong [P].

- **Synthetic fold tests.** Pure numpy unit tests. Render lattices with:
  - known R_t and R_b (taper 0–30 nm), rim bloom, σ 3–35 nm, astigmatic Σ;
  - random lattice angle and phase, period/pixel near integer;
  - row drift, Poisson and Gaussian noise, and 5 % defect pillars.

  Pass criteria:
  - |bias of R_t| < 0.3 % for σ ≤ D/10.
  - V0/V1 chosen correctly in ≥ 95 % of cases.
  - The gates reject σ > D/10, clipping, and the lens-pillar gradient field.

- **Replay corpus.** Run `apply_challenge_start(inst, "um-lens-pillar-diameter")` on dev seeds 1, 2, 3, 4, 6, 7. Run the full pipeline and save every frame and readout. All image code is re-tested on these frames.

- **Autos-based reference.** At a fresh site after sandbox `autoFocus`, `autoStig` and `autoStigCentre`, run the same fold code. This checks focus and stigmation, not the convention. Require the pipeline D within 1.5 % (tol/2) of it on 6/6 seeds.

- **Convention tests.** These decide `PILLAR_EDGE`; each uses a fresh site.
  - (a) kV and detector invariance: 1.5, 2.5 and 5 kV ETD, and 5 kV BSE. The geometric edge is the candidate (R_t, E_in, E_pk, E_out) that varies < 1 % across settings. The rim thins at low kV [P].
  - (b) Magnification invariance at hfw 6, 8 and 12 µm. A rim constant in nm is physical; a rim constant in px is blur.
  - (c) Tilt test at tilt 0.3 and 0.5 rad, srot 0. Fit both contours as ellipses. The top edge is the full ellipse with minor/major = cos(tilt) and the same major axis as the tilt-0 value. The base contour is partly hidden and offset by h·sin(tilt). This identifies which radial feature is the top and whether a sidewall band exists.
  - If (a)–(c) disagree, keep `model_Rt` and register `E_out` as the second operator's alternative.

- **Dose and burn.** 6 frames on one 8 µm site at 1.5 kV. Require D drift < 0.5 % and no visible mark at the 30 µm view.

- **Calibration.**
  - Stage-shift test (20 µm move, cross-correlate) against the readout pixel, within 0.3 %.
  - Lattice |a1| = |a2| at srot 0 and 90°.
  - Record D/p per seed for fallback k.

- **Go-live gate.**
  - 6/6 dev seeds within tol/2 of the reference, all gates pass, submit time ≤ 150 s, writes ≤ 110.
  - Then one untouched run on holdout seeds 5 and 10.
  - Scored runs need team agreement, `--live --i-mean-it` and both prompts.

## 7. Open questions

1. Is the simulated pillar tapered or vertical, and which radial feature is the top edge? Settled by the tilt test; this is the dominant risk.
2. True D and D/p range across seeds. Is 0.14–0.35 µm right [G]?
3. Does 1.5 kV give enough folded contrast? What is the spot size there? Does 2.5 kV ETD do better without charging?
4. The blur-per-defocus coefficient (0.01 [G]), and whether the ±0.5 µm focus precision is reachable in 5 frames.
5. How `stigX` and `stigY` map onto blur-ellipse axes. Only `stigY` was ever corrected live [P].
6. Is focus centred on `wd` a valid L1 start? Only one data point [P]; here start focus − wd = 0.445 mm.
7. Per-frame overhead in seconds, and whether a multi-control `set` is one write.
8. Brightness/contrast response at 1.5 kV, for clipping control.
9. Stage accuracy for 30 µm relative moves, and whether the field is flat enough to keep focus between S, A and B.
10. Maximum mag in the schema, and whether `pixel` updates at once at high mag.
11. Is the scored test field also a square beside the lens, with no burn marks? Recogniser thresholds come from dev seeds only.
