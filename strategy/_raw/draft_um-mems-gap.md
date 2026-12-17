# um-mems-gap: the narrower of the two sidewall-to-sidewall gaps beside a moving comb finger, in metres

Evidence tags follow the playbook: **[P]** measured live in the previous sandbox logs, **[F]** seen only on the fake instrument, **[G]** a guess that must be checked offline before the scored run.

## 1. What is measured

**Measurand.** The comb fingers interdigitate: moving, fixed, moving, fixed. The um-mems-pitch brief confirms this ("skip the fixed finger between them"). One period P therefore contains four intervals:

`w_m (moving finger) · g_a (gap) · w_f (fixed finger) · g_b (gap)`

Every gap in the interdigitated region lies between one moving and one fixed finger. The two gaps beside any moving finger are exactly g_a and g_b. So:

**value = min(g_a, g_b)**

Each gap is the horizontal distance, at the top surface of the device layer, between the facing sidewalls of two adjacent fingers. It is measured only on rows where the fingers overlap. It is reported in metres.

Consequences:
- No moving-versus-fixed classifier is needed. The previous SAM model mislabelled finger types 20-26 % of the time [P], so this matters.
- We only need to tell finger intervals from gap intervals.
- Gaps that do not count: tip-to-body gaps, gaps at the outermost finger of a comb, and the open area beyond the finger tips.

**Edge convention (dominant risk).** Every finger edge at 2.5 kV ETD shows a thin bright rim [P]. For each rim we compute three positions:
- **E_out**: half-maximum on the flank facing the gap, between the rim peak and the local trench-floor level.
- **E_pk**: the rim peak.
- **E_in**: half-maximum on the flank facing the finger.

Live default is **E_out**: gap = E_out(right edge of the left finger) to E_out(left edge of the right finger). This is the smallest of the three gap values. [G]

- E_out is what the previous live code and Varrun's geometry fits used ("brightness jump between the dark surroundings and the bright rim") [P]. Both share the same bias, so neither proves it.
- Physical argument [G]: at low kV the rim comes from the interaction volume spilling over the top edge. It grows inward onto the top surface as kV rises ("thin edges at low voltage" [P]), so the steep gap-facing flank is the kV-invariant geometric edge.
- Alternative reading [G]: the rim could be a sloped sidewall seen from above. Then E_out is the bottom edge and E_in the top edge. The tilt test in section 6 separates the two readings.
- Pre-registered alternative: **E_pk**. On seed 4 it gives a gap about 0.19 µm (+7.4 %) larger than E_out. Derived from "line centre instead of outer side makes width about 6 % smaller" [P].
- All three conventions are logged for both gaps and both finger widths in every run.

**Expected range.**

| Seed | Narrow gap | Pitch | Finger width | Wide gap (derived, equal widths assumed [G]) |
|---|---|---|---|---|
| 4 | 2.554 µm [P] | 13.476 µm [P] | 3.107 µm [P] | 4.7 µm |
| 3 | 1.631 µm [P] | 14.487 µm [P] | 4.306 µm [P] | 4.2 µm |
| 2 | 2.297 µm [P] | 19.949 µm [P] | 3.441 µm [P] | 10.8 µm |

- All three values use E_out.
- Wide/narrow ratio: 1.8-4.7.
- Seeds 1, 6 and 7 have no gap measurement.
- Plausibility window used in G9: 0.5-7.7 µm (0.3-3× the observed range).

**Tolerance.** ±3 % relative: 49 nm at 1.63 µm, 69 nm at 2.30 µm, 77 nm at 2.55 µm. Design target is total error ≤ tol/4, which is 12-19 nm.

## 2. Instrument plan

**Start state.** 4 kV, BSE, mag 750 (hfw 169 µm), res 1024x768, tilt 0.544, rot 0.963, srot 0.991, stage (+419, −62) µm, beam shift (+8.5, −8.6) µm, focus 8.870 mm against wd 9.514 mm (0.64 mm apart).

**Why ETD.** BSE makes the pads outshine the comb, and locate missed it with BSE [P]. We switch to 2.5 kV ETD: thin rims, no finger growth over 6 frames at 2.5 kV [P], no charging on soimems [P].

