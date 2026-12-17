# um-pic-grating-duty: duty cycle of the grating coupler, raised (unetched) tooth width divided by tooth pitch (dimensionless)

## 1. What is measured

**Definition.**
- d = w / p, a dimensionless ratio.
  - w is the width of one raised, unetched tooth, measured perpendicular to the teeth.
  - p is the centre-to-centre pitch of adjacent teeth, from the same teeth in the same frame.
- **Which edges.** The two wall positions that bound the raised interval. A wall position is the location of the height step in the top-down projection. It is estimated by a forward-model fit (section 3, step 6), not by a threshold.
  - For vertical walls, this is the top width and also the base width.
  - With sloped walls, top and base differ. We report the projected step position, close to mid-height [G]. Whether the walls are sloped is settled offline (section 7).
- **Why the definition must be strict.**
  - A shift of δ per edge changes d by 2δ/p.
  - Line centre versus outer side moved MEMS widths by about 6 %, about 90 nm per edge [P]. On this grating that would be a 20 % error in d.
- **Polarity.** Swapping tooth and groove reports 1 − d. The relative error of a swap is |1 − 2d|/d. That stays within 3 % only for 0.493 < d < 0.508. Polarity must therefore be proven (section 3, step 5), not assumed from brightness.
  - MEMS fingers were sometimes darker than gaps [P], so brightness alone is not proof.
- **Uniformity.** The brief speaks of "the" duty cycle, so we assume the grating is uniform (not apodized) [G]. Uniformity is tested in every run (gate G3b).
- **Expected range.**
  - Pitch 0.87-1.03 µm on sandbox seeds 2 and 4 [P].
  - No duty was ever measured. The fake errors (+31/−44/−33 %) carry no truth [F].
  - Prior 0.35-0.65 [G], from typical grating-coupler designs.
  - Plausibility window 0.2-0.8 until dev seeds give a measured range.
- **Tolerance.**
  - ±3 % relative, i.e. ±0.015 absolute at d = 0.5.
  - In metres, almost all of it is on w: ±0.03·w, i.e. ±9 to ±20 nm for w = 0.30-0.67 µm. That is about ±13 nm at w = 0.45 µm, or ±7 nm per edge.
  - At our measurement pixel of about 10 nm, the whole tolerance is about 1.3 px on the width.
  - Pitch error contributes almost nothing: 0.01-0.14 % on the grating, measured as self-consistency [P].

## 2. Instrument plan

Tier B: target submit ≤ 120 s, soft deadline 200 s, hard deadline 420 s.
- Write plan about 67-75, against the playbook's planning limit of 90.
- Optional refinement stops at 130 writes. Never pass 175 writes before submit.

Deviations from the playbook and the grating-pitch recipe, with reasons:
- **Measurement hfw is about 11·p (9.6-11.3 µm), not 15 µm.**
  - At 15 µm, a 0.45 µm tooth is 31 px, below the playbook's 40 px minimum.
  - At 11·p, the period is about 93 px and a d = 0.5 tooth is about 46 px, with about 11 periods in view.
- **Intermediate focus at a 40 µm view.**
  - L1 can leave about 110 µm of defocus at close-up, and the grating was invisible at that defocus [P].
  - The blur parabola at 10 µm therefore cannot start straight from L1.
- **A third frame at srot + π.** It cancels scan-direction (fast-scan lag) bias on edge positions [G].
- **A different default edge convention** (section 3).

Fixed settings for the whole run:
- hv 1.5 kV, ETD detector. This was the only setting with flat brightness over 8 frames on the grating [P]. Locate at 1.5 kV found the grating [P].
- tilt 0, rot 0.
- Beam shift 0. The start shift is about 12 µm per axis [P].

