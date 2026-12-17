# um-pic-grating-pitch: centre-to-centre period of adjacent grating-coupler teeth, in metres (±1 %)

Evidence tags follow the playbook: **[P]** measured live in the previous sandbox logs, **[F]** seen only on the fake instrument, **[G]** guess, to be checked offline before the scored run.

## 1. What is measured

**Measurand.** The centre-to-centre distance between adjacent raised (unetched) teeth of the photonic grating coupler, measured perpendicular to the teeth, in metres.

- For a uniform grating this equals the spatial period of the tooth pattern.
- The period is the same whichever edge or rim position is used, as long as one convention is applied to every tooth. **No edge convention is needed.** Any error therefore comes from scale, geometry, or picking the wrong harmonic.
- The tooth centre is (E_rise + E_fall)/2. Its spacing, the rising-edge spacing and the falling-edge spacing must all agree. This is used as a cross-check (section 5, G8).
- If teeth are arcs (a focusing coupler), the pitch is the radial spacing, measured where the teeth are perpendicular to x (section 3, step 7).

**Expected range.**
- Sandbox seed 2: 0.8693 µm; seed 4: 1.0279 µm [P]. Both are self-consistent across zooms and agree with autos-based repeats to 0.01-0.14 %. There is no independent truth.
- Working prior: 0.8-1.1 µm [G, two seeds only].
- Plausibility window: 0.26-3.1 µm (0.3-3× the observed range, playbook G9).
- Note that p/3 for seed 2 (0.29 µm) falls inside the G9 window. **G9 does not catch the third-harmonic trap.** The anti-harmonic rule in section 3 has to.

**Tolerance in metres.**
- 1 % gives 8.7 nm (seed 2) to 10.3 nm (seed 4); 8-11 nm over the prior range.
- At the measurement pixel of 14.65 nm this is 0.6-0.7 px per period. Over the ~15 periods in view it accumulates to ~9-10 px, so the measurement itself resolves it easily.
- Design target: total error ≤ 0.25 % (≈ 2.5 nm).

**Interpretation guesses [G].**
- The grating is uniform; an apodised or chirped grating would make "the" pitch ambiguous. This is detected in section 3, step 9.
- The organisers' truth is the design pitch in world (stage) metres.

## 2. Instrument plan

**Run-wide settings.**
- hv is set to **1.5 kV, ETD in Stage 0 and never changed**.
  - Evidence: 1.5 kV is the only setting where grating brightness stayed flat over 8 frames (32 → 32 %). At 2.5 kV it drifted 42 → 55 %, and at the start settings the frame saturated fully [P].
  - The previous pitch results (0.01-0.14 % self-agreement) were measured at 1.5 kV [P].
  - Each hv change shifts the photonic image by 1.2-3 µm [P] and would force a re-centre and refocus. Not changing hv avoids that.
  - 2.5 kV ETD was sharp without charging at a 20 µm view [P]. It is the fallback only (section 5, G6).
- Tilt 0, rot 0 and beam shift 0 for the whole run. srot is 0 until locate, then set so the grating period lies along image x (the fast scan axis).
- `wd` is never touched. `touchAlarm` is read after every stage or tilt change.
- HTTP timeout ~10 s [G]. Retry reads and idempotent sets up to 3 times, including read timeouts. Never auto-retry `submit`: on a timeout, read the run status first.

**Pixel sizes used** (pixel = hfw/1024; the readout `pixel` wins, see section 3):

| hfw | mag | image pixel | period in px (0.87-1.03 µm) | periods across 1024 px |
|---|---|---|---|---|
| 1.27 mm | 100 | 1.24 µm | <1 (not resolved) | — |
| 120 µm | 1058 | 117 nm | 7.4-8.8 | 115-140 (if the grating is that long) |
| 24 µm | 5292 | 23.4 nm | 37-44 | 23-27 |
| **15 µm** | **8467** | **14.65 nm** | **59-70** | **14.6-17.3** |
| 8 µm (tie-break only) | 15875 | 7.8 nm | 111-132 | 7-8 |