**Fixed rules.**
- Never write `wd`.
- Read `touchAlarm` after every stage, tilt or rot change.
- Wait `frameTime + 0.05 s` and one fresh frame before trusting an image or a panel meter [P].
- HTTP timeout about 10 s; retry reads and idempotent sets 3×, including read timeouts [P].
- `submit` is never auto-retried.

| # | Step | mag (hfw) / pixel | hv, det | res, dwell | srot / tilt / rot | Writes | s |
|---|---|---|---|---|---|---|---|
| 0 | Read schema, vacuum, beam, wd, wdMin, frameTime. One set: tilt 0, rot 0, srot 0, bsX 0, bsY 0, hv 2500, etd, res, dwell, mag 100 | 100 (1.27 mm) / 1.24 µm | 2.5 kV ETD | 512x384, 6e-7 | 0 / 0 / 0 | 1 (≤ 9 if each control is a write [G]) | 5 |
| 1 | Gun: gtX, gtY, gsX, gsY, ±δ probes, parabola on log(transmission), ≤ 2 rounds | same | | | | ~10 | 10 |
| 2 | Aperture (apMeta) and stig centre (scMeta): 3 probes + start reading, trilaterate, verify; one-frame wait before every meter read [P]. Gate G1 | same | | | | ~10 | 12 |
| 3 | Contrast/brightness: secant steps on frame percentiles until p1 ≥ 2 % and p99 ≤ 90 % of 65535, < 1 % saturated (autos are locked; added step, see §3) | same | | | | 2-4 | 3 |
| 4 | Map: frames at stage (0, +0.3 mm) and (0, −0.3 mm) [G]. Comb recogniser (§3, step A) | same | | | | 2 | 4 |
| 5 | Move to comb centre. Set mag and srot = finger angle + π/2 so fingers are vertical | 1058 (120 µm) / 117 nm | | | srot ≈ π/2 | 1-3 | 3 |
| 6 | L1 coarse focus: 5 + 3 + 3 frames, row-split sharpness S, vertex from all readings [P] | same | | 512x384, 6e-7 | | 11 | 11 |
| 7 | Survey frame: P0, classification C1, overlap rows, comb extent, choose sites S1, S2, F | same | | 1024x768, 1e-6 | | 1 | 3 |
| 8 | Move to focus site F; set measurement hfw H | H = clamp(2.2·P0, 30, 40) µm → pixel 29-39 nm | | 1024x768, 6e-7 | | 1-3 | 2 |
| 9 | L2: blur-parabola focus (5 + 3 frames), stigX ±0.15 (2), stigY ±0.15 (2), refocus (3). Gate G5 | H | | 1024x768, 6e-7 | | ~15 | 15 |
| 10 | Move to S1 (centred on a narrow gap); dwell 2e-6 (frame ≈ 1.6 s). Acquire **M1** | H | | 1024x768, 2e-6 | | 1-2 | 3 |
| 11 | Move +2·P along the comb to S2. Acquire **M2** | H | | | | 1 | 3 |
| 12 | Compute, gates, submit | | | | | 1 | 1 |
| | **Total** | | | | | **~61-69** (≤ 75 with set expansion) | **~76 s + latency ≈ 100-110 s** |

**Step 6 detail: L1 search centre.** The two candidate centres are 0.64 mm apart, so the search must cover both.
- If |focus − wd| ≤ 300 µm: centre c = wd, span ±300 µm.
- Otherwise (this challenge): c = (wd + focus)/2 = 9.19 mm, span ±(|wd − focus|/2 + 150 µm) = ±472 µm.
- First round: 5 frames over the span. Then 3 frames at ±span/4 around the best, then 3 at ±span/16.
- If S significance < 4 everywhere: do not move focus; shift 60 µm along the comb and retry once.

**Step 7 detail: site choice.**
- S1 = a narrow gap near the comb centre, inside the overlap rows.
- S2 = S1 + 2P along the comb. This gives 4 distinct narrow gaps over M1 and M2, with little double exposure.
- F = S1 − 3P, so it shares no fingers with M1 or M2. If that falls outside the comb, use S1 + 5P. If that also fails, move along the fingers by ≥ 0.75·H + 5 µm inside the overlap. As a last resort, focus on S1 itself; 2.5 kV showed no growth [P].