| # | Step | View (hfw / mag / pixel) | res, dwell | srot | Writes | s |
|---|---|---|---|---|---|---|
| 0 | Schema; read vacuum, beam, wd, wdMin, frameTime. One set: tilt 0, rot 0, srot 0, bsX = bsY = 0, hv 1500, ETD, res 512x384, dwell 6e-7, mag 100. | 1.27 mm / 100 / 1.24 µm | 512x384, 0.6 µs | 0 | 2 | 5 |
| 1 | Column: gun (parabola on log transmission, up to 2 rounds; the start is 4 %), then aperture and stig-centre trilateration. Wait one frame before every panel read [P]. Gate G1. | – | – | 0 | ≤ 25 | 20 |
| 2 | Map: 2 frames at mag 100, joined; grating recogniser = wide end of a long wedge, cutoffs 35/25/15 % [P]. | 1.27 mm | 512x384 | 0 | 2 | 6 |
| 3 | Move to the wedge wide end; mag 1058; set srot so the wedge axis is horizontal, which makes the teeth vertical and visible to S. Histogram check, brightness/contrast correction if needed. | 120 µm / 1058 / 117 nm | 512x384, 0.6 µs | s₁ | 2 (+1) | 3 |
| 4 | L1 focus: S sweep 5 frames over ±300 µm about `wd` (or start focus ±600 µm), then 3 + 3, vertex from all readings [P]. | 120 µm | 512x384, 0.6 µs | s₁ | 11 | 12 |
| 5 | Re-detect and centre the grating; zoom to 40 µm (mag 3175). From this frame read the coarse pitch p₀ (row FFT, anti-harmonic), the teeth angle φ to 0.1°, the grating extent, and the taper plateau level (polarity cue C1). Set srot so the teeth are vertical. | 40 µm / 3175 / 39 nm | 512x384, 0.6 µs | s₂ | 3 (+1) | 3 |
| 6 | Intermediate focus: S sweep ±150 µm, 5 frames + 3, on the teeth (11.6 native px per period) and the grating outline. | 40 µm | 512x384, 0.6 µs | s₂ | 8 | 9 |
| 7 | Move to the sacrificial site: offset along the teeth by 0.75 × field height, only if the grating extent along the teeth is at least 2.2 field heights; otherwise stay. Set mag for hfw_m = 11·p₀, i.e. mag = 0.127/hfw_m ≈ 11 200-13 200. | 9.6-11.3 µm / about 9.4-11 nm | 512x384, 0.6 µs | s₂ | 1-2 | 2 |
| 8 | L2 blur parabola: 4 frames at focus offsets −16, −5, +5, +16 µm; blur metric M (section 3, step 8); set the vertex and take 1 verification frame. Add one frame at ±30 µm if the vertex falls outside the range. | hfw_m | 512x384, 0.6 µs | s₂ | 5 | 6 |
| 9 | Only if the fitted σ > 0.05·p after step 8: stigX at ±0.15, stigY at ±0.15, a parabola on M per knob (skip a flat knob), then 2 refocus frames. | hfw_m | 512x384, 0.6 µs | s₂ | 0 or 7 | 0 or 8 |
| 10 | Back to the measurement site; one set: res 1024x768, dwell 2e-6 (frame about 1.6 s). Wait frameTime + 0.05 and discard the first partial frame [P]. Acquire M1, M2. Histogram check. | hfw_m | 1024x768, 2 µs | s₂ | 1-2 | 6 |
| 11 | srot = s₂ + π; acquire M3. | hfw_m | 1024x768, 2 µs | s₂ + π | 1 | 3 |
| 12 | Compute, run the gates, submit. | – | – | – | 1 | 2 |

**Totals.**

| Case | Writes | Nominal time |
|---|---|---|
| Without stig, without B/C corrections | 67 | about 77 s |
| With stig | 74 | about 85 s |
| With 3 brightness/contrast corrections | up to 77 | – |

- With network overhead the expected time is 100-120 s, decay factor about 0.80.
- The worst live run of the nearest relative (grating pitch) was 154 s [P].
- That leaves at least 80 s for one gate repair before the soft deadline.

**Stage moves at srot ≠ 0** [G, sign to verify offline]:
- Stage Δ = −pixel·R(−srot)·(u − 512, v − 384), valid at tilt 0 and rot 0.
- Both sites (sacrificial and measurement) are computed in stage coordinates from the step 5 frame. Returning to the site is then a pure stage move.

**Safety and freshness.**
- Never change wd. Read `touchAlarm` after every stage move.
- HTTP timeout about 10 s [G]. Retry reads and idempotent sets 3 times, including read timeouts [P].
- Never auto-retry submit.

## 3. Measurement algorithm

The OPM specialisation:
- Orientation: teeth vertical, profile along x, the fast scan axis.
- Profile: a row-aligned mean, then folded into one unit cell.
- Estimators: period from the comb fit, edges from the forward-model fit.
- Formula: d = (e₂ − e₁)/p.

Scale, skew and any residual uniform squash multiply w and p equally and cancel. Only the edge positions and the polarity matter.

