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
# Width w of gun transmission T = exp(-(knob - best)^2 / w) on the real microscope: tilt knobs 0.06, shift knobs
# 0.10, in all 17 align rounds of the scored runs of 2026-12-17 (fit error < 1e-3). With them and the peak at 1,
# steps on 3 knobs are enough (4-5 writes). If the readings disagree, the widths are measured, then rounds run.
GUN_WIDTH_TILT = 0.06
GUN_WIDTH_SHIFT = 0.10
ALIGN_MAX_WRITES = 30  # cap for one align_column call (normal: 4-5 real, 8 fake); the old code's worst live run used 29
GUN_MAX_JUMP = 0.6  # longest single move per knob, so one bad reading can't throw us far off
GUN_MAX_ROUNDS = 4  # fallback rounds if the formula does not hold: 9-10 writes each; the budget is 180 per run
GUN_GOOD_ENOUGH = 0.98  # stop at this share of beam current: more costs time and barely helps the image
GUN_MIN_GAIN = 0.02  # a round that gains less than this halves the step
# First read of the panel meters, before the frame time is known: longer than the longest start frame of the 16
# challenges (1024x768 at 1.5 us = 1.95 s). Instrument time, and the server leaves its own engine time out of t.
ALIGN_FIRST_WAIT_S = 2.0
PANEL_SETTLE_MARGIN_S = 0.05  # wait one frame + this before reading a panel meter (instrument time, not a write)
METER_STEP = 0.2  # nudge for the aperture and stigmator-centre knobs (the real meters were checked up to here)
METER_MAX_JUMPS = 4  # 1 write each, after 2 probes; recorded real meters needed 1 jump 52 of 58 times, never over 3
WOBBLE_GOOD_ENOUGH_PX = 0.3  # the panel shows 0.1 px steps
STIG_SHIFT_GOOD_ENOUGH_PX = 0.1

# ---- align: focus (align/focus.py) ----------------------------------------
FOCUS_MIN_SIGNIFICANCE = 4.0  # real frames: empty views stay below 1, a pad 1.2 mm out of focus gives 4, in focus 29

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
# Run align -> locate -> measure -> get_state before the first LLM call. In all 16 scored runs of 2026-12-17 Claude's
# first 4 turns asked for exactly these (64 turns, 47 s of LLM latency, all on the scored clock).
AGENT_PRELUDE = True
# Worst-case actions per heavy agent tool; a tool is refused when it could leave fewer than MIN_WRITES_LEFT of the
# 180 (orchestrator/agent.py). Live scored traces of 2026-12-17, max seen per call, rounded up: align 29, locate 16,
# measure 31 (um-lens-pillar-diameter), autofocus 12, align_column 13. refocus is the measure module's contract
# (measure/refocus.py MAX_WRITES = 30; the old one took 39-71). measure_feature only scans a frame: 0 actions in all
# 68 calls. Targets once the per-module budget work lands: align <= 20, locate <= 12, refocus <= 29.
TOOL_WRITES = {"refocus": 30, "run_stage/align": 30, "run_stage/locate": 20, "run_stage/measure": 35,
               "autofocus": 15, "align_column": 15}
# Worst-case wall seconds per heavy tool in the same traces (max seen, rounded up). The scored clock leaves out
# engine waits, so it runs slower than wall time (um-mems-pitch scored 757 => t <= 139 s at 269 s wall): these are
# upper bounds. refocus: 30 actions at the slowest rate seen (um-pic-cladding, 374 s for 71 actions = 5.3 s each).
TOOL_SECONDS = {"refocus": 160, "run_stage/align": 70, "run_stage/locate": 75, "run_stage/measure": 110,
                "autofocus": 35, "align_column": 50}

# ---- warm start from an earlier run (recorded.py) -------------------------
# Set the column knobs and focus recorded in an earlier run of the same challenge in one write, check the meters,
# and fall back to the normal pipeline if they are off. Off until the team agrees it is within the rules and one
# run on a second key has shown that the settings carry over.
USE_RECORDED_SETTINGS = False