**Step table.** Times assume ~1 s per write-plus-frame cycle [G]; the lessons had 47-98 s for align + locate including server stalls [P].

| # | Step | hfw / mag | res, dwell | Geometry | Writes | s | cum s |
|---|---|---|---|---|---|---|---|
| 0 | GET schema (control names, enums, mag limits), readouts: `vacuum`, `beam`, `wd`, `wdMin`, `frameTime`, `touchAlarm`. Pump or beam on if needed. | — | — | — | 0 | 2 | 2 |
| 1 | Normalise in one set: tilt 0, rot 0, srot 0, bsX = bsY = 0, hv 1500, detector etd, res 512x384, dwell 1.5e-6 (map), mag 100. Wait one frame, read `touchAlarm` and the geometry readouts (G2). | 1.27 mm / 100 | 512x384, 1.5e-6 | all 0 | 1-2 | 4 | 6 |
| 2 | Gun (gtX, gtY, gsX, gsY): ±δ probes, parabola on log(`gunTransmission`), jump to the vertex; second round because the start is 4 %. | 100 | same | — | ≤ 10 | 8 | 14 |
| 3 | Aperture (apX, apY) and stig centre (scX, scY): 3 probes plus start reading, trilaterate, set, verify. One-frame wait before every panel read (frozen meter [P]). | 100 | same | — | ≤ 12 | 12 | 26 |
| 4 | Brightness and contrast by histogram (autos are locked): median 30-55 % of full scale, 99.9th percentile ≤ 92 %, 1st percentile ≥ 3 %. Gains measured in the sandbox [G]. | 100 | same | — | ≤ 2 | 2 | 28 |
| 5 | Map: 2 frames at stage (0, −0.24 mm) and (0, +0.24 mm) [G positions; together they cover ±0.6 mm]. Join into a stage map in metres. Grating recogniser: wide end of a long wedge, brightness cutoffs 35, 25, then 15 % because pads outshine it [P]; thin outlines removed; an empty map returns nothing. | 100 | same | — | 2 | 3 | 31 |
| 6 | Move to the wedge's wide end and zoom. | 120 µm / 1058 | 512x384, 6e-7 | — | 1 | 2 | 33 |
| 7 | L1 coarse focus: 5 frames at wd + {−300, −150, 0, +150, +300} µm, then 3 + 3 around the vertex. Vertex from all readings, never only the last round (charge drift pulled one search 465 µm off [P]). Row-split horizontal-derivative sharpness S on frames decimated to native 512x384. | 120 µm | 512x384, 6e-7 | srot 0 | 11 | 12 | 45 |
| 8 | One detection frame at full resolution. Gives: wedge outline and axis angle θ_w; toothed-region mask (local band energy at 7-9 px period); tooth orientation θ_t and coarse period p_120 from the 2-D FFT. p_120 is fallback rung 5 and the prior for the next step. | 120 µm | 1024x768, 1.5e-6 | srot 0 | 1 | 3 | 48 |
| 9 | One set: stage to the **focus site** (section 3, step 0), srot = θ_t so the period runs along +x, mag 8467, res 512x384, dwell 6e-7. Stage move computed at srot 0 before rotating. | 15 µm / 8467 | 512x384, 6e-7 | srot = θ_t | 1-2 | 2 | 50 |
| 10 | L2 fine focus with metric M (section 3, step 0): 5 frames at z1 + {−120, −60, 0, +60, +120} µm (L1 left up to 110 µm at close-up [P]), then 3 at z0 + {−20, 0, +20} µm. Gaussian-MTF fit over all 8 readings. One brightness touch-up if saturation is ≥ 1 %. | 15 µm | 512x384, 6e-7 | — | 8-9 | 10 | 60 |
| 11 | Orientation residual from the last L2 frame (per-band phase fit). If the residual angle is > 1°, re-set srot. | 15 µm | — | — | 0-1 | 1 | 61 |
| 12 | One set: stage to the **measurement site** (fresh, same grating), res 1024x768, dwell 1.5e-6 (frame ≈ 1.2 s). | 15 µm | 1024x768, 1.5e-6 | — | 1 | 3 | 64 |
| 13 | Frame A, then frame B. Both are reads after `frameTime + 0.05`; no write between them. | 15 µm | same | — | 0 | 3 | 67 |
| 14 | Zoom to 24 µm, frame C (magnification cross-check, G8c). A and B are computed while C scans. Skipped if t > 130 s. | 24 µm / 5292 | same | — | 1 | 3 | 70 |
| 15 | Gates, fallback ladder, unit assertion, `submit(value=p)`. | — | — | — | 1 | 2 | 72 |

