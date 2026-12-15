# dashboard + presentation

Owner: Angelina Ju

## Goal
Judges and the team watch the agent work: current image, controls, time/writes/dose, each module's
why + confidence, the agent's reasoning and the human approval. Also the final presentation.

## Interface
Reads ONLY `trace.jsonl` files (schema: `src/microscopy/trace.py`, fields v, run_id, seq, ts, t, module,
action, params, image, dose_C, confidence, why, ledger). Frames are PNGs next to the trace.
```
uv run streamlit run src/microscopy/dashboard/app.py       # replay or live-follow runs/**/trace.jsonl
uv run python scripts/make_example_trace.py [--agent]       # regenerate the shipped example
```
`data.py` = pure trace -> state (tested). `app.py` = Streamlit UI.

## May call
`microscopy.trace`, `microscopy.config`. No microscope, no API key.

## Metric
Can a judge understand in 10 s what the agent is doing and why? Live view refresh <= 1 s.

## Baseline
Working replay + live follow with metrics row, image, module why/confidence bars, controls, event table.

## Ideas
Timeline of confidence per module, score-vs-time curve (`scoring.py`), image overlay of candidates and
measured edges (emit them in trace params), agent message stream, slides from a recorded run.

## Rules that apply to everyone
- Microscope access only through `microscopy.instrument.Instrument`. Units SI.
- Never `submit`, `start` a scored challenge or `give_up`. Sandbox only. 1 sandbox per person: `connect()` closes your old one, so never run two things against the live API at once.
- Never print or commit `.env` / keys.
- Don't tune on holdout seeds (seed % 5 == 0). The harness skips them unless `--include-holdout`.
- PR = harness numbers before/after (template asks for them). `uv run pytest` and `uv run ruff check` green.

## Papers/notes
