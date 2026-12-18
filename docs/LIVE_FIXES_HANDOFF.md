# Handoff: fixes after the scored runs of 2026-12-17

For: the next agent (or person) picking this up. Written 2026-12-17 by the session that did the work.
Read `CLAUDE.md` first: its hard rules apply (never `submit`, never start a scored challenge, never `give_up`,
never print `.env`). A scored run needs Brendan's explicit go-ahead every time.

## 1. Where things are

| What | Where |
|---|---|
| Integration branch (everything below is merged here) | `fix/live-run-failures`, worktree `.claude/worktrees/live-fixes` |
| Base of that branch | `origin/main` @ 774aeac + Varrun's draft PR #17 (`origin/config/agent-opus-high-fast`) |
| Recorded live data (not in git, 1.8 GB) | `runs/live-traces/live-2026-12-17/` in the main checkout (from `~/Downloads/live-2026-12-17-frames.zip`) |
| Varrun's own summary of the scored runs | `runs/live-traces/live-2026-12-17/FINDINGS.md`, per run `runs/<run>-LIVE/SUMMARY.txt` |
| Real-frame replay, before / after | `runs/replay-before/`, `runs/replay-after/` in the main checkout |
| Fake harness, before / after | `.claude/worktrees/live-fixes/runs/runs/{before,after}-{measure,all}/` |
| Worker branches (already merged, can be deleted) | `fix/live-agent`, `fix/live-refocus`, `fix/live-feature`, `fix/live-mems`, `fix/live-replay` |

The branch is pushed and a PR is open from it (see `gh pr list`).

## 2. What happened in the scored runs

Varrun ran all 16 challenges scored on his key, agent mode: 3 solved (`um-lens-diameter` 785, `um-mems-pitch` 757,
`um-mems-gap` 664; total 2206 / 16000), 11 wrong, 2 never submitted (`um-pic-grating-pitch`, `um-lens-period`:
180 actions spent, submit got 404; the server still shows `attempts_left: 1` for these two on his key).

Causes found in the traces:

1. `refocus` cost 55-63 actions and 100-374 s per call; two calls plus align used up the 180 actions.
2. The measure stage turns the scan about 85 degrees on purpose. The agent read that as leftover misalignment,
   zeroed it, and then trusted one-frame `measure_feature` readings on a different view.
3. `details.good = true` from `measure_feature` was wrong again and again (pillar 476 nm for about 240 nm,
   M3 198 / 285 / 425 nm at one place, cladding 0.12 then 1.70, tilt height 47.5 um).
4. Solvers built on the fake break on real frames (MEMS width/gap 6-424 nm, ASIC track steps, tilt height finds
   no band, cladding band fits fail).
5. Wrong or no target (spiral locate landed on the meander heater; pad "no square pad in the 200 um view").

## 3. What is fixed on `fix/live-run-failures`

| Area | File(s) | Change | Checked on |
|---|---|---|---|
| Agent rules | `orchestrator/agent.py` | Budget table from the live traces (refocus 30); a heavy tool is refused if it could pass the deadline; only a scripted value or two agreeing `good=true` readings at the same view can be submitted; propose at once at scripted confidence 1.0 or when two independent readings agree; tools say the stage's scan rotation is deliberate; limits on repeated rejected readings | unit tests, one offline cassette |
| Refocus | `measure/refocus.py`, `measure/stig.py` | At most 29 actions (was 55-63), 19-27 frames (was 36-55); sweep range widened to -0.9 | recorded live sweep curves, fake |
| `good` flag | `measure/plausible.py`, `measure/feature.py`, `measure/generic.py` | Orientation, blur, pixels-across, structure cross-checks against the scripted stage's result (`context`), no pass on missing spread; tilt read from `ro["stage"]["tilt"]` | 507 recorded real frames |
| MEMS width / gap | `measure/comb.py` | Finger angle searched near vertical only (the old code locked onto the backbone bar at -86 degrees and shrank lengths about 15x); rim-box fit with a floor per side; steepest-edge method back as cross-check; self-check on width + gaps = period; retune of focus/stig when the two methods disagree | recorded real frames, fake |
| Replay tool | `scripts/replay_live.py`, `docs/LIVE_REPLAY.md` | Replays recorded real frames through `measure_feature` and scores against labels | reproduces 47 of 48 recorded readings within 1 % |
| Key choice | `instrument/client.py` | `SEMTWIN_KEY_NAME=SEMTWIN_KEY2` picks the operator key; no fallback to another key | unit tests |

### Numbers

Real frames (`scripts/replay_live.py --stage-frames`, 507 readings):

| | before | after |
|---|---|---|
| readings flagged `good=true` | 267 | 33 |
| known wrong but accepted | 56 | 1 |
| known correct and accepted | 13 | 12 |
| correct but refused | 1 | 5 |

Real frames, MEMS solver: server-accepted gap frame 1.542 -> 1.536 um (accepted value 1.5416); sandbox seed 1 gap
25-43 nm -> 1.653 um (truth 1.675), width 25-41 nm -> 3.299 um (truth 3.319).

Fake harness (dev seeds 1-4 6-9, 128 cases, scripted), before = integration base, after = this branch:

| | before | after |
|---|---|---|
| measure only, total / 16000 | 14223 | 14211 |
| measure only, pass rate | 0.984 | 0.984 |
| full pipeline, total / 16000 | 11001 | 10966 |
| full pipeline, pass rate | 0.961 | 0.961 |