**Step 1: Preprocess** each 1024x768 frame (M1, M2, M3).
- Convert to float. Clip check: count of saturated pixels.
- Remove slow background:
  - Median-filter with a window of 1.2·p along x, which erases the grating.
  - Fit a 2nd-order 2-D polynomial to the result and divide by it, so charging gradients do not bias plateau levels.

**Step 2: Coarse period.**
- Take the mean over all rows of the image and compute the autocorrelation and FFT.
- Anti-harmonic rule [P: the third harmonic dominates]:
  - Choose the smallest fundamental f₀ such that the 3 strongest peaks all lie at k·f₀ (k ≤ 6) within 1 bin.
  - The period must lie in 0.5-1.5 µm and within 5 % of p₀ from step 5 of the plan.

**Step 3: Row alignment** (handles skew and curved focusing-grating teeth).
- Split the rows into 24 bands of 32 rows and average each band to b_k(x).
- Phase of the fundamental: φ_k = arg Σₓ b_k(x)·e^(−2πix/p). Shift s_k = −φ_k·p/2π, unwrapped across bands.
- Fit s(y) = a + b·y + c·y², weighted by the fundamental amplitude.
  - c ≠ 0 absorbs tooth curvature. With R = 30 µm the sagitta over the frame height is about 0.23 µm, a quarter period [G that the teeth are arcs].
  - Residual RMS must be ≤ 0.15 px (gate G4).
- Shift each row by −s(y) with Fourier sub-pixel shifting.
- The local tilt of the teeth, atan(ds/dy), scales w and p alike, so it cancels.

**Step 4: Pitch and fold.**
- On the aligned mean profile, find edge candidates with derivative-of-Gaussian extrema (σ_d = 1 px).
- Least-squares comb fit x_n = x₀ + n·p separately for the two edge families. p = mean of the two.
  - Cross-check against the FFT peak refined by a parabola, within 0.3 % (G8).
- Fold every aligned pixel: u = ((x − x₀) mod p)/p.
  - Bin into 400 bins (about 0.23 px per bin at 93 px per period), median per bin, giving the folded profile F(u) and its per-bin standard error.
  - About 11 periods × 768 rows gives about 8 400 samples per period.
- Also keep one profile per period (that period, all rows) for the per-tooth statistics.

**Step 5: Polarity.** Which interval of F is raised. Cues are computed on F and logged.
- **C1, taper continuity.**
  - The raised teeth are unetched SiN at the same level as the taper/slab that feeds the grating. The taper is SiN per the photonic masks [P].
  - In the step 5 frame (40 µm, same hv and detector), take the median taper plateau level, normalised by the same background method.
  - In F, take the two plateau levels L_A and L_B as medians of the central 40-60 % of each interval, avoiding rims.
  - Raised = the interval whose level is nearer the taper level.
  - Conclusive only if |L_A − L_B| ≥ 5 standard errors and the nearer gap is less than half the farther gap.
- **C2, rim asymmetry** (SE physics [G that the simulator renders it]).
  - In SE images a step edge shows a bright peak at the top corner, with a slow tail onto the upper plateau and a sharp drop, often a dark shadow dip, on the lower side.
  - For each edge peak, compute the skew as (area within 3σ on the left of the maximum) − (area on the right).
  - Use only the antisymmetric combination over the two edges of one interval, so a one-sided ETD shading asymmetry (same sign on both edges) cancels.
  - Raised = the interval into which both tails point. Also check for dips: a dip within 2σ of a wall marks the lower side.
  - Conclusive if the antisymmetric skew exceeds 3 standard errors.
- **R, offline rule.** The polarity relation (C1 sign and C2 sign at 1.5 kV ETD) calibrated on 6 dev seeds against tilt parallax (section 6). It is used only if it held 6/6.
- **Decision.**
  - C1 and C2 conclusive and agreeing → accept.
  - One inconclusive → accept the other if it agrees with R.
  - Conflict, or both inconclusive → R, and gate G3c fails.
  - No validated R → the C2 result if conclusive, else C1, else the brighter plateau; confidence low.
- M3 at srot + π is mirrored. Its polarity is decided independently and must match.

**Step 6: Edges, the forward model (primary).**
- Fit to F(u), with the raised interval [e₁, e₂] from step 5:
  - F(u) = G_σ ⊛ [ B + D·T_[e₁,e₂](u) + A₁·r(u − e₁) + A₂·r(e₂ − u) ], periodic in u.
  - T is the top-hat. r(t) = exp(−t/λ) for t ≥ 0, else 0: a rim decaying into the raised side [G shape].
  - A second shape (a symmetric Gaussian rim) is fitted too. The shape with the lower residual on dev seeds is frozen before going live.
  - Free parameters: B, D, A₁, A₂, λ, σ, e₁, e₂ (8). Fitted with `scipy.optimize.least_squares`, initialised from E_pk with σ from step 8.
  - Separate A₁ and A₂ absorb detector-side asymmetry.