**Step 9 detail: L2 fine focus.**
- Focus: 5 frames at f1 + {−60, −30, 0, +30, +60} µm. Fit σ_x² = σ0² + k²(f − f0)² to the edge blur. If the vertex is outside ±45 µm, add 2 frames on that side. Then 3 frames at f0 + {−8, 0, +8} µm.
- Stigmator: σ_x² at stig ± 0.15 for each knob. Fit a parabola, extrapolate up to ±0.4, skip a knob whose response is flat (< 10 %). Then a 3-frame refocus at ±8 µm.
- Cross-check: S from the same frames. If the S peak and the σ vertex differ by > 10 µm, take 3 more frames around the S peak and use the joint vertex.

**Pixel and sampling at H.**

| H | Pixel | Narrow gap | Finger | Narrow gaps per frame |
|---|---|---|---|---|
| 30 µm (P ≈ 13.5) | 29.3 nm | 1.63 µm → 56 px; 2.55 µm → 87 px | 3.1 µm → 106 px | 2 |
| 40 µm (P ≈ 20) | 39 nm | 2.30 µm → 59 px | 3.4 µm → 87 px | 2 |

Each frame has ≈ 0.75·H = 22-30 µm of finger length (up to 768 rows).

**Clock and write limits.**
- One repair cycle costs ≤ 25 s and ≤ 20 writes.
- Soft deadline 200 s: no new repair after this.
- Hard deadline 420 s: submit the best estimate.
- Absolute deadline 540 s.
- Stop optional refinement at 130 writes; never exceed 175 before submit.

**Expected score.** At 110 s with q ≈ 0.8: about 1000 × 0.8 × 0.80 ≈ 640.

**Run order across challenges.** um-mems-pitch, then um-mems-width, then um-mems-gap, so the width reply can inform the convention (§5).

## 3. Measurement algorithm

This is the playbook's oriented-profile metrology (OPM).

**Specialisation.**
- Orient: fingers vertical via srot, so the gap lies along image x. Tilt and rot are 0.
- Profile: de-skewed row-average per row block.
- Estimators: comb fit for P and three-position edge triplets.
- Formula: gap = facing-edge separation; answer = min over the two gap types.

**A. Locate the comb (map, mag 100).**
- Recogniser: the densest patch of parallel lines. Lines must fill the upper, middle and lower thirds of the patch, otherwise a folded spring passes [P].
- Brightness cutoffs tried in order: 35, 25, 15 % [P].
- Thin outlines are removed before taking blocks.
- An empty noisy map must return nothing.
- If both combs are found, take the one with the higher line-contrast score.
- The finger angle comes from the structure tensor of the patch.

**B. Survey (step 7, 120 µm view, 1024x768).**
1. Run steps C1-C7 below on the full overlap.
2. The overlap rows are the row blocks that show 4 rims per period. Tip rows show only 2.
3. Get the comb extent (first and last finger) and exclude the outermost interval at each end.
4. P0 comes from the comb fit over ≥ 6 periods.
5. Classification **C1**: the pairing rule (C6) using all periods.
   - At a pixel of 117 nm: narrow gaps 14-22 px, fingers 27-37 px, wide gaps 36-92 px. Enough to classify, too coarse to measure the answer.

**C. Per measurement frame (M1, M2).** Float image, no global flattening; every level used below is local.

1. **Overlap rows.** Use row blocks of 48 rows. Keep blocks whose profile has 4 ± 0 rim peaks per P. Require ≥ 200 rows in total (gate G4).
2. **Skew.** Find φ in ±3° (step 0.05°, then golden-section refinement) that maximises the variance of the row-averaged profile. Each row is shifted by −(y − y_c)·tanφ, using linear interpolation at sub-pixel shifts.
3. **Block profiles.** One de-skewed mean profile f_b(x) per block, giving 4-16 blocks. Smooth with a Gaussian of σ = 0.7 px.
   - Noise level ν = 1.4826·MAD(diff(f_b))/√2.
4. **Rims.**
   - Peaks of f_b with prominence ≥ 5ν.
   - E_pk = vertex of a 3-point parabola.
   - Extra peaks, such as the thin arms under the fingers on seeds 3 and 7 [P] or debris, are removed in step 5.