Only three challenges move: MEMS gap 880 -> 869 (full pipeline 703 -> 682), MEMS width 875 -> 873 (695 -> 681),
grating duty 953 -> 955 (729 -> 730). The MEMS drop is time: the retune adds 20-30 s on 5 of 16 seeds, because the
fake draws edges as 3-7 px ramps and the two edge methods never agree there. The fake does not exercise the agent
rules or `refocus`, so it says nothing about those.

Tests on the merged branch: 375 passed, 4 skipped, 2 deselected; lint clean.

## 4. What is NOT fixed, and what is unverified

Not fixed:
- ASIC M1-M4 track solver, tilt height, cladding, spiral locate + pitch, pad on real frames. After the new `good`
  rules no ASIC or grating-pitch `measure_feature` reading is accepted at all, so those challenges rest on the
  scripted solvers, which have not been reworked.
- `opm.line_angle` returns the opposite sign to what `opm.sheared_profile` straightens (found by the MEMS worker,
  worked around inside `comb.py` only).
- `measure._mems_pitch_frame` read 4.42 um on a 20 um view with about 3 fingers.
- stigX is not tuned by `refocus`.

Unverified (nothing in this branch has run on the real microscope):
- The new `refocus` live; its last fine-focus step has no test (the fake gives no edge signal there).
- The MEMS retune on blurred frames. The frame the scripted stage used in the scored gap run still reads +6 %
  (limit 3 %) without it.
- Scored `um-mems-width`: two methods give 4.2 and 4.4 um on 8-bit frames; truth unknown.
- The server clock: runs reached 714 s on our clock and were still accepted. The server leaves out time spent
  waiting for the engine (`docs/challenges.json` scoring notes), so it runs slower than wall time.

Facts learned that change earlier assumptions:
- Each MEMS challenge has its own comb (periods 14.44, 15.47, 15.96 um). Do not carry sizes from one challenge
  to another.
- The server measures to the steep OUTER edge (only that convention is within 3 % of the accepted gap).
- Fake sizes are no guide to real sizes (the real lens is about 10x the fake one). Never set a plausible range
  from the fake.
- Real frames carry bursts of 2-3 bright rows on up to 13 % of rows. A per-row de-streak fixed nothing and broke
  one case, so none was added.

## 5. Scored attempts: plan and state

- Brendan's `.env` holds three operator keys: `SEMTWIN_KEY`, `SEMTWIN_KEY2`, `SEMTWIN_KEY3`. Each key has its own
  sandbox and one attempt per challenge. Team score = best operator per challenge.
- Open question for Brendan / the organisers: our own notes say "one key per person, never shared", 4 operators
  per team. Check before the demo depends on three keys in one person's hands.
- Not yet known: whether the scored specimen is the same for every key. The first scored `um-lens-diameter` on a
  new key settles it (Varrun's accepted value: 426.9 um).
- Agreed approach: one challenge at a time; sandbox first; a scored attempt only after the sandbox passes; a
  failed attempt's frames go into the replay tool before the next key is spent; keep one key for the final code.
- Suggested order: (1) lens-diameter, mems-pitch, mems-gap; (2) lens-period, grating-pitch; (3) mems-width,
  pillar-diameter, grating-duty (seed 1 truth exists); (4) pad and M1-M4; (5) tilt height, cladding, spiral.

## 6. Commands

```bash
cd .claude/worktrees/live-fixes
uv sync
uv run pytest && uv run ruff check src tests scripts

# fake harness (before-runs already exist under runs/runs/before-*)
uv run python -m microscopy.harness --module measure --workers 4 --out runs/after-measure
uv run python -m microscopy.harness --module all     --workers 4 --out runs/after-all
uv run python -m microscopy.harness --compare runs/runs/before-measure runs/runs/after-measure
uv run python -m microscopy.harness --compare runs/runs/before-all     runs/runs/after-all

# real-frame replay (about 90 s)
R=/Users/brendan/coding/microscopy-hackathon/runs
uv run python scripts/replay_live.py --root $R/live-traces/live-2026-12-17 --stage-frames --out $R/replay-after
uv run python scripts/replay_live.py --compare $R/replay-before $R/replay-after

# sandbox dry-run on one key (no score, nothing submitted); keep full frames for the replay tool
SEMTWIN_KEY_NAME=SEMTWIN_KEY2 MICROSCOPY_RAW_FRAMES=1 \
  uv run python -m microscopy.orchestrator --challenge um-lens-diameter --seed 1 --mode scripted
```

A scored run is `--live --i-mean-it` plus two y/N prompts. Do not run it without Brendan saying so for that
challenge and that key.

## 7. Next steps, in order

1. Get the PR from `fix/live-run-failures` reviewed (it contains Varrun's PR #17 commits).
2. Sandbox run-through of all 16 on one key, scripted mode and agent mode, seeds 1-4 (not 5), raw frames on.
   Compare with the seed 1 truth (`git show origin/harness/real-truth:docs/HARNESS_TRUTH.md`): mems width
   3.319 um, gap 1.675 um, pillar 236.6 nm, duty 0.549, grating pitch 0.928 um.
3. Check the new `refocus` and the MEMS retune in that run-through: actions per call, time per call, result.
4. Rework the solvers in section 4 against the recorded frames, one challenge at a time, with the replay tool.
5. Only then spend scored attempts, in the order of section 5.