- Output: d_model = e₂ − e₁ (already in units of p), the fitted σ in px and nm, and the reduced χ².
- Also record, for the second operator and for diagnostics (playbook §7.5):
  - d_out from E_out (half-maximum on the outer flank of each rim).
  - d_pk from the rim peaks.
  - d_in from the inner flanks.
  - d_bse = the half-max width, when a BSE frame exists.

**Why the default convention deviates from the playbook (E_out).**
- Here the blur σ (20-40 nm expected [G]) is 3-6× the per-edge tolerance of about 7 nm.
- The position of a half-maximum on a blurred, rimmed edge moves by a fraction of σ.
- The model fit carries σ as a parameter, so the fitted wall position does not move with σ by construction.
- Final selection between model, E_out and E_pk is made offline by the invariance tests in section 6. The second-ranked convention becomes operator 2's pre-registered alternative.

**Step 7: Per-tooth statistics and uniformity.**
- Fit each per-period profile with σ, λ, A₁/A₂ fixed from the folded fit, which gives d_n.
- Median and SE = 1.4826·MAD/√N, with N ≥ 8.
- Linear regression of d_n on n. If |slope|·N > 0.015·d, the grating is non-uniform:
  - flag it, and report the median of the teeth nearest the centre of the grating length (estimated from the step 5 frame) [G].

**Step 8: Blur metric for L2 and gate G5** (also used in plan steps 8-9).
- From the 512x384 focus frames, compute row-aligned FFT harmonic amplitudes A_k at k·f₀.
- M = Σ_{k=2..K} w_k·ln(A_k/A₁)/(k² − 1), with K the highest harmonic above 3× the noise floor and w_k ∝ amplitude SNR.
- Under Gaussian blur, M = const − 2π²σ²/p². Since σ² is quadratic in defocus, fit M(f) = a − b(f − f₀)² and take f₀.
- No thresholds are involved. It uses the strong third harmonic [P].
- Expected sensitivity [G]: 16 µm defocus gives about 0.16 µm blur diameter, which attenuates A₃ to about 0.3 of its in-focus value. That is easily measured.

**Step 9: Combine.**
- d_0 = mean(d_model(M1), d_model(M2)).
- d_π = d_model(M3).
- d = (d_0 + d_π)/2. If G8 fails, use the median of the three.
- Pitch in metres = p_px·pixel, with pixel read one frame after the last mag change and cross-checked against hfw/1024. It is logged and plausibility-gated only.
- Submit `value = d`, a bare float, after asserting 0.05 < d < 0.95.

## 4. Error budget

Relative error in d, for d = 0.5, p = 0.93 µm, pixel 10 nm, w = 465 nm.

| Source | Estimated size | Basis | Against 3 % |
|---|---|---|---|
| Pixel scale, mag, uniform squash, residual tilt | 0 (cancels) | ratio from one profile | – |
| Pitch estimate (comb fit) | ≤ 0.05 % | 0.01-0.14 % self-consistency [P] | negligible |
| Noise on folded edges | about 0.05 px per edge → 0.15 % | 8 400 samples per period [G] | small |
| Row-alignment residual (≤ 0.15 px RMS) | ≤ 0.1 % | symmetric broadening, absorbed in σ | small |
| Blur bias, model fit with the right rim shape | ≤ 1 nm per edge → 0.4 % | by construction [G] | small |
| Blur bias if E_out were used | about 0.3σ ≈ 10 nm per edge → 4 % | [G] | **fails**: reason for the deviation |
| Edge convention / rim model, after offline selection | ±3 nm per edge → 1.3 % | target of the section 6 invariance test | main residual |
| Edge convention, unvalidated | up to 90 nm per edge → 40 % | MEMS 6 % width shift [P] | catastrophic |
| Scan-direction asymmetry (lag), after averaging srot 0 and π | ≤ 0.3 % | [G] | small |
| Detector-side shading asymmetry | ≤ 0.3 % | separate A₁/A₂ [G] | small |
| Dose or charging growth between frames | ≤ 0.5 % (gated) | 1.5 kV brightness flat [P]; width growth at 1.5 kV untested | gated by G6 |
| Sidewall slope (top versus base) | 0 if walls are vertical; about 7 % for 85° walls, 200 nm deep | [G] | definition risk, section 7 |
| Polarity swap | 0 or \|1 − 2d\|/d (e.g. 40 % at d = 0.4) | – | catastrophic, sections 3 and 5 |
| Apodization / non-uniform duty | unknown | [G] | flagged by G3b |