**Totals.**
- Planned: ~57 writes (plan ≤ 90, hard stop for refinement at 130, never > 175 before submit). ~72 s ideal; ~90 s planned with latency.
- Tier A limits: target submit ≤ 90 s, soft deadline 150 s (stop refining), hard deadline 420 s (submit the best estimate), absolute 540 s.
- At 90 s, exp(−90/500) = 0.84. The previous runs took 123-130 s [P]; most of the saving is the cheaper L2 and skipping stigmation.

**Deviations from the playbook, and why.**
1. **No stigmation by default.**
   - Astigmatism blurs the image but does not change the magnification at best focus, so it cannot bias a period [G, standard optics; checked offline, section 6 T6].
   - It cost a large part of the old 20-frame refocus [P].
   - It runs only if G5 fails: 4 probes (stigX, stigY at ±0.15) plus 2 focus frames.
2. **L2 metric is log harmonic power, not edge σ².** For a periodic target, the Gaussian MTF makes ln(power at n/p) exactly quadratic in defocus, so 8 frames replace ~20 [G on frame count; checked in T5].
3. **The dose rule is conditional.** Pitch is convention-free and 1.5 kV showed no drift [P]. If no fresh toothed site exists, measuring on the focus site is accepted; the previous runs did exactly that [P].
4. **A third measurement frame at a second magnification (C).** At the tightest tolerance of the set, this is the only live check on magnification-dependent scale errors.
5. **Map dwell 1.5e-6 instead of 6e-7**, because the 1.5 kV signal is weaker. Costs 0.2 s per frame [G].

## 3. Measurement algorithm

All steps are numpy, < 300 ms per frame. Frames are float64 views of the uint16 image. Focus frames at 512x384 are decimated 2× in both axes before any metric, because the 768x1024 image is upsampled [G]. Measurement frames are native 1024x768.

**0. Site selection and focus metric (steps 8-10).**
- **Measurement site.** The centroid of the toothed mask at the wide end, chosen so the 15 µm field width is ≥ 80 % toothed. The same site rule is used by um-pic-grating-duty.
- **Focus site.** Offset from the measurement site along the tooth direction by 12 µm if the toothed region extends ≥ 24 µm in that direction (two non-overlapping 11.25 µm-tall fields). Otherwise offset 15 µm along x toward the narrow end if that is still toothed. Otherwise use the measurement site itself (accepted at 1.5 kV).
- **L2 metric.** Let f1 = 1/p_120 (cycles/px at 15 µm). P_n is the 2-D power spectrum (Hann window) summed in the annulus |f| ∈ [0.92, 1.08]·n·f1, minus the mean power of the annuli just inside and just outside.
  - M(z) = ln(P_1 + P_2 + P_3).
  - Fit M = c0 − c2(z − z0)² by weighted least squares over every reading with P > 3× background.
  - Accept if c2 > 0 and z0 lies inside the sampled span. Otherwise extend by 2 frames at ±200 µm and refit.
  - S (row-split horizontal derivative) is computed too and used for the vertex if M has no significant reading. It works because the teeth are vertical after srot [P].

**1. Background.** Subtract a running mean along x whose window is the candidate period (computed after step 3). An exact-period box filter removes the periodic content and leaves the slow background. Before step 3, subtract a 2-D Gaussian blur with σ = 200 px.

**2. Toothed mask.**
- Split the frame into 16 row bands of 48 rows.
- For each band, take a short-time Fourier magnitude along x (window 256 px, hop 32) in the period band 15-200 px.
- Keep columns where the energy is ≥ 30 % of the band maximum, then keep the largest contiguous run common to ≥ 12 bands.
- **Gate G4:** the span must hold ≥ 8 periods (needs p_c, so G4 is checked after step 3).

