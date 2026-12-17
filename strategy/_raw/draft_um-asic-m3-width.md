# um-asic-m3-width: width of one M3 metal track (band N = 3 of the stepped passivation window), in metres

This document is written as the shared **band-N procedure** for um-asic-m1/m2/m3/m4-width, instantiated with N = 3. Rows marked *band-N table* are the only places where the four track challenges differ.

Evidence tags: **[P]** measured live in the previous sandbox logs. **[F]** seen only on the fake instrument. **[G]** guess, to be checked offline.

## 1. What is measured

**Measurand.** The lateral width of one metal track in the third step from the left of the passivation window.
- The window is a staircase of five equal 48 µm steps: M1, M2, M3, M4, empty. Its position is the same on sandbox seeds 1-4, 6 and 7 [P, Varrun's asic geometry fits].
- The width is measured top-down at tilt 0, perpendicular to the track direction, between the two geometric edges of the metal.
- The reported value is the median over all complete tracks in the measurement frame. That tracks within one band share a width is [G]. Gate G7 checks it.

**Direction.** M3 tracks run horizontally at zero stage and scan rotation [P]. The width therefore lies along stage/world y, which is also the axis that tilt squashes.

**Polarity.** The track is the metal line, not the space between lines. A polarity swap gives a plausible but wrong number, so polarity is decided explicitly (§3, step 12).

**Edge convention.** Three positions are logged per edge:
- the material step in a blur-explicit forward model,
- the bright-rim peak,
- the deblurred outer flank of the rim.

The default primary is the model step edge [G]. §3 explains why this replaces the playbook's E_out. The final choice comes from the offline invariance test (§6, test 3). This is the largest open risk: on MEMS, line centre versus outer side moved the width by about 6 % [P].

**Expected range.** No M3 width has ever been measured, live or on the fake instrument.
- Tracks were "a few pixels wide at challenge zoom" [P, SAM log], i.e. 86-166 nm/px. Fine tracks may alias at 117 nm/px [G].
- Track thickness differs between layers and between seeds [P].
- Working range: **0.3-1.5 µm, central guess 0.8 µm [G]**. The first offline job (§6, test 1) replaces this with dev-seed values.

**Tolerance.** 2.5 % relative. The design target is total error ≤ 0.625 % (tol/4).

| Width | Tolerance | Design target (tol/4) |
|---|---|---|
| 0.3 µm | ±7.5 nm | ±1.9 nm |
| 0.8 µm | ±20 nm | ±5 nm |
| 1.5 µm | ±37.5 nm | ±9.4 nm |

**Band-N table** (track directions [P]; neighbour patterns follow from the step order):

| N | Layer | Tracks at srot 0 | srot for measuring | Pattern at 120 µm view (left \| centre \| right) | Tolerance |
|---|---|---|---|---|---|
| 1 | M1 | horizontal, many thin | ±π/2 | window edge \| H \| V | 4 % |
| 2 | M2 | vertical | 0 | H \| V \| H | 4 % |
| **3** | **M3** | **horizontal** | **±π/2** | **V \| H \| V** | **2.5 %** |
| 4 | M4 | vertical | 0 | H \| V \| empty | 2 % |

## 2. Instrument plan

Start state: 8 kV, ETD, 512x384, mag 1430, tilt 0.577, rot 4.341, srot −1.306, bs ≈ (−10.6, −10.0) µm, focus 0.61 mm short of wd.

The playbook's asic state is used: **15 kV, ETD**, chosen because the pad rim under the passivation is visible there and there is no charging [P]. 5 kV BSE stays an offline A/B candidate (§6, test 4).

The step table assumes d = 0.8 µm and p = 1.6 µm [G]. mag = 0.127/hfw and pixel = hfw/1024; the `pixel` readout always wins.

| # | Step | View (hfw / mag / pixel) | Beam, scan | srot, tilt | Writes | s |
|---|---|---|---|---|---|---|
| 0 | Normalise: GET schema; read vacuum, beam, wd, wdMin, touchAlarm, frameTime. One set: tilt 0, rot 0, srot 0, bsX/bsY 0, hv 15000, ETD, res 512x384, dwell 6e-7, mag 100. Read touchAlarm after the tilt change. | 1.27 mm / 100 / 1.24 µm | 15 kV ETD, 512x384 | 0, 0 | 3 (≤10 if each control counts) | 5 |
| 1 | Column align, playbook §4: gun parabola on log transmission (2 rounds max; the start is 4 %), then aperture and stig-centre trilateration with a one-frame wait before every panel read [P]. Gate G1. | same | same | 0, 0 | 22 | 25 |
| 2 | Brightness/contrast: one frame. Aim for 1st percentile > 2 % and 99.9th < 98 % of full scale, saturation < 1 %, ±5 steps per write [G]. The window sits at only 24 % of the background-to-pad range [P], so it must not be crushed. | same | same | 0, 0 | ≤2 | 3 |
| 3 | Map: frames at stage (0, +0.3 mm) and (0, −0.3 mm) [G centres]. Window recogniser: large dim block, cutoffs 35/25/15 %, thin outlines removed first (the ETD chip outline won "largest block" before [P]). Pad-aspect tilt check (G2b). | same; step = 39 px, track unresolved | same | 0, 0 | 2 | 5 |
| 4 | Window frame: move to the window centre, set mag 423 and res 1024x768. | 300 µm / 423 / 293 nm; window 819 px, step 164 px, track ≈ 2.7 px, period ≈ 5.5 px | 15 kV ETD, 1024x768, 6e-7 (≈0.47 s frame [G]) | 0, 0 | 2 | 3 |
| 5 | L1 coarse focus on the six vertical step edges, not on tracks: 5 frames over wd ± 600 µm (300 µm steps), then 3 frames at vertex ± 75 µm, vertex from all 8 readings, set the vertex. | same | same | 0, 0 | 9 | 10 |
| 6 | Band identification on the vertex frame (§3, step 1): count steps, orientation sequence, choose step 3, compute site B (band centre) and site A (B + 45 µm in stage Y). | same | — | — | 0 | 1 |
| 7 | Move to B, mag 1058. Identity frame: V\|H\|V pattern, step edges at ±24 µm. Re-centre x if off by more than 2 µm. Coarse d_c and p_c from the y-profile. | 120 µm / 1058 / 117 nm; band 410 px, track ≈ 7 px, period ≈ 14 px | same | 0, 0 | 3 | 4 |
| 8 | Move to A (ΔstageY = +45 µm). Set srot = +π/2 (−π/2 if out of schema range) and mag from the FOV rule (§3, step 3). | e.g. 12.8 µm / 9920 / 12.5 nm; track 64 px, 8 periods | same | ±π/2, 0 | 2 | 2 |
| 9 | L2 fine focus at A on track-edge blur σ_x: 5 frames at f_L1 + {−40, −20, 0, +20, +40} µm, then 2 at vertex ± 8 µm, set the vertex. Up to 2 extension frames if the vertex sits at the span edge. +1 write if G4 forces a FOV change after the first frame. | same | 1024x768, dwell 1e-6 (0.8 s) | ±π/2, 0 | 8 (+3) | 10 |
| 10 | Stigmation, **conditional** (§3 explains why it is normally skipped): probe stigX and stigY at ±0.15, fit a parabola on σ_x², skip any knob with less than 10 % σ² change, then 2 focus frames. | same | same | same | 0 (6) | 0 (9) |
| 11 | Return to B (ΔstageY = −45 µm). Set dwell 2e-6. | same | dwell 2e-6 (1.6 s) | same | 1-2 | 2 |
| 12 | Measure: ETD frame 1, ETD frame 2, then switch to BSE with the offline brightness/contrast preset and take BSE frame 3. | same | ETD, ETD, BSE | same | 1 | 7 |
| 13 | Compute, gate, submit. | — | — | — | 1 | 2 |
| | **Nominal total** | | | | **≈57** (worst ≈70 with stig, FOV change and extensions) | **≈80 s ideal, ≈110 s with latency [G]** |

**Notes on the plan**

- *Tier B.* Target submit ≤ 120 s, soft deadline 200 s, hard 420 s, absolute 540 s. Score factor at 110 s is 0.80.
- *Write ceilings.* Retries are allowed up to 130 writes. Never pass 175 before submit.
- *Lessons that justify the scale.* Align plus locate took 47-98 s live [P]. A one-frame wait is needed before trusting any readout or panel text [P]. Always take a fresh full scan after a change [P].
- *Network.* HTTP timeout 10 s [G], 3 retries on idempotent reads and sets, read timeouts included. The old client did not retry them [P]. Never auto-retry submit.
- *Dose.* Focusing happens at A, measuring at B. B only received the low-dose 120 µm frame.
  - MEMS fingers grew 3.11 → 3.57 µm over repeated 15 kV frames [P]. ASIC growth is untested.
  - A and B do not overlap: B spans ±20 µm in stage Y, A spans 25-65 µm.
- *Band length.* A + 45 µm needs about 91 µm of band. If the map shows a shorter band, B moves to the band start + 23 µm. If the band is shorter than 91 µm, A = B and G6 is relied on.
- *Stage moves.* All moves are issued in stage coordinates. The A↔B move is pure ΔstageY, because at rot 0 the band length runs along stage Y. No pixel-to-stage mapping at srot = ±π/2 is ever needed.
- *Safety.* wd is never touched. Tilt only goes down (0.577 → 0). touchAlarm is read after every stage or tilt change.

## 3. Measurement algorithm

### Deviations from the playbook, and why

1. **Primary edge is the blur-explicit model step, not E_out.**
   - E_out (the outer half-maximum of the rim) moves outward by about 1.18·σ per edge.
   - At d = 50 px, a 1 px change in blur moves W_out by 2·1.18/50 ≈ 4.7 %. That is above the 2.5 % tolerance.
   - The L2 residual differs from run to run, so E_out cannot be stable for sub-µm tracks. On MEMS (d ≈ 3-4 µm) the same effect was 3-4× smaller relative, which is why E_out looked fine there [P].
   - All three positions are still logged, deblurred, so the offline test (§6, test 3) can pick any of them without new code.
2. **An extra 300 µm whole-window frame (step 4).** M3 is an interior band with near-identical neighbours. A one-band slip is a silent zero. One frame that shows all five steps is the only place where counting from both ends is possible.
3. **L1 runs at 300 µm on step edges, low-passed, instead of 120 µm on the target.**
   - L1 at 120 µm landed 180-780 µm from autoFocus on M2, M3 and spiral while looking sharp [P]. Aliasing of fine tracks is a [G] explanation.
   - The 48 µm step edges cannot alias. A Gaussian low-pass (σ = 1.5 px) before S suppresses track texture.
   - The L2 span is widened to ±40 µm to absorb the coarser L1.
4. **res 1024x768 from step 4 onwards, focus frames included.**
   - L2 fits the blur width, which needs native pixels.
   - Toggling res would cost 2-4 extra writes.
   - The time cost is about 0.35 s per frame over roughly 12 frames, about 4 s (0.8 % of the score).
5. **Stigmation is skipped by default for this 1-D target [G, standard electron optics].**
   - L2 minimises the blur across the tracks (x) directly.
   - At that focus, an astigmatic probe is a line focus elongated along y, which is the track direction. Averaging along the track removes it.
   - Step 10 runs only if σ_x after L2 is above max(0.1·d, 1.5 px). This does not apply to M2 or M4 (vertical tracks): their width lies along image x at srot 0, so the same argument holds there too.
6. **A BSE witness frame for polarity and a convention-light second estimate.** It costs about 4 s. It is justified if the offline polarity rule is less than 99 % reliable, by the trade rule Δt/500 = 0.8 %.

### Step by step

**1. Band identification** (300 µm frame, srot 0, tilt 0).
- Take the column profile of the window region (rows inside the window).
- Find the 6 strongest vertical step edges with a derivative-of-Gaussian (σ = 2 px), above 6× noise.
- Require 5 intervals of 164 ± 16 px (48 µm ± 10 %).
- For each step, compute the structure tensor (Gaussian window 3 px), giving coherence c and dominant orientation.
- Expected sequence: H, V, H, V, empty. "Empty" means the lowest high-pass energy; "H" means lines along x, i.e. gradients along y.
- Pick step 3, and confirm that it is step 3 counting from the right too (5 − 3 + 1 = 3).
- If c < 0.3 in a step (tracks unresolved at 293 nm), that step's orientation is "unknown". Identification then rests on the geometric count plus the empty-step test, and the 120 µm check in step 2 becomes mandatory.
- B is the midpoint of the step-3 edges in x, at band mid-length in y, converted to stage coordinates with the srot = 0 formula.

**2. Identity, centring and coarse estimate** (120 µm frame at B, srot 0).
- Find the two step edges, expected at ±205 px (±24 µm). Re-centre x to their midpoint if it is off by more than 2 µm.
- The 48 µm step width gives a gross scale check: within ±3 %.
- Pattern test: the centre strip (±20 µm) must be H with c ≥ 0.5. The strips at ±(28-44) µm must both be V.
- If the centre is V, decide the slip direction from the neighbours and move ±48 µm once (see §5).
- Coarse estimate: y-profile averaged over the central ±15 µm of the band in x, then the same period and edge estimators as below, giving p_c and d_c.

**3. FOV rule.**
- hfw = clip(max(16·d_c, 8·p_c), 8 µm, 40 µm).
- If d_c/(hfw/1024) < 40 px, set hfw = 25.6·d_c. If that leaves fewer than 5 periods, set hfw = 5·p_c and accept d ≥ 25 px.
- If the coarse estimate failed (no period with SNR above 5), use hfw = 25 µm and apply the rule again after the first L2 frame.
- At srot = π/2 the band boundaries lie at image rows 384 ± (24 µm/pixel). For hfw ≤ 40 µm that is at least 615 px from the centre row, out of view even with 6 µm of centring error.

**4. Frame checks.**
- srot, tilt and rot are read from the readouts after a one-frame wait.
- pixel is the readout, cross-checked against hfw/1024 and 0.127/mag. A mismatch above 0.1 % is logged.

**5. ROI.**
- Row means, then d/dy. Any horizontal edge stronger than 6× noise (a stray step edge) excludes rows within ±2 µm of it.
- Require ≥ 400 contiguous rows. Accept ≥ 300 with a confidence penalty.

**6. Skew angle.**
- Shear each row r by (r − 383.5)·tanθ, using linear or Fourier sub-pixel shifts.
- Scan θ over ±3° in 0.25° steps, maximising Σ(dP/dx)² of the column-mean profile P.
- Refine with a parabola, then a second pass of ±0.3° in 0.02° steps. Target accuracy 0.05°.
- |θ| > 3° fails G2.

**7. Profile.**
- P(x) is the mean of the sheared rows, from raw intensities. No mask and no threshold.
- P_odd and P_even (row parity) give the noise: σ_P = std(P_odd − P_even)/2.
- Subtract a degree-2 polynomial fitted to P smoothed over a window of 2·p_c.

**8. Period.**
- FFT of P. The fundamental is the longest period whose spectral peak is above 5× the noise floor and whose integer harmonics account for every peak above 20 % of the maximum (anti-harmonic rule; on the grating the strongest peak was the third harmonic [P]).
- Refine later by a comb fit, a_k = a0 + k·p, on the fitted rising edges.

**9. Fold.**
- φ = (x − x0) mod p, binned at 0.25 px. The non-integer p in px gives sub-pixel phase diversity across 8 or more periods. This gives cell profile c(φ).

**10. Forward model on the fold**, periodic wrap over k = −1, 0, 1:

c(φ) = L0 + (L1 − L0)·[Φ((φ−a)/σ) − Φ((φ−b)/σ)] + A·[g(φ−a−δ; s) + g(φ−b+δ; s)]

- Φ is the normal CDF and g a unit Gaussian.
- [a, b] is the high-intensity interval. δ is the signed rim offset, positive inside [a, b].
- The rim width is s = √(s_int² + σ²).
- Fit with `scipy.optimize.least_squares`, starting from the DoG extrema.
- A = 0 is allowed; it is expected for BSE.
- Outputs: a, b, σ, A, δ, s_int, plus a contrast-to-noise CNR = |L1 − L0|/σ_P.

**11. Width candidates for the track interval**, in px:
- W_step: b − a, or p − (b − a) if the track is the low interval.
- W_pk: the distance between the rim peaks bounding the track.
- W_out and W_in: the rim peaks ∓ 1.1774·s_int. The beam blur is removed because s_int is used, not s.
- The primary is the offline-chosen candidate, default W_step [G].

**12. Polarity.** This rule is set offline (§6, test 2) and frozen. Live there are two votes:
- (i) the offline ETD rule, e.g. "metal = higher plateau at 15 kV ETD" [G];
- (ii) on BSE frame 3, metal is the higher plateau, since Al has a higher Z than the oxide [G].

If they agree, G3b passes. If they disagree, the offline rule wins and confidence is lowered. If |duty − 0.5| < 0.006, both readings are within tolerance and polarity is moot.

**13. Per-track widths.**
- On the unfolded P, fit each track with L0, L1, σ, A, δ and s fixed from the fold, leaving only a_k and b_k free.
- Keep tracks whose edges are at least 3σ + 5 px inside the frame. This gives n tracks.

**14. Convert.**
- w = W_px · pixel · cosθ / cos(tilt_readout).
- The width lies along world y, the tilt-squashed axis [P, view rule], so dividing by cos(tilt) is exact for a small residual tilt.

**15. Aggregate.**
- Frame value = median_k w_k. The folded-cell W must agree with it within 0.3 %.
- SE = 1.4826·MAD/√n. Spread = MAD/median.
- Closure: mean track + mean space = p_comb within 0.3 %.

**16. Final value.**
- Mean of ETD frames 1 and 2 if G6 passes, otherwise frame 1 (the least dosed).
- BSE frame 3 is the G8 cross-check, after subtracting the offline-measured ETD−BSE offset.

**17. Unit assertion.** 1e-8 < value < 1e-5 m, in metres.

## 4. Error budget

| Source | Size before mitigation | After mitigation | Basis |
|---|---|---|---|
| Band slip (wrong layer) | binary → 0 | three independent checks (both-end count, H/V pattern at 300 and 120 µm, step edges at ±24 µm) | [P] slip risk, [G] checks |
| Polarity swap | binary → 0 unless duty ≈ 0.5 | offline rule plus BSE vote | [G] |
| Edge convention | up to ~6 % (MEMS line centre vs outer side) | ≤ 1 % once chosen by the invariance test | [P] / [G] |
| Blur dependence of the edge | E_out: 2.4·σ/d → ~5-7 % at σ = 1.5 px, d = 50 px | model step or deblurred flank: ≤ 0.5 % | [G], arithmetic |
| Pixel scale (readout vs true) | unknown | ≤ 0.3 % (offline stage-shift test) | [G] |
| Residual tilt ≤ 0.02 rad | 0.02 % | corrected by /cos(tilt) | [P] view rule |
| Tilt not applied (stays 0.577) | −16 % | caught by G2 (readout plus pad aspect) | [P] |
| Skew residual 0.05° | < 0.01 % | — | arithmetic |
| Random edge noise (0.05-0.1 px per edge, 768-row average, n ≥ 6) | ~0.1-0.2 % | — | [G] |
| Scan drift or distortion within the frame | ≤ 0.2 % [G] | G6 frame-to-frame shift < 1 px | asic has no charging [P] |
| Dose growth at 15 kV | MEMS +15 % over many frames | ≤ 0.3 % (fresh site B, 2 frames compared) | [P] / [G] |
| Interpolated pixels at 512x384 | ~0.5 px edge error | 0 (measured at 1024x768) | [P] upsampling |
| Real track-to-track variation | unknown | median; G7 spread ≤ 3 % | [G] |

The RSS of the continuous terms after offline work is √(1² + 0.5² + 0.3² + 0.3² + 0.2² + 0.2²) ≈ **1.3 %**, against a 2.5 % tolerance. That gives q ≈ 0.74 if q is linear [G].

The edge convention dominates. If it is not settled offline, the budget is about 6 % and the run fails, which is why §6, test 3 is a go-live blocker.

## 5. Submit gates and fallbacks

Policy:
- All gates pass → submit immediately.
- A gate fails before the 200 s soft deadline with fewer than 2 retries → repair only that gate.
- Otherwise → submit by the ladder below.

The agent always submits.

| Gate | Pass condition | On failure |
|---|---|---|
| G1 beam | transmission ≥ 90 %, wobble ≤ 0.5 px, stig shift ≤ 0.3 px | One more round. If the gun is still below 50 %, continue with 4× dwell everywhere. |
| G2 geometry | readouts: \|tilt\| ≤ 0.02, \|rot\| ≤ 0.02, srot within 0.02 rad of target. G2b: pad in map (≥ 40 px) has \|1 − h/w\| ≤ 3 %. \|θ\| ≤ 3°. | Re-send the set once (1 write). If tilt still reads non-zero, keep going and correct by /cos(tilt). If θ > 3°, check that rot was applied. |
| G3a identity, 300 µm | 5 steps of 164 ± 16 px; step 3 from left = step 3 from right; rightmost step empty; orientation H,V,H,V,∅ where coherence ≥ 0.3 | If the steps cannot be segmented, retake at hfw 400 µm (1 write). |
| G3b identity, 120 µm | centre H (c ≥ 0.5); both flanks V; step edges at ±24 ± 3 µm | Centre V with H on the left → shift −48 µm in x; H on the right → +48 µm. Retake once (2 writes, 3 s). A second failure proceeds on the G3a count with low confidence. |
| G3c identity, measurement | tracks vertical in the srot = π/2 frame (consistent with H at srot 0) | Return to step 7. |
| G3d polarity | ETD and BSE votes agree, or \|duty − 0.5\| < 0.006 | Use the offline rule; confidence −0.3. |
| G4 sampling | d ≥ 40 px (≥ 25 px only if fewer than 5 periods would fit); ≥ 6 complete tracks; ROI ≥ 400 rows; period ≥ 20 px | Re-apply the FOV rule after the first L2 frame (1 write). |
| G5 sharpness | σ_x ≤ max(0.1·d, 1.5 px) and ≤ 0.1·space; CNR ≥ 20 | L2 extension (2 frames); then step 10 stig; then one refocus at a fresh site A′ = B − 45 µm. |
| G6 stability | saturation < 1 %; `charging` readout off; mean brightness change frame 1→2 < 5 %; cross-correlation shift < 1 px; widths of frames 1 and 2 within 0.6 % | Take frame 3 at a fresh site B′ (ΔstageY −45 µm, 1 write) and use the pair that agrees. Growth (frame 2 wider) → use frame 1 only. |
| G7 precision | SE ≤ 0.6 %; spread ≤ 3 % | A bimodal width histogram → take the majority mode and flag it [G]. Otherwise add one frame at B′. |
| G8 cross-check | closure ≤ 0.3 %; fold vs per-track ≤ 0.3 %; ETD vs BSE (offline offset removed) ≤ 0.8 %; d_c (120 µm) vs fine ≤ 10 % | Closure failure means mis-paired edges: redo the fit with the edge count forced to 2 per period. ETD vs BSE failure: submit ETD unless ETD failed G5 or G6 and BSE passed. |
| G9 plausibility | 0.1-5 µm before dev data exist; afterwards 0.3-3× the dev-seed M3 range; width < period | A harmonic or unit slip: recompute the period with the next candidate fundamental. |

**Ladder** (first available wins):
1. Gated value from ETD frames at B.
2. Ungated fine value from B.
3. Fine value from the L2 vertex frame at A (dosed, but focused).
4. Coarse d_c from the 120 µm frame (117 nm px, ≥ 7 px across the track).
5. Median of the dev-seed M3 range.

**Deadlines.** At 420 s, stop everything and submit from the ladder. Submit is never auto-retried: on a timeout, read the run status first.

Confidence is a weighted fraction of gates passed, calibrated offline. It never blocks a submit.

## 6. Offline validation

All tests use the sandbox with `apply_challenge_start(inst, "um-asic-m3-width")` on dev seeds 1, 2, 3, 4, 6 and 7, saving every frame and readout into a replay corpus. One run per seed images all four bands, so this corpus serves M1-M4. The fake instrument is used only for code-path tests: its track geometry and tilt model are wrong [F].

1. **Range.**
   - Measure M3 width and period on all 6 dev seeds after sandbox autoFocus and autoStig.
   - This replaces the [G] range and sets G9 and ladder rung 5.
2. **Polarity rule.**
   - Compare track plateaus with a bond pad (known Al) at identical 15 kV ETD and BSE settings, and with the empty fifth step (no metal).
   - Pass: one rule is correct and consistent on 6/6 seeds for both detectors.
3. **Edge convention (go-live blocker).** On 3 seeds, on fresh sites, measure W_step, W_pk, W_out and W_in under:
   - 2.5, 8 and 15 kV ETD; 5 and 15 kV BSE;
   - hfw 0.5× and 1× the FOV rule;
   - focus at 0 and ±15 µm.

   Choose the candidate with the smallest spread across all conditions. Voltage changes the look, not the positions, and the rim thins at low kV [P].

   Pass: spread ≤ 1 %, and the chosen candidate's blur sensitivity is ≤ 0.3 % per px of σ.
4. **Detector A/B.**
   - 15 kV ETD against 5 kV BSE: CNR, dose growth (10 frames on one site, drift ≤ 0.3 %), polarity clarity.
   - Switch the default only if ETD shows growth or polarity ambiguity.
   - Also confirm 15 kV BSE is readable with a fixed brightness/contrast preset on 6/6 seeds, for the witness frame.
5. **Recognisers at 15 kV ETD.**
   - Window recogniser and G3a/G3b on all 6 maps, plus the 600 µm 15 kV recordings.
   - Inject slips by centring on M2 and on M4: G3b must flag 100 % of them and choose the correct shift direction.
   - Pass: 6/6 correct, with no false accept on the injected slips.
6. **Scale and geometry.**
   - Stage-shift test: 20 µm move, cross-correlation on a pad. Pass: agrees with the readout pixel within 0.3 %.
   - Width at srot +π/2 against −π/2, and track period at srot 0 (along y) against π/2 (along x). Pass: within 0.3 %.
   - Rotation-centre test: the feature at the image centre stays within 1 µm on an srot change.
7. **Focus.**
   - L1 on step edges with low-pass: within ±25 µm of autoFocus on 6/6 seeds.
   - L2 blur-model vertex: within ±5 µm of the minimum-width-spread focus.
8. **Full dry runs.** 6 dev seeds, autos locked, from the challenge start state.
   - Value within tol/2 (1.25 %) of the autos-based reference, measured with the chosen convention.
   - All gates pass.
   - Time ≤ 120 s median and ≤ 200 s worst. Writes ≤ 80.
9. **Fault injection.** Forced read timeouts, a frozen panel, tilt not applied, and a site with a step edge in the ROI. Each must produce the correct gate failure and a submitted fallback.
10. **Holdout.** One untouched pass on seeds 5 and 10 after everything is frozen. Pass: within tol/2 on both.

## 7. Open questions

- **Edge convention** the organisers use for track width: model step, rim peak or outer flank. Test 3 constrains it but cannot prove it. Logging all three lets a second operator switch.
- **Polarity of metal** at 15 kV ETD inside the stepped window (test 2).
- **Actual M3 width and period range** on the dev seeds, and whether tracks within a band are uniform (test 1).
- **Band length**, i.e. window height. Whether A at B + 45 µm fits is unknown; the map shows it live.
- Whether a **multi-control set counts as one write**. The worst case adds about 15 writes, still under 90.
- **srot range** in the schema (is +π/2 allowed?) and whether scan rotation pivots on the image centre (test 6).
- Why the old L1 on M2/M3 landed 180-780 µm from autoFocus: aliasing, or autoFocus itself being wrong on fine lines [P, unresolved].
- Whether gun alignment survives the 8 → 15 kV change. hv is set before the gun, but this is not verified.
- Whether **15 kV BSE** is readable with a fixed preset. If not, the witness frame is dropped and polarity rests on the offline rule alone.
- Dose growth on ASIC metal at 15 kV over 5-10 frames (test 4).
- Whether the **scored chip** keeps the five-step window layout. It was the same on all six sandbox seeds [P], and the recogniser does not rely on its position.
- Fair use of the **team hedge** (a second operator rerunning with the alternative convention): confirm with the organisers.