- **RSS of the non-catastrophic terms:** √(0.15² + 0.1² + 0.4² + 1.3² + 0.3² + 0.3² + 0.5²) ≈ 1.5 %. That gives q ≈ 0.75 if q is linear in error [G].
- **Success therefore hinges on three binary or systematic items:** polarity, edge convention, and wall definition. All three are settled offline before the live run.

## 5. Submit gates and fallbacks

The agent always submits. Gates only decide whether to spend time repairing.

| Gate | Pass condition | Repair if it fails (only while t < 200 s and fewer than 2 repairs used) |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | second align round; if the gun stays below 50 %, continue with dwell 4 µs |
| G2 geometry | tilt, rot read 0 ± 0.02 rad; srot = intended value ± 0.02 rad (read after one frame) | re-set (1 write) |
| G3a identity | periodic pattern, f₀ period 0.5-1.5 µm and within 5 % of p₀; located at the wedge wide end | step back to 40 µm, re-detect (3 writes, 6 s) |
| G3b uniformity | \|slope\|·N ≤ 0.015·d | no repair; use the central teeth; confidence lowered |
| G3c polarity | C1 and C2 conclusive and agreeing (or one conclusive plus R) | no live repair (tilt parallax slides the view out, section 6); use rule R; confidence lowered |
| G4 sampling | period ≥ 80 px; min(w, p − w) ≥ 40 px (≥ 30 px accepted with a flag); ≥ 8 periods; row-fit residual ≤ 0.15 px | if min(w, p − w) < 40 px and periods > 10, zoom so hfw = 25·min(w, p − w) while keeping ≥ 8 periods (1 write + 2 frames, 5 s) |
| G5 sharpness | σ_model ≤ 0.1·min(w, p − w) (about 4 px); S significance ≥ 10; reduced χ² ≤ 3 | one more blur-parabola round at ±8 µm, plus stig if not yet done (5-12 writes, 6-14 s), then re-measure on a fresh site |
| G6 stability | saturation < 1 %; `charging` readout off; mean change M1→M2 < 5 %; x₀ shift M1→M2 < 1 px; d(M1) − d(M2) within 0.75 % (tol/4) | fresh site one field height along the teeth, dwell 1 µs, 3 frames; use the earliest frame if a monotonic drift is seen (3 writes, 8 s) |
| G7 precision | SE of d_n ≤ 0.75 % of d | 2 extra frames at srot s₂ (0 writes, 4 s) |
| G8 cross-check | d_0 and d_π within 1 % (tol/3); comb pitch vs FFT within 0.3 %; M3 polarity = M1 polarity | another srot 0 / π pair on a fresh site (3 writes, 8 s); if it fails again, use the median of all frames |
| G9 plausibility | 0.2 ≤ d ≤ 0.8 (to be narrowed to the dev range ± 0.1); pitch 0.6-1.4 µm | if the pitch fails, redo step 2 with the next harmonic family; if d fails, check whether the polarity flip 1 − d falls in range and C2 supports it |

**Fallback ladder**, in order:
1. The gated value.
2. The ungated fine value, median of M1-M3.
3. If the dev seeds show the duty constant across seeds within 1 %: that dev value.
4. The coarse value from the 40 µm frame: a fold over about 40 periods at 39 nm pixels, expected error 3-8 % [G].
5. 0.5. Under a polarity swap this one answer cannot be wrong.

Deadlines:
- Hard deadline 420 s: submit the best rung reached.
- The writes counter is never allowed to pass 175 before submit.
- Confidence = weighted fraction of gates passed. G3c and G5 weigh most. Confidence is logged for calibration and never blocks a submit.

## 6. Offline validation

**Synthetic unit tests** (no instrument; our own generator, since the fake grating model is unverified [F]).
- Rendered profiles cover:
  - d ∈ [0.3, 0.7] and p ∈ [0.8, 1.1] µm;
  - rim shapes (exponential and Gaussian), λ 0-80 nm, A₁ ≠ A₂;
  - σ 0-0.1·p, Poisson noise at 1.5 kV-like SNR;
  - skew ±3° and curvature R ≥ 20 µm;
  - background gradients.