5. **Comb fit.**
   - Assign rims to 4 phase families by ((E_pk − x0) mod P)/P, with P seeded from P0·(pixel at 120 µm)/(pixel at H).
   - Joint least squares: x = x0_f + k·P, with one common P and 4 offsets.
   - Reject rims with residual > 3 px. Refit.
   - **Anti-harmonic check**: if the fit at P/2 has interval mismatches < 5 % (gaps nearly equal), keep P only if the 4-family fit residual is ≥ 30 % lower than at P/2.
   - Independent pitch P_acf: autocorrelation peak of the block-mean profile near P, refined by a parabola.
6. **Finger versus gap.**
   - Interval type t = family index of the left rim (0-3). W_t = median peak-to-peak width (convention-free).
   - Hypothesis H_even: types 0 and 2 are fingers. H_odd: types 1 and 3 are fingers.
   - For each hypothesis: D_f = |W_finger1 − W_finger2| / mean, D_g = same for the gaps.
   - Choose the hypothesis with D_f < D_g. Required margin: D_g − D_f ≥ 0.2. On the sandbox seeds D_g ≈ 0.6-1.3 and D_f ≈ 0.
   - Brightness is never used: fingers can turn darker than gaps [P].
   - The result must agree with C1, registered through the fact that S1 was centred on the C1 narrow gap.
   - **Tie-breaker** when the margin < 0.2 or C1 disagrees (root-continuity cue, [G]): in the survey frame, follow each interval's centre line along y. A finger's line reaches its body or anchor block without crossing a rim. A gap's line crosses a block-edge rim at both ends.
7. **Edge triplets per rim.**
   - L and R = median of the central 50 % of the neighbouring intervals.
   - For a gap neighbour, take the floor level from the half of the gap nearer this rim, using samples at 20-50 % (or 50-80 %) of the gap width. This allows a sloped or asymmetric floor (shading [G]).
   - Left flank point: where f = (f_pk + L)/2, searching left from the peak. Right flank point: where f = (f_pk + R)/2, searching right. Linear interpolation between samples gives sub-pixel positions.
   - If there is no rim (pure step), all three positions collapse to one half-maximum between L and R.
   - Also record a local erf fit to each gap-facing flank, giving σ_x for gates and L2.
8. **Gaps.** For each gap interval between rim a (right edge of the left finger) and rim b (left edge of the right finger):
   - E_out: g = b.left_flank − a.right_flank
   - E_pk: g = b.pk − a.pk
   - E_in: g = b.right_flank − a.left_flank
   - Widths are computed the same way, for logging and for the closure gate.
9. **Narrow type.** The gap type with the smaller median. Also log the ratio g_wide/g_narrow.
10. **Aggregate.**
    - Per distinct narrow gap: median over blocks.
    - Answer: mean over the distinct narrow gaps (4 across M1 and M2).
    - SE = max(SD of per-gap values / √n_gaps, 1.4826·MAD over all block values / √n_blocks).
11. **Convert.** g [m] = g_px · pixel · cos φ.
    - pixel = readout `pixel`, read one frame after the last mag change. Cross-check against hfw/1024 and 0.127/mag/1024; log any mismatch > 0.1 %, and the readout wins.
    - Tilt is 0, so there is no projection correction. If G2 shows residual tilt θ ≤ 0.02 rad, the effect is ≤ θ²/2 = 0.02 %, ignored.
    - Scan rotation only rotates the raster. Isotropy of x and y pixels is checked offline (§6).
12. **Unit assertion.** 1e-8 < value < 1e-3 m.

**Deviations from the playbook, and why.**
1. **No finger-type classifier.** G3 identity is "finger versus gap" plus "interior of the comb". The proof is the alternation argument in §1.
2. **Tighter blur gate.** The playbook's G5 (σ ≤ feature/10) allows 163 nm of blur on a 1.63 µm gap. The rim makes the E_out half-maximum move outward by roughly 0.2-0.3σ per edge [G], up to about 2 × 0.3 × 163 = 98 nm, which is 2× the tolerance. New gate: σ_x ≤ min(2 px, 0.03·g).
3. **The playbook's closure 2w + g1 + g2 = P is an identity** when all four terms come from the same edges. Here the closure uses P_acf, which is convention- and edge-free, against w_m + w_f + g_n + g_w from medians. Fingers are not assumed equal.
4. **H is clamped to 30-40 µm** rather than plain 2.2·P, so the rim stays ≥ 3 px wide [G] and the gap ≥ 40 px.
5. **The confirmation frame is a fresh site 2P away**, not a repeat, so it adds distinct gaps under the dose rule.
6. **An explicit contrast/brightness step** (step 3), because autos are locked and the start is set for 4 kV BSE.
7. **Cross-challenge convention feedback** from um-mems-width (§5). This is a pre-registered rule, not a value transfer. That it is allowed is [G]; confirm with the organisers.

