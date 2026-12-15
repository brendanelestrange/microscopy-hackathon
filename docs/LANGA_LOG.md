# Langa's build log: align + locate

What changed, why, how it was checked, and what is still unproven. Newest entry at the bottom.
Add an entry for each piece of work, using the same five headings.

**The big picture:** align gives a bright, steady, sharp image; locate finds the target; measure reads the
number; the orchestrator submits it. Each of the 16 challenges allows one attempt, and time lowers the score.

## Status

| Piece | State |
|---|---|
| Align: gun | **Works on the real sandbox** (ASIC seed 2: 20 % -> 100 %, matches the auto procedure) |
| Align: aperture, stigmator centre | Failed live: meters looked frozen. Fixed offline, not yet retested live |
| Align: autofocus | **Broken live**: 1.2 mm off, worse than where it started |
| Align: astigmatism (`stigX`, `stigY`) | Not built |
| Locate: stage map at 100x | **Works on the real sandbox** |
| Locate: bond pad | **Works on the real sandbox**, on a layout it had not seen |
| Locate: metal window (M1 to M4) | Missed live: brightness cutoff too high. Not fixed yet |
| Locate: the other 6 recognisers | 11/11 of their challenges on recorded maps (seed 1). Not tried live |
| Locate: fine centring on one finger / track / pillar | Not built |

Unscored sandbox only, no scored attempts used. Nothing is committed yet.

---

## 1. Align: column alignment (2026-12-15)

**Why.** Challenges start with about 4 % of the beam reaching the sample. The image is mostly noise, so focus,
locate and measure cannot work until this is fixed.

**What changed**
- `src/microscopy/align/column.py`: replaced the stub.
  - `align_gun`: nudges each of the 4 gun knobs both ways, fits a parabola to the log of the beam current, and
    jumps to the peak.
  - `align_to_zero`: the aperture and stigmator-centre meters give a distance but no direction. Four readings
    pin down the zero point, like GPS.
  - `align_column`: runs gun, aperture, stigmator centre. Same name and output as before.
- `src/microscopy/config.py`: step sizes and "good enough" limits.
- `tests/conftest.py`: the test stub was missing `state()`, which the interface requires.

**How it was checked.** `tests/test_align_column.py` (14 cases) and the harness (16 challenges x 3 seeds, fake):

| | Before | After |
|---|---|---|
| Beam current | 4.7 % | 100 % |
| Aperture wobble | 10 px | 0.13 px |
| Focus error | 0.48 mm | 0.35 mm |
| Writes, whole align stage | 20 | 40 |

**Not proven.** The simulator uses the same curve shapes this code assumes, so it was likely to do well there.

**Learned.** The sharpness score counts noise as detail: grainy images scored *higher* than clean ones. That is
a big part of why autofocus is unreliable, and the first thing to fix next.

---

## 2. Locate: stage map and shape recognisers (2026-12-15)

**Why.** The baseline photographed 12 tiles and drove to whichever spot had the most texture: essentially random,
0.55 mm off on average.

**What changed**
- `src/microscopy/locate/overview.py` (new): maps the whole stage in 2 frames at 100x instead of 12 tiles at 300x.
  It also resets the beam shift; challenges start with about 10 um in each axis, which offsets every position.
- `src/microscopy/locate/recognise.py` (new): finds each target by shape and size. No saved coordinates, because
  the scored specimens may be laid out differently. 8 recognisers cover the 16 challenges:

| Recogniser | Looks for | Challenges |
|---|---|---|
| `bond_pad` | solid bright square | asic-pad |
| `metal_window` | largest bright block, split into 4 equal bands | asic-m1 to m4 |
| `comb` | densest patch of horizontal lines | mems-width, pitch, gap, tilt-height |
| `heater` | densest patch of vertical lines (the spiral is under it) | pic-spiral-pitch |
| `grating` | wide end of a long wedge | pic-grating-pitch, duty |
| `cladding` | small solid rectangle, wider than tall | pic-cladding |
| `lens` | largest bright block | lens-diameter |
| `test_field` | solid square beside the lens | lens-period, pillar-diameter |

- `src/microscopy/locate/__init__.py`: `solve` now maps, recognises and drives there. If nothing matches, it goes
  to the busiest spot and says in `why` that this is a guess.
- `src/microscopy/locate/search.py`: the old search, kept for comparison only.

**How it was checked.** `tests/test_locate_recognise.py` (35 cases), mostly on the real recordings in
`fixtures/mini`. The target must land inside the view that measure uses.
- 16/16 recognised. The worst case uses about half of the allowed error.
- Still 16/16 with each challenge's starting contrast, brightness and dwell; with 0.2 mm defocus; with weak beam.
- The answer follows when the whole map is shifted, so it is not memorised.
- An empty map finds nothing. This test caught two bugs: noise passing as a comb, and noise passing as a lens.