- Pass criteria:
  - d_model within 0.2 % over the whole grid;
  - the anti-harmonic rule never picks p/3;
  - C2 picks the right polarity at ≥ 99 %;
  - the blur metric vertex lies within 2 µm of the true focus in a simulated focus sweep.

**Sandbox replay corpus, dev seeds 1, 2, 3, 4, 6, 7** (never seeds divisible by 5).
- `apply_challenge_start`, then the full pipeline, saving every frame and readout.
- Then, at the measurement site, after the sandbox autoFocus and autoStig, an invariance battery (about 10 min per seed):
  1. **kV and detector:** 1.5 and 2.5 kV ETD, 5 kV BSE (no charging at 20 µm per [P]). Re-centre after each hv change, since the image shifts up to 3 µm [P].
  2. **Defocus:** focus offsets 0, ±5, ±10 µm.
  3. **Magnification:** hfw 8, 10, 15 µm.
  4. **Scan direction:** srot s and s + π.
  5. **Tilt parallax for polarity:**
     - set rot so the teeth are horizontal at srot 0, then tilt to 0.3 rad;
     - in the 40 µm frame, find the side on which wall bands appear on the taper (unambiguously raised SiN);
     - teeth whose wall bands sit on the same side are raised;
     - this gives the truth for C1, C2 and rule R.
  6. **Uniformity:** per-tooth d along the whole grating at a 15 µm view, to test for apodization.
- **Convention selection:**
  - For each convention (model with exponential rim, model with Gaussian rim, E_out, E_pk, E_in), compute the pooled spread of d over batteries 1-4.
  - Choose the one with the smallest spread. It must be ≤ 1 % (tol/3) and agree with d_bse (5 kV BSE half-max) within 1.5 %.
  - The runner-up becomes operator 2's pre-registered alternative. If polarity was the weaker link, operator 2's alternative is the opposite polarity instead.
- **Reference per seed:** the median of the selected convention over the battery (autos-based, not ground truth).
- **Go-live criterion:**
  - 6/6 dev seeds: full-pipeline d within 1.5 % (tol/2) of the reference;
  - polarity correct 6/6 against tilt parallax;
  - all gates pass on at least 5/6;
  - median time ≤ 120 s and maximum ≤ 200 s.
  - Then one untouched check on holdout seeds 5 and 10 with the same criterion, with no tuning afterwards.
- **Whether to keep M3:** if |d_0 − d_π| < 0.2 % on 6/6 seeds, drop M3 (saves about 3 s).
- **Also record:**
  - whether d is identical across seeds, which would make it a strong prior for G9 and the fallback;
  - the ledger write count of a multi-control set;
  - the srot + π centring behaviour;
  - whether stig correction changes σ by more than 10 %.

## 7. Open questions

1. **Polarity rendering.** How the simulator renders raised versus etched intervals at 1.5 kV ETD (plateau levels, rim asymmetry, shadow dips), and whether it is consistent across seeds. This is settled by tilt parallax (battery 5).
2. **Wall definition.** Are the walls vertical in the simulator? If they slope, does the organisers' duty use the top width? Test with tilt wall bands and by comparing BSE with ETD.
3. **Rim shape and convention.** Which rim shape and edge convention are invariant to kV, blur and magnification on this grating? The MEMS result (E_out matches the autos) does not transfer, because it shares the same bias.
4. **Uniformity and curvature.** Is the grating apodized, so that d varies along its length? Are the teeth curved arcs (focusing grating), and how much curvature does the frame see?
5. **Dose at the measurement view.** Charging or width growth at a 10 µm view, 1.5 kV and 2 µs dwell. Brightness stability was only shown at an unstated field of view [P]. Is the sacrificial-site offset possible, i.e. are the teeth long enough?
6. **Resolution at 1.5 kV.** Is the in-focus σ at 1.5 kV small enough (≤ 0.1·tooth, about 45 nm), or would 2.5 kV ETD, which was sharp at 20 µm [P], give a better resolution-to-charging trade?
7. **Instrument behaviour.**
   - Does gun alignment done at 1.5 kV hold?
   - Does srot + π keep the same field centred?
   - Does a combined stage + mag set count as one write?
   - Does contrast/brightness need per-view correction (a linear model, to be calibrated)?
8. **Range and fairness of priors.** The actual dev-seed duty range, used to narrow G9. Is using it as a fallback prior acceptable under the rules [G]? Confirm with the organisers, as for the teammate-hedge question.