## 4. Error budget

Sizes are for the worst case, a 1.63 µm gap (tol 49 nm), and in brackets for 2.55 µm (tol 77 nm).

| Source | Estimate | % of the 1.63 µm gap | Basis / control |
|---|---|---|---|
| **Edge convention wrong** (E_out vs E_pk) | ≈ 190 nm | 11.6 % (7.4 %) | [P] seed 4. Settled offline (§6) and by the width reply. Residual after tests: ≤ 1 % [G] |
| Focus / astigmatism residual | 10-15 nm after L2 (29 nm seen) | 0.6-0.9 % | [P] ours vs autos: −0.1 to −1.2 %. L2 plus G5 sensitivity check |
| Blur-shape bias of half-max with a rim | ≤ 2 × 0.2σ ≈ 15 nm at σ ≈ 35 nm | 0.9 % | [G]. Gate σ ≤ 2 px; measured from the L2 focus series |
| Pixel scale | ≤ 0.1 % | 0.1 % | [G]. Readout plus stage-shift test |
| Skew after correction | < 0.01 % | ~0 | cos φ applied |
| Residual tilt ≤ 0.02 rad | ≤ 0.02 % | ~0 | G2 |
| Random edge noise (≥ 200 rows × 4 gaps) | 2-4 nm | 0.2 % | [G] |
| Gap-to-gap variation | 5-10 nm | 0.3-0.6 % | [P] repeat spreads 9-10 nm |
| Dose growth at 2.5 kV (~13 frames on S1 incl. L1) | < 5 nm | < 0.3 % | [P] 3.128 → 3.129 µm over 6 frames |
| Trench-floor shading asymmetry | ≤ 10 nm with local levels | 0.6 % | [G]. Offline comb-L vs comb-R test |
| Thin arms / debris in gaps | ≤ 5 nm after rejection | 0.3 % | Row-block median and comb fit; dust absent in scored runs |
| Detector lag along the fast scan | ~0, shifts both edges equally | ~0 | [G]. srot 90° vs 270° test |
| Partition error (finger read as gap) | Catastrophic: reports 3-4 µm or the wide gap | — | Prevented by G3 / G8 / G9, not budgeted |

- **Root sum, convention excluded:** about 27 nm.
  - 1.7 % of 1.63 µm: q ≈ 0.72 if q is linear [G].
  - 1.1 % of 2.55 µm: q ≈ 0.82.
  - This misses the tol/4 design target on the narrowest sandbox gap. Focus and blur dominate, which is why L2 and G5 are strict.
- **The edge convention is the only term that can by itself exceed the tolerance.** The offline program in §6 exists to remove it.

## 5. Submit gates and fallbacks

Gates are evaluated after M2. Confidence = weighted fraction of gates passed. It is logged and never blocks a submit.

