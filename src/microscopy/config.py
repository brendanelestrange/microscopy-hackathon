"""All tunable knobs in one place. Change values here, not in module code.

Units are SI (s, m, C). See docs/COMPETITION.md for where the numbers come from.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS_DIR = ROOT / "runs"
FIXTURES_DIR = ROOT / "fixtures"
CHALLENGES_JSON = ROOT / "docs" / "challenges.json"

# ---- submission policy (orchestrator) ------------------------------------
# Every challenge in this competition has attempts=1 and no restart: a wrong
# answer scores 0, exactly like not answering. So confidence never vetoes a
# submission. It decides WHEN to stop refining: once confidence >= this, submit.
SUBMIT_CONFIDENCE = 0.9
# Wall-clock seconds after `start` by which we submit our best answer no matter what.
# Challenge budget is 600 s; leave margin for the submit round-trip and approval.
SUBMIT_DEADLINE_S = 540.0
# Align/locate stop this long before SUBMIT_DEADLINE_S, so the final (measure) stage still gets to run:
# a real measurement late beats a skipped one. The final stage itself starts any time before the deadline.
FINAL_STAGE_RESERVE_S = 30.0
# Seconds a human gets to answer the y/N submit prompt before we keep waiting
# (time keeps counting: approvals cost score).
APPROVAL_TIMEOUT_S = 60.0

# ---- instrument ----------------------------------------------------------
MAX_RPS = 15.0  # server allows 20/s per key; stay under it
WD_MARGIN_M = 2e-4  # keep stage wd this far above wdMin (touch alarm = -50)
IMAGE_SHAPE = (768, 1024)  # /image is always this shape, even at reduced scan res
# Retries: 429 / 503 (busy, capacity) mean the server did not process the request, so the wrapper resends
# with no attempt limit. Calls stop retrying (and raise, so the stage fails soft and finalize still runs)
# once the instrument's elapsed time passes these limits:
RETRY_UNTIL_S = SUBMIT_DEADLINE_S  # every call except submit
SUBMIT_RETRY_UNTIL_S = 1800.0  # submit keeps trying; the server ends it with run_over, not 503
CONNECT_RETRY_S = 900.0  # opening a sandbox / starting a run (the run clock is not running yet)
TRANSPORT_RETRY_PAUSE_S = 2.0  # pause after a network error or 502/504 (no Retry-After)

# ---- server outages (outage.py) ------------------------------------------
OUTAGE_PATIENCE_S = 240.0  # keep repeating one step for this long; a run lasts 600 s, so later is hopeless anyway
OUTAGE_PAUSE_S = 2.0  # between tries, if the server does not say how long to wait

# ---- align: column (align/column.py) -------------------------------------
# Knobs run from -1 to 1 (no unit). Bigger steps beat meter rounding; smaller steps follow the curve better.
GUN_STEP = 0.15  # how far each gun knob is nudged to see which way is up
GUN_MAX_JUMP = 0.6  # longest single move per knob, so one bad reading can't throw us far off
GUN_MAX_ROUNDS = 4  # at most 9-10 writes each; the budget is 180 writes per run
GUN_GOOD_ENOUGH = 0.98  # stop at this share of beam current: more costs time and barely helps the image
GUN_MIN_GAIN = 0.02  # a round that gains less than this halves the step
PANEL_SETTLE_MARGIN_S = 0.05  # wait one frame + this before reading a panel meter (instrument time, not a write)
METER_STEP = 0.2  # first nudge for the aperture and stigmator-centre knobs
METER_MAX_ROUNDS = 3  # 4 writes each (the step halves every round)
WOBBLE_GOOD_ENOUGH_PX = 0.3  # the panel shows 0.1 px steps
STIG_SHIFT_GOOD_ENOUGH_PX = 0.1

# ---- align: focus (align/focus.py) ----------------------------------------
FOCUS_MIN_SIGNIFICANCE = 4.0  # real frames: empty views stay below 1, a pad 1.2 mm out of focus gives 4, in focus 29
# locate's focus search (focus.focus_target / bracket_search) starts from the stage wd readout, not from the focus:
# every scored challenge starts 0.3-0.65 mm out of focus. In-focus setting minus wd in the 16 scored runs of
# 2026-12-17 (locate sweep; the measure stage's own focus where it ran, at 30 um after the stigmator): 14 runs
# -0.02 to -0.19 mm (median -0.08); um-asic-m3-width +0.55 / +0.75 mm; um-pic-spiral-pitch's locate sweep
# ran off to +0.7 mm, its measure stage found -0.13 to -0.17 mm. Sandbox autofocus at the 100x map (fixtures/mini,
# seed 1, coarse at that view): asic +0.04, photonic -0.09, metalens +0.11, soimems -0.32 mm.
# So: 5 readings 0.1 mm apart over wd -0.3 .. +0.1 mm, step on past an end while it still scores high (m3), then a
# reading 25 um either side of the parabola's peak. Simulated on score curves fitted to the 29 recorded real locate
# sweeps (scripts/focus_sim.py): median error 15 um with 7.3 images, the old +-1 mm 5 + 3 + 3 search 22 um with 10.
FOCUS_WD_OFFSET_M = -100e-6
FOCUS_STEP_M = 100e-6
FOCUS_POINTS = 5
FOCUS_FINE_M = 25e-6  # about the old third round's spacing (31 um)
FOCUS_END_RATIO = 0.5  # keep stepping past an end that still scores this share of the best (bracket_search)
FOCUS_MAX_LOOKS = 13  # 13 images + 1 final write: never more writes than the old 11-image autofocus + its move

# ---- locate: stage map (locate/overview.py) -------------------------------
OVERVIEW_MAG = 100.0  # lowest the control allows: one frame is 1.27 x 0.95 mm
OVERVIEW_STAGE_Y_M = 1.4e-4  # frames at +/- this stageY together cover the whole +/-0.6 mm stage
# Beam settings locate switches to, because challenges start with very different voltages and detectors.
# photonic, metalens: their surface is an insulator and charges up. Live at 6.5 kV, the grating view was pure white
# after 5 images; at 1.5 kV the brightness did not move at all in 8 images, and the column stayed aligned.
# soimems: the backscatter detector makes the metal pads outshine the comb, so always use the standard one.
LOCATE_BEAM = {
    "photonic": {"hv": 1500.0, "detector": "etd"},
    "metalens": {"hv": 1500.0, "detector": "etd"},
    "soimems": {"hv": 2500.0, "detector": "etd"},  # fingers keep their size under repeated imaging here; at 15 kV they grow
}
LOCATE_KEEP_BEAM = ("um-pic-spiral-pitch",)  # the spiral is buried: a weak beam would not reach it
# One map frame instead of two (saves a write and an image) where every recorded real map (11 live + sandbox maps,
# runs/live-traces/live-2026-12-17, frames_raw) found the same target from one frame as from both: the lens, its
# test field and the spiral sit within 0.11 mm of stage y 0 and the metal window at y +0.04..+0.06 mm, so a frame
# centred at 0 (+-0.47 mm) holds them with room to spare; bond pads sit in rows at y +-0.52 mm, outside a centred
# frame, and the -0.14 mm frame found a pad on all 8 asic maps (the +0.14 one did too, in the other row). Two
# frames stay for the combs (one frame alone picked a spot off the comb on 2 maps), the gratings (one frame put the
# right grating's wide end 20-40 um off, more than the 15 um view) and the cladding (0.4 mm out).
OVERVIEW_TILES_Y = {
    **dict.fromkeys(("um-lens-diameter", "um-lens-period", "um-lens-pillar-diameter", "um-pic-spiral-pitch",
                     "um-asic-m1-width", "um-asic-m2-width", "um-asic-m3-width", "um-asic-m4-width"), (0.0,)),
    "um-asic-pad": (-OVERVIEW_STAGE_Y_M,),
}
# How locate focuses on its target (writes / requests, after the map):
#   "search": 5 readings around wd - 0.1 mm + 2 fine (focus.focus_target defaults): ~8 / 15
#   "quick":  3 readings 0.1 mm apart around wd - 0.1 mm, parabola, no fine round: 4 / 7 (more only off the window)
#   "none":   no image; focus set to wd + FOCUS_WD_OFFSET_M in the write that moves onto the target: 1 / 1
# Fake, measure after align at the true target with the focus off by d (dev seeds 1-3): lens diameter, MEMS pitch, bond pad and spiral passed 3/3 with unchanged requests at d = 0,
# +-60, +-120 um; the others needed more requests or failed at +-120. Real in-focus minus (wd - 0.1 mm) for those
# four: lens -0.01, MEMS pitch +0.07, pad +0.04..+0.06, spiral (measure stage) -0.03..-0.07 mm: inside +-0.12.
# "quick" vs "search" on curves fitted to the real sweeps (scripts/focus_sim.py): median error 25 vs 14 um,
# P(> 50 um) 0.26 vs 0.22 (old 11-image search: 22 um, 0.33); the fake measure stages lost no pass at +-60 um.
# um-lens-diameter stays "quick": the fake's lens is 10x smaller than the real one (74 um view, not 726 um), and
# fake seed 8, whose focus is 0.35 mm from wd - 0.1 mm, then failed the full pipeline. On the real lens (0.7 um
# pixels, in focus 0.01 mm from wd - 0.1 mm) "none" should do: worth 3 images if the team accepts that.
LOCATE_FOCUS = dict.fromkeys(("um-mems-pitch", "um-asic-pad", "um-pic-spiral-pitch"), "none")
LOCATE_FOCUS_DEFAULT = "quick"
# Settings known from an earlier run of the same challenge: {challenge id: {"x": m, "y": m, "focus": m (optional)}}.
# locate.solve then sets them in one write and checks one frame for edges instead of mapping. Empty: nothing reused.
LOCATE_KNOWN: dict[str, dict[str, float]] = {}
COMB_FOCUS_OFFSET_M = 35e-6  # focus this far along the comb, so the measured spot stays fresh (30 um view, comb ~150 um)
FOCUS_FOV_M = 120e-6  # view width for focusing on the target: shows a whole pad, so there are edges in view

# ---- harness -------------------------------------------------------------
# Seeds with seed % HOLDOUT_MODULUS == 0 are held out: nobody tunes on them.
# The harness skips them unless you pass --include-holdout (final evaluation only).
HOLDOUT_MODULUS = 5
DEFAULT_DEV_SEEDS = (1, 2, 3, 4, 6, 7, 8, 9)
# Offline runs have no real latency: estimate live wall time as requests x this. Measure it with
# `harness --source live` and update.
# Measured 2026-12-15 (asic seed 1, healthy part of the run): 30 requests in 44.0 s = 1.47 s/request.
# set ~0.7 s median, acquire ~2.15 s median (wait(frameTime) + ~350 kB PNG). Server was loaded (503 busy
# soon after), so this may be pessimistic. Not counted here: session creation (~45 s, before `start`)
# and 503-busy stalls (the server excludes engine-page waits from scored time).
LIVE_S_PER_REQUEST = 1.5

# ---- Claude agent (orchestrator/agent.py) --------------------------------
LLM_MODEL = "claude-opus-5-5"
LLM_EFFORT = "high"  # low | medium | high | xhigh | max. Team choice for the scored runs.
LLM_FAST = True  # speed="fast": ~2.5x output speed at 2x price; wall clock counts in the score.
LLM_MAX_TURNS = 40  # hard stop on agent loop iterations per run
LLM_MAX_TOKENS = 16000
LLM_IMAGE_MAX_PX = 512  # downscale frames before sending to Claude (tokens = latency)