**3. Candidate period and the anti-harmonic rule.**
- **Spectrum.** For each band, average the masked rows, apply a Hann window, zero-pad to 16384, take |FFT|². Sum incoherently over the 16 bands; this is robust to skew and curvature.
- Noise floor = running median over ±5 % in frequency. SNR = peak / floor.
- **Significant set F:**
  - all peaks with SNR ≥ 8 for periods between 0.26 and 3.1 µm;
  - plus targeted peaks with SNR ≥ 4 at f_s/2, f_s/3 and f_s/4, where f_s is the strongest peak.
- **Rule (precise form of the playbook's "longest period whose family is present").** f0 is the largest f in {f_s/m : m = 1…4} such that:
  - (i) f itself is in F (or m = 1), and
  - (ii) every member of F lies within ±1 % of an integer multiple of f.
  
  p_c = 1/f0.
  
  Worked example: on the grating the strongest peak is the 3rd harmonic [P], so f_s = 3/p.
  - m = 1 fails, because the peak at 1/p is not a multiple of 3/p.
  - m = 2 and m = 4 fail, because there is no peak at 1.5/p or 0.75/p, and 1/p is not a multiple of 0.75/p.
  - m = 3 passes.
- **Real-space confirmation.** Compute the normalised autocorrelation R(L) of the de-skewed profile over the toothed span, at L_m = m/f_s, refined to the local maximum within ±5 %.
  - Require R(p_c) ≥ 0.85.
  - Require R(p_c) ≥ max_m R(L_m) − 0.05.
  - The chosen p_c must be the **smallest** lag satisfying both. A true-p motif does not map onto itself under a p/3 shift, so R(p/3) < R(p).
- **Ambiguous case.** If spectrum and R disagree, or two lags pass within 0.03 of each other, take the 8 µm tie-break frame (section 5). There the unit cell is fully resolved and teeth can be counted as raised plateaux per period.
- **Edge case [G].** If the folded unit cell at p_c contains two raised plateaux of similar width (±20 %), report p_c/2 and flag it: "adjacent teeth" wins over "repeat unit".

**4. Orientation, skew and curvature (per-band phase).**
- In each band, demodulate the background-removed row average at f0: φ_b = arg Σ_x g(x)·e^{−2πi f0 x} over the toothed span.
- Unwrap across bands. Tooth shift per band is ≤ 48·tan 3° = 2.5 px, far below p/2 ≈ 30 px, so unwrapping is safe.
- Convert to tooth offset Δx_b = φ_b·p_c/(2π). Fit Δx(y) = a + b·y + c·y².
- **Straight teeth:** sagitta |c|·384² < 0.5 px. Skew angle α = atan(b).
- **Arcs:** sagitta ≥ 0.5 px. Local tooth angle ψ(y) = atan(b + 2c·y); the vertex row is y_v = −b/(2c).
  - For R = 50 µm (3400 px) the sagitta is ~22 px, so detection is unambiguous.
  - Arcs must show the same c in frames A and B within 10 %. A curvature that changes between frames is drift, not geometry (G6).

**5. Profile.**
- Shift each row by −Δx(y) with cubic sub-pixel interpolation. Average the rows inside the toothed mask, giving one 1024-sample profile g(x).
- For arcs, also keep the 16 band profiles separately.
- Never threshold: Otsu-type rules gave width +10-15 % and gap −14 % [F]. They are irrelevant to pitch but excluded on principle.

**6. Estimator P1: comb fit on edges (primary).**
- Take the derivative of g with a derivative-of-Gaussian, σ_d = max(1.5 px, p_px/40).
- Take extrema with |d| ≥ 0.4·max|d|. Refine each by a 3-point parabola, giving the steepest-slope position.
- Classify as rising or falling.
- Group into the major tooth edges: with SE rims, keep the outer flank pair per tooth, identified from the fold of g at p_c.
- **Comb fit per edge type.** Index k_i = round((x_i − x_0)/p_c). Least squares x_i = x0 + k_i·p. Reject |residual| > 0.1·p, refit twice.
  - This gives p_R and p_F with fit standard errors.
  - P1_px = inverse-variance mean of p_R and p_F.
  - The tooth-centre comb is computed too and must agree.
- **Arcs:** do the same per band and correct each band's period, p_b ← p_b·cos ψ_b. For concentric arcs the horizontal spacing at angle ψ is p/cos ψ. Then P1_px = median over bands.
- **Straight teeth:** P1_px is computed on the sheared average profile and corrected once, p ← p·cos α.
- Also logged per edge, for um-pic-grating-duty: E_out, E_pk, E_in (half-maximum outer flank, rim peak, half-maximum inner flank) and the blur σ.

**7. Estimator P2: Fourier-series least squares (cross-check).**
- Model over the toothed span: g(x) = B0 + B1·x + B2·x² + Σ_{n=1}^{6} [a_n·cos(2πnx/p) + b_n·sin(2πnx/p)].
- Linear least squares inside; golden-section search on p over [0.97, 1.03]·p_c, converged to 1e-6 relative.
- Arcs: run per band, apply the same cos ψ_b correction, take the median.
- P2 is threshold-free, edge-free and uses every pixel.

**8. Scale and geometry.**
- **pixel_x** = readout `pixel` read one frame after the last mag change. Cross-check against `hfw`/1024 and 0.127/mag; a mismatch above 0.1 % is logged, and the readout wins.
- The period lies along x, so only the x scale, which is defined by hfw, is used. Any y anisotropy [G] is irrelevant.
- The period also lies along the fast axis: one line takes 1024 × 1.5 µs = 1.5 ms. Slow drift therefore cannot stretch a period; it only shears rows, which step 4 removes.
- p [m] = P1_px · pixel_x, with the cos α or cos ψ_b correction already applied.
- **Tilt.** The readout must be |τ| ≤ 0.02 rad (G2). The squash is cos τ ≥ 0.9998, applied along a rotated axis; it is not corrected, only bounded. If |τ| > 0.02 rad, set tilt to 0 again: at the start tilt of 0.443 rad the squash would be 9.6 %.

**9. Chirp check.**
- Fit P2 separately on the left and right halves of the toothed span, and fit a quadratic term in the comb: x_k = x0 + k·p + q·k².
- **Uniform:** halves agree within 0.3 % and q is not significant at 3σ.
- **Otherwise** it is either chirp or scan nonlinearity:
  - Shift the stage 5 µm along x and refit. A pattern that moves with the specimen is chirp; one fixed to the frame is scan nonlinearity.
  - If chirp, report the local period at the centre of the grating (step 0 site) and flag it [G interpretation].

**10. Aggregate frames.**
- p_A and p_B come from frames A and B. The submitted value is the mean of P1 over A and B.
- p_C comes from frame C at 24 µm (P1 only).
- **Unit assertion before submit:** 1e-8 < p < 1e-3 m.

## 4. Error budget

Tolerance is 1 %; the design target is ≤ 0.25 %. Values are 1σ unless marked.

| Source | Size | Basis | Control |
|---|---|---|---|
| Statistical: edge noise, 15 periods × 2 edge types, 768 rows averaged | ≤ 0.03 % | σ_p ≈ σ_e·√12/N^1.5 with σ_e ≤ 0.3 px, N ≈ 15 → 0.018 px out of 65 px | G7 |
| Sub-pixel bias of edge refinement (sub-pixel phase varies tooth to tooth because p is not an integer number of px) | ≤ 0.02 % | averages over ~15 random phases [G] | P1 vs P2 (G8a) |
| FFT peak interpolation | not used for the value | ~6 % per bin at 15 cycles, so only gives p_c | P2 replaces it |
| Pixel readout vs true world scale | ≤ 0.1 % if T2 passes [G] | the simulator geometry is defined by hfw = 0.127/mag (docs) | offline T2 |
| **Same, if the simulator scales the image with focus/WD and the readout ignores it** | **up to 4-5 %** (start focus is 0.49 mm from wd, out of 11 mm) | [G] real-SEM behaviour | **offline T2 at two focus values; live G8c does not catch this** |
| Scan nonlinearity at frame edges | ≤ 0.1 % [G] | unknown in the simulator | T2 at 3 positions in the frame; chirp check |
| Residual stage tilt ≤ 0.02 rad | ≤ 0.02 % worst case | cos 0.02 = 0.9998 | G2 |
| Residual skew after de-skew (α to 0.05°) | < 0.001 % | cos error | step 4 |
| Arc correction (cos ψ_b from the fitted c) | ≤ 0.02 % | c fitted over 16 bands [G] | arcs only |
| Drift during a line | < 0.001 % | 1.5 ms per line | fast-axis orientation |
| Non-linear drift between rows | ≤ 0.05 % | appears as frame-to-frame curvature change | G6 (c and shift A vs B) |
| Charging distortion | ~0 | 1.5 kV flat over 8 frames [P] | G6 |
| Chirp or apodisation ambiguity | 0 if uniform [G]; unknown otherwise | — | step 9 |
| **Harmonic misidentification** | **−67 % / −50 % / +100 % (catastrophic)** | 3rd harmonic is strongest [P] | spectral gcd rule + R test + 8 µm tie-break; P(miss) < 1 % [G, measured in T1] |

**Root-sum-square of the non-catastrophic terms** ≈ √(0.03² + 0.02² + 0.1² + 0.1² + 0.02² + 0.02² + 0.05²) ≈ 0.16 %.
- That is 0.16 of the tolerance, giving q ≈ 0.92 if q is linear in error [G].
- Expected score at 90 s: ≈ 1000 × 0.92 × 0.84 ≈ 770.
- The two risks that could breach the tolerance, harmonic choice and WD-dependent scale, are both settled offline, not by live averaging.

## 5. Submit gates and fallbacks

**Policy.**
- All gates pass → submit immediately.
- A gate fails, t < 150 s and retries < 2 → repair that gate only, then re-measure.
- Otherwise, submit by the ladder below. The agent always submits.

| Gate | Pass condition | On failure (if time allows) |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | one more gun or trilateration round. If the gun is still < 50 %: continue with 4× dwell |
| G2 geometry | tilt, rot readouts \|·\| ≤ 0.02 rad; srot = intended ± 0.02 rad; bsX, bsY = 0 (read one frame after setting) | re-set (1 write), re-read |
| G3 identity | toothed region inside the wedge's wide end; teeth within 10° of perpendicular to the wedge axis (θ_t vs θ_w); spectral gcd rule and R(p_c) ≥ 0.85 agree; one raised plateau per period in the fold | 8 µm tie-break (below). If the region is not the grating: next recogniser candidate (other cutoff), then other detector |
| G4 sampling | period ≥ 20 px (expected 59-70); ≥ 8 periods in the toothed span (expected 14-17); span ≥ 60 % of the width | re-centre on the toothed centroid (1 write). If the grating is shorter than 15 µm along x: set hfw = 1.2 × grating length, keeping ≥ 20 px per period |
| G5 sharpness | fundamental band SNR ≥ 20; 2nd or 3rd harmonic SNR ≥ 5; edge blur σ ≤ p/10 (~6 px) | extend L2 by ±250 µm (2 frames). Then the stig probe (4 frames + 2 focus). Then measure at hfw 40 µm (period ~23 px, ~40 periods), where blur tolerance is larger |
| G6 stability | saturated pixels < 1 %; `charging` readout off; mean brightness A→B change < 5 %; A→B image shift < 1 px (fundamental phase, Δφ < 0.1 rad; toothed-span ends used to rule out a whole-period jump); arc curvature A vs B within 10 %; \|p_A − p_B\|/p ≤ 0.25 % | move to a fresh toothed site, dwell 6e-7 with 2 frames averaged. If charging persists, switch to 2.5 kV ETD (sharp at a 20 µm view [P]), then re-centre and refocus because of the image shift [P] |
| G7 precision | standard error of P1 ≤ 0.25 % (expected ~0.03 %) | frame D at the same site, median of three |
| G8 cross-check | (a) \|P1 − P2\| ≤ 0.33 %; (b) \|p_R − p_F\| ≤ 0.2 % [G thresholds]; (c) \|p_C − p_A\| ≤ 0.33 % | (a) if edges are sparse or noisy, use P2 (it does not depend on edge detection). (b) re-inspect edge grouping on the fold. (c) frame D at hfw 10 µm, median of A, C, D |
| G9 plausibility | 0.26-3.1 µm hard. Outside 0.6-1.5 µm only flags (does not block) and forces the 8 µm tie-break | tie-break |

**8 µm tie-break (harmonic or identity doubt).**
- mag 15875 (pixel 7.8 nm, period ~110-130 px), 1 write plus 1 frame.
- Residual L2 defocus of ±15 µm gives ~0.15 µm blur (~19 px), still enough to resolve the tooth motif [G from the blur model].
- Count raised plateaux and major edge pairs per candidate period. The candidate with exactly one tooth per period wins.

**Fallback ladder**, used when gates still fail at the deadline or retries are exhausted. Each rung records which gates failed.
1. Gated P1, mean of frames A and B.
2. P1 with failing G5-G8 but passing G3 and G4 (ungated fine value).
3. P2 from frame A, if P1 failed (for example edge grouping broke).
4. P1 or P2 from frame C (24 µm).
5. P2 from the step-8 frame at 120 µm, res 1024 (period 7-9 px, more than 100 periods if the teeth modulate). Precision ~0.3 % [G]; still runs the anti-harmonic rule.
6. Prior median 0.95 µm [G, two seeds]. Near-certain miss, but strictly better than not submitting.

**Time triggers.**
- t > 130 s: skip frame C.
- t > 150 s: no new repairs; submit the current best rung.
- t ≥ 420 s: submit whatever rung exists.
- Writes ≥ 130: no optional repair.

**Team hedge.** No edge convention exists to switch, so a second operator's run is justified only after the failure cause (scale or harmonic) has been reproduced and fixed offline. The second run must never use values or coordinates from the first scored run.

## 6. Offline validation

All tests run on the sandbox (seeds 1-4, 6, 7) and on synthetic renders. Holdout seeds 5 and 10 are touched once, at the end. "Reference" below means the stage-referenced pitch from T2 unless stated.

**T1. Estimator truth on synthetic gratings** (exact truth; this replaces the fake scenes, which mis-size and isolate targets [F]).
- Render 2000 frames covering:
  - p 0.7-1.3 µm at pixels 14.65 and 23.4 nm;
  - duty 0.3-0.7, including duty 0.5 (2nd harmonic absent) and duty 1/3 (3rd harmonic absent);
  - SE edge rims tuned so the 3rd harmonic dominates in ≥ 30 % of cases;
  - Gaussian blur σ 0-0.15p; Poisson noise at the photon level measured in sandbox 1.5 kV frames;
  - skew ±3°; arcs R 20-200 µm and straight teeth; grating ends inside the frame;
  - brightness gradients; row jitter ±0.5 px; 2 % chirp in 10 % of cases.
- Pass:
  - correct harmonic in 100 % of cases;
  - |error| < 0.05 % in 99 % of non-chirped cases;
  - chirp detected in ≥ 95 % of chirped cases;
  - arcs vs straight classified correctly in 100 % of cases.

**T2. Stage-referenced pitch** (the stand-in for ground truth at 1 %; independent of the pixel readout and of harmonic choice).
- **Stage accuracy first.** On pads and wedge corners (non-periodic features), move the stage 20, 50 and 200 µm in ±x and ±y. Measure the shift by cross-correlation at hfw 120 µm and 15 µm, at the left, centre and right of the frame, and at focus z0 and z0 ± 300 µm.
  - Pass: stage, readout `pixel` and image agree within 0.1 % at every focus and frame position. This kills the WD-dependent-scale and scan-nonlinearity risks.
- **Then the grating.** At hfw 15 µm, step the stage along the period direction in 5 µm steps over the whole toothed span L (≥ 20 µm).
  - Unwrap the fundamental phase at a fixed image location, using the image p only to fix the integer number of teeth per step (needs 10 % accuracy).
  - p_stage = L / (N + Δφ/2π).
  - Pass: |p_image − p_stage| ≤ 0.3 % on all 6 dev seeds.

**T3. Invariance.** The same site at:
- hfw 8, 10, 15, 24 and 40 µm;
- srot = θ_t and θ_t + 90° (period along y, which tests isotropy);
- 1.5 and 2.5 kV ETD;
- focus z0 ± 30 µm;
- 6 consecutive frames (charging and dose).

Pass: all within 0.2 % of their mean; no monotone trend over the 6 frames.

**T4. Full replay runs** from `apply_challenge_start(inst, "um-pic-grating-pitch")` on seeds 1-4, 6, 7, with every frame and readout saved to the replay corpus.
- Go-live pass on 6 of 6 seeds:
  - within 0.5 % of T2 (playbook tol/2), with a target of 0.25 %;
  - all gates pass;
  - median time ≤ 90 s and maximum ≤ 150 s;
  - writes ≤ 75;
  - zero touch alarms.
- Then one untouched run each on holdout seeds 5 and 10 with the same criteria.

**T5. Focus metric.** On recorded L2 sweeps (20+ frames over ±300 µm), check that the 8-frame Gaussian fit lands within 10 µm of the dense-sweep peak and within 20 µm of `autoFocus`. Repeat from L1 residuals of 0, 60 and 120 µm.

**T6. Astigmatism does not bias pitch.** Measure p at stig offsets of ±0.3 on each axis versus the autos-corrected state. Pass: |Δp| ≤ 0.05 %. If this fails, stigmation becomes mandatory and adds ~8 s.

**T7. Robustness.**
- Fault-injected run (every 7th call fails or times out): completes, never double-submits, and stays inside 150 s.
- An empty or noise-only map returns "not found" and the fallback path runs.

**T8. Arc and uniformity survey** (feeds the open questions). At 3 positions across each dev seed's coupler (narrow, middle, wide), record the curvature c and the local period.

## 7. Open questions

Each needs a sandbox experiment to settle.

1. **Is the image scale tied to the focus value or `wd`, and does the `pixel` readout track it?** This is the largest unbounded risk (up to 4-5 %). Settled by T2 at three focus values.
2. **Are the teeth straight or arcs, and is the pitch uniform along the coupler?** Not stated in the lessons [G]; settled by T8. If arcs are typical, decide whether to centre the frame on the arc axis to simplify step 4.
3. **Stage accuracy for 5-200 µm moves**, which T2 relies on. Is the stage readout exact in the simulator?
4. **Is a multi-control `set` one write in the ledger?** The write plan assumes yes for steps 1, 9 and 12 [G].
5. **srot sign convention and the stage-move formula under non-zero srot:** Δstage = −R(−srot)·(Δu, Δv)·pixel is [G] and must be verified. Does scan rotation keep the field centre fixed?
6. **Gun and column behaviour at 1.5 kV:** does alignment done at 1.5 kV hold, and does `gunTransmission` respond the same way? Can hv go below 1.5 kV if charging appears (schema minimum)?
7. **Charging at 1.5 kV over more than 8 frames at a 15 µm view.** The plan uses ~10 frames on the focus site and 2-3 on the measurement site.
8. **Grating extent:** tooth length and toothed span along x on each dev seed. These decide whether a separate focus site exists and whether 15 µm holds ≥ 8 periods.
9. **Brightness and contrast knob gains at 1.5 kV ETD**, for the histogram controller (autos are locked).
10. **Real write and frame cycle time live** (latency plus `frameTime` at 1024x768 with 1.5e-6 dwell), so the 90 s plan can be re-costed.
11. **Is q linear in relative error?** This affects only how much a 0.1 % improvement is worth, not the gates.
12. **Scan nonlinearity or edge distortion in the simulator**, checked at the frame left, centre and right in T2.