| Gate | Pass condition | On failure |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | Second align round. If transmission < 50 % after 2 rounds, continue with 4× dwell everywhere |
| G2 geometry | tilt, rot readouts ≤ 0.02 rad from 0; srot ≤ 0.02 rad from target; fingers within ±3° of vertical | Re-set once (1 write), re-read after one frame. If tilt is still > 0.02, divide by cos(tilt) only if the squash axis is along x (known from the view rule) |
| G3 identity | comb recognised; ≥ 4 full periods in the survey; pairing margin D_g − D_f ≥ 0.2; C1 equals the fine classification; interval not at a comb end or tip | Tie-breaker cue. If still ambiguous, take the hypothesis whose narrow gap is < the finger widths (true on all 3 sandbox seeds [P]) and flag low confidence |
| G4 sampling | narrow gap ≥ 40 px; rim FWHM ≥ 3 px [G]; ≥ 200 overlap rows per frame; ≥ 3 distinct narrow gaps over M1 + M2 | Gap < 40 px or rims merged: set H ← H/1.5, re-centre, re-measure (≈ 8 s, 3 writes). Too few rows: move along the fingers to the overlap centre |
| G5 sharpness | σ_x ≤ min(2 px, 0.03·g); S significance ≥ 10; in the L2 series, \|g(f0) − g(f0 ± 8 µm)\| ≤ 0.75 % | Repeat L2 once at a new focus site (≈ 15 s, 15 writes), then re-measure at fresh sites |
| G6 stability | saturation < 1 %; `charging` off; mean brightness M1 vs M2 within 5 %; narrow gap from M1 vs M2 within 0.75 % (tol/4) | Saturation: contrast step and re-acquire. Disagreement: acquire M3 at S1 + 4P and take the median of 3 |
| G7 precision | SE ≤ 0.75 % of the gap | Add M3 (≈ 3 s, 1 write) |
| G8 cross-check | (i) \|w_m + w_f + g_n + g_w − P_acf\| ≤ 0.5 % of P; (ii) comb-fit P vs P_acf within 0.3 %; (iii) the two gap-facing flanks' 10-90 % widths differ < 50 %; (iv) fine g_n within 6 % of the coarse survey g_n | (i)/(ii): an edge was missed or doubled, so refit with a 2 px residual cut; if that fails, use the closure fallback below. (iii): log asymmetry; if time < 150 s, measure the other comb's narrow gap and average the two |
| G9 plausibility | 0.5 µm ≤ g_n ≤ 7.7 µm; g_n < g_w; g_n < P/3 | Partition or harmonic error: re-run C5-C6 with the other hypothesis and check that G8(i) passes |

**Policy.**
- All gates pass: submit at once.
- One or more fail, t < 200 s and fewer than 2 repairs used: repair only the failing gate, then re-measure at a fresh site.
- Otherwise: walk down the ladder below.

**Fallback ladder.** Always submit something by 420 s.
1. The gated E_out narrow gap (or the convention chosen by the pre-registered rule below).
2. The ungated fine value from M1 + M2 (+ M3).
3. **Only one gap type resolved:**
   - Wide gap and both fingers resolved: g_n = P_acf − w_m − w_f − g_w, same convention.
   - Narrow gap resolved but not the wide one: classification from C1 at 120 µm, and use the narrow value.
4. The coarse narrow gap from the 120 µm survey frame, same algorithm (pixel 117 nm, about ±2-3 % [G]).
5. The sandbox median, 2.30 µm. This is a pure guess and will almost certainly be outside tolerance; it exists only so that something is submitted.

**Pre-registered convention rule (decided before any scored run).**
- The primary convention is the winner of the §6 tests; if they tie, E_out.
- If um-mems-width was already scored with that convention:
  - Reply "correct": keep it.
  - Reply "value out of tolerance" and all of its gates passed: switch this challenge to the runner-up convention.
- Width tolerance (2 %) is far below the convention offset (6 %), so the reply discriminates.
- **Team hedge.** A second operator may re-run this challenge only if operator 1 failed. They use the pre-registered alternative convention and no values from operator 1's run.

## 6. Offline validation

**Replay corpus.**
- On dev seeds 1, 2, 3, 4, 6 and 7, run `apply_challenge_start(inst, "um-mems-gap")`, then the full live state machine without submitting.
- Save every frame, readout and write.
- All image code is tested on these replays.
- Holdout seeds 5 and 10 are used once, after the code is frozen.

**References** (none is ground truth):
1. **Autos-based repeat.** After the sandbox autoFocus and autoStig, measure 4 fresh narrow gaps.
2. **Varrun's geometry files.** They give finger positions and moving/fixed types on all 6 dev seeds.
   - They check the partition, the alternation, the comb-end exclusion, and that min(g_a, g_b) is the narrow gap beside a moving finger.
   - Their gap values (rim-jump convention, about ±0.1 µm) only catch gross errors.

**Convention tests.** Fresh sites for every frame, so 15 kV dose does not matter. ≥ 3 narrow gaps each. Seeds 1-4.
- **(a) kV invariance.** Measure at 2.5, 8 and 15 kV ETD and at 5 kV BSE. The convention whose gap spread is ≤ 1 % across kV is the geometric edge. Prediction [G]: E_out is invariant and E_in moves with kV. The BSE half-max step, with no rim, is a rim-free reference.
- **(b) Magnification.** Measure at H and H/2. Rim width constant in µm means it is physical; constant in px means it is blur.
- **(c) Tilt.** Using the measured view rule [P], set rot so that the finger-width axis is the squashed axis, then tilt 0.3 rad.
  - The top width should scale exactly as cos θ under the correct top-edge convention.
  - A sloped-sidewall band shows up as one-sided widening or narrowing; an edge glow does not.
  - Rule: E_out wins unless another convention wins (a) and (c) by > 2× its error.