| Harness (fake, 48 cases) | Before | After |
|---|---|---|
| Position error | 0.55 mm | 0.48 mm |
| Writes | 14 | 3 |
| Expected total score, full pipeline | 0 | 1039 of 16000 |

**Why the harness barely improves.** The simulator draws each target alone on an empty background, at the wrong
size, so only the bond pad is recognised there. The real recordings look completely different. Don't read much
into 1039 either: it is 4 passes out of 48.

**Not proven**
- One recorded seed only. The size limits come from it.
- The expected positions in the tests were read off the maps by eye. They are not ground truth.
- M1 to M4 as four equal bands is an assumption.
- 100x magnification has not been tried on the real server.
- It centres the *region*, not one finger or track. A band centre can fall on a gap between tracks.

---

## 3. First sandbox runs and what they broke (2026-12-15, ASIC seed 2)

**Why.** The simulator shares our assumptions, so only the real microscope can test them.

**Run 1** (`runs/live-asic-2-133332`): the server went busy during the gun step and align crashed. No result.
Fixed in `column.py`:
- Outages: align goes back to the best setting found and starts a new round. If the server stays down, it still raises.
- Every probe is logged with its knobs and meter reading.

**Run 2** (`runs/live-asic-2-134102`): finished in 16 minutes, much of it waiting for a busy server.

| Check | Result |
|---|---|
| Gun | 20 % -> 100 % in one round; knobs equal `autoSource` to 4 decimals |
| Outage during the gun step | Recovered |
| Aperture | Not moved. Off by 0.30 / 0.15 knob units against `autoLens` |
| Stigmator centre | Not moved. Off by 0.08 / 0.23 against `autoStigCentre` |
| Focus | We chose 10.18 mm, `autoFocus` 8.96 mm. The start value was 9.49 mm |
| Stage map | Clear, although badly out of focus |
| Bond pad | Found; the close-up shows it whole, about 9 um off centre |
| M1 to M4 window | Clearly visible on the map, but not recognised |

**Frozen meters.** Wobble read 12.5 px at all 10 settings tried, then 7.2 px after an image at the starting setting.
The panel texts seem to refresh only when the microscope's clock moves, and setting a knob does not move it.
- Fix: `settled_readouts` waits one frame before reading. Waits are not writes; it adds 5 requests per run.
- Guard: if a meter never responds, stop after one round and log `meter_frozen`.
- The gun does not need this: `gunTransmission` updates at once.
- Checked offline: a simulated frozen panel fails without the wait and passes with it. The 48 fake cases end on
  identical knobs. **Still needs a live check:** the outage may have played a part in the freeze.

**Why focus failed.** The start view holds nothing but noise and bright charging streaks, and the sharpness score
rewarded those. Focusing after locate, on a bright feature such as a pad, should help.

**Why the window was missed.** It is dimmer than the pads: 24 % of the way from background to brightest, and the
cutoff is 35 %.

**Also learned**
- Seed 2 has 8 pads per row, seed 1 has 9, and the alignment marks moved. Shapes generalise; saved positions would not.
- The correct column knobs differ between seed 1 and seed 2, so they cannot be hard-coded.
- For Varrun and Brendan: control values read right after `autoFocus` can be stale until the clock moves. My script
  first reported a focus error of 0 because of this. `harness/truth.py` reads them the same way on live runs, and the
  seed 1 fixtures store the start focus as `truth_controls.focus`.

---

## From the official guide (read 2026-12-15)

- The general guide says challenges open in order, but our competition's menu shows them as "Ready" at the same
  time (screenshot, 2026-12-15; challenges 1 to 11 visible). So we can probably choose the order.
- The clock is wall time, but it excludes time the server spends waiting for its own engine.
- Scored specimens have no loose dust unless a challenge sets it. The sandbox has all of it, so it is harder.
- Lower scan resolution (`res`, `tvScan`) gives faster frames, which could speed up the focus search.
- The public simulator does not contain the scored specimens or seeds, so don't rely on remembered positions.
- The competition is listed as open, with no start or end date. Confirm the deadline with the organisers.

## Open questions

- Every brief says "Use one metrology algorithm across all 16 tasks". Langa decided on 2026-12-15 to carry on with
  per-target recognisers.
- Chloe: labels for the MEMS comb and the ASIC window, and a check of the M1 to M4 bands.
- Brendan / Varrun: the fake scenes don't resemble the recordings. Could the locate benchmark use fixtures?

## Next

1. Recognise the metal window (testable offline on the saved live map).
2. Autofocus: a score that ignores noise and streaks, run on a bright feature after locate.
3. Sandbox rerun: confirm the meter fix, the window and the focus together.
4. Astigmatism, then fine centring on the individual feature.