**Synthetic profile unit tests** (no instrument needed). Profiles with known edges, rim width 1-6 px, asymmetric floors, blur σ 0.5-4 px, noise, and bright lines inside gaps.
- Each convention must be recovered within 0.05 px at σ ≤ 2 px.
- The pairing classifier must be correct for g_w/g_n from 1.2 to 6 and finger-width mismatch ±10 %.
- The gaps g_w/g_n = 1.05 must be flagged as ambiguous.

**Instrument tests.**
- Stage-shift scale: 20 µm move against cross-correlation, within 0.3 %.
- Pitch along y at srot 0 against along x at srot π/2: within 0.2 % (isotropy).
- srot 90° against 270°: narrow gap within 0.5 %.
- Left comb against right comb: within 1 %, otherwise measure both live.
- srot keeps the image centre: centre shift < 1 µm.
- Sign of stage moves under srot = π/2.
- Is a multi-control `set` one write in the ledger?
- Which L1 centre is correct, wd or start focus?
- σ_x in focus at 2.5 kV, spot 6: is ≤ 2 px at 30-39 nm reachable? Otherwise test spot 5.

**Robustness.**
- Fault injection: every 7th call times out, plus one 503.
- The run still submits before 420 s with ≤ 120 writes.

**Go-live gate.**
- 6/6 dev seeds within tol/2 (1.5 %) of the autos-based reference under the chosen convention.
- Partition and narrow-gap identity correct on 6/6 against Varrun's geometry.
- All gates pass on ≥ 5/6.
- Run time ≤ 120 s on ≥ 5/6, writes ≤ 90.
- Then one untouched pass on holdout seeds 5 and 10.
- The fake instrument is used only for the state machine and timeouts, never for gap values: it draws fingers about 10 % wider than its truth [F].

## 7. Open questions

**Needs a sandbox experiment.**
1. **Edge convention**: tests (a)-(c) above. This is the deciding risk.
2. Is the rim an edge glow (E_out geometric) or a sloped sidewall (E_out = bottom, E_in = top)? If sloped, which width does "gap" mean? Assumed: minimum clearance = E_out [G].
3. Is the trench floor at 2.5 kV ETD symmetric, or shaded by detector position? Settled by the left/right comb and flank-width tests.
4. The in-focus blur at 2.5 kV, spot 6, and whether G5 (σ ≤ 2 px) is reachable at all.
5. Finger overlap length against the ≥ 200-row requirement. Is the root-continuity tie-breaker visible at 120 µm?
6. Are all narrow gaps on a comb equal, and equal between the left and right combs? Could the rotor be offset?
7. Do the thin arms (seeds 3 and 7) cross the gaps as bands or run inside them as lines?
8. Dose: does the 120 µm L1 series plus M1 change the gap at 2.5 kV over about 13 frames?
9. L1 centre: does true focus sit near wd or near the start `focus` in this start state?
10. Does `wobble` need to be on for `apMeta` to update? Are 2 gun rounds enough from 4 % transmission?
11. Is a multi-control set one write? Does srot rotate about the image centre? What is the stage-move sign under srot = π/2?
12. Is using our own um-mems-width server reply to choose the convention acceptable? Confirm with the organisers.

**Guesses this strategy relies on.**
- E_out as the default convention.
- Equal moving and fixed finger widths. Only used for the wide-gap estimate in §1; the algorithm does not assume it.
- q linear in error.
- Blur bias of 0.2-0.3σ per edge.
- Rim ≥ 3 px at H ≤ 40 µm.
- Map frame positions (0, ±0.3 mm).
- The L1 centre rule.
- σ² parabola focusing.
- Stig probe ±0.15 with extrapolation up to ±0.4.
- 10 s HTTP timeout.
- Lowering tilt is safe.
- Root-continuity tie-breaker.
- Coarse survey accuracy of ±2-3 %.
