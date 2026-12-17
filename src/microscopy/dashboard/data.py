"""Trace -> dashboard state. Pure functions (no Streamlit) so they are testable offline.

The dashboard reads ONLY trace.jsonl files (schema in microscopy/trace.py), plus the small launch.json it
writes itself next to a run it started (seed / source / mode are not in the trace).
"""

from __future__ import annotations

import contextlib
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlencode

from microscopy import challenges, config, trace

EXAMPLE = Path(__file__).with_name("example") / "trace.jsonl"
STAGE_MODULES = ("align", "locate", "measure", "orchestrator", "agent")


def list_traces(runs_dir: Path = config.RUNS_DIR) -> list[Path]:
    """Newest first, the shipped example last."""
    found = sorted(runs_dir.glob("**/trace.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [*found, EXAMPLE] if EXAMPLE.exists() else found


def load(path: Path) -> list[dict]:
    return trace.load(path)


@dataclass
class State:
    seq: int
    image: Path | None = None  # absolute path of the latest frame at or before seq
    image_event: dict | None = None
    controls: dict = field(default_factory=dict)  # cumulative from `set` events
    ledger: dict = field(default_factory=dict)
    dose_C: float = 0.0
    t: float = 0.0
    modules: dict = field(default_factory=dict)  # module -> {"why", "confidence", "action", "seq"}
    answer: dict | None = None  # latest proposed answer
    pending_approval: dict | None = None  # agent/human-in-the-loop request not yet answered
    alarms: list[dict] = field(default_factory=list)
    recent: list[dict] = field(default_factory=list)


def state_at(events: list[dict], i: int, run_dir: Path, recent: int = 15) -> State:
    """Dashboard state after event index i (inclusive)."""
    i = max(min(i, len(events) - 1), 0)
    st = State(seq=i)
    for ev in events[: i + 1]:
        if ev.get("image"):
            st.image, st.image_event = run_dir / ev["image"], ev
        if ev["module"] == "instrument" and ev["action"] == "set":
            st.controls.update(ev["params"])
        if ev.get("ledger"):
            st.ledger = ev["ledger"]
        st.dose_C, st.t = ev.get("dose_C", st.dose_C), ev.get("t", st.t)
        if ev["module"] in STAGE_MODULES and (ev.get("why") or ev.get("confidence") is not None):
            st.modules[ev["module"]] = {"why": ev.get("why", ""), "confidence": ev.get("confidence"),
                                        "action": ev["action"], "seq": ev["seq"]}
        ans = ev["params"].get("answer") if isinstance(ev.get("params"), dict) else None
        if ans and ev["module"] in ("measure", "orchestrator", "agent"):
            st.answer = ans
        if ev["action"] == "approval_request":
            st.pending_approval = ev
        elif ev["action"] in ("approval", "approval_timeout"):
            st.pending_approval = None
        if ev["action"] in ("TOUCH_ALARM", "error", "llm_error"):
            st.alarms.append(ev)
    st.recent = events[max(0, i + 1 - recent) : i + 1][::-1]
    return st


# ---------------------------------------------------------------------------------------------------------
# Experimenter front end: launching a run, reading it in plain units, run history. Still pure (no Streamlit).

SOURCES = ("fake", "sandbox")  # what the Run panel offers. Never "live": see orchestrator_cmd.
MODES = ("scripted", "agent")
PIPELINE = ("align", "locate", "measure")  # the scripted stages, in order
# Flags that start a SCORED challenge (one attempt, no restart). The dashboard must never pass them.
FORBIDDEN_FLAGS = frozenset({"--live", "--i-mean-it"})
LAUNCH_FILE = "launch.json"  # written by the dashboard next to a trace it started: seed / source / mode

_RUN_ID = re.compile(r"^\d{8}-\d{6}-(?P<challenge>.+?)(?P<live>-LIVE)?$")


def orchestrator_cmd(challenge: str, seed: int, source: str, mode: str, python: str = sys.executable) -> list[str]:
    """The dry-run orchestrator command for the Run button. Refuses anything that could start a scored run."""
    if challenge not in challenges.challenge_ids():
        raise ValueError(f"unknown challenge {challenge!r}")
    if source not in SOURCES:
        raise ValueError(f"source must be one of {SOURCES}, not {source!r}")
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, not {mode!r}")
    cmd = [python, "-m", "microscopy.orchestrator", "--challenge", challenge, "--seed", str(int(seed)),
           "--source", source, "--mode", mode]
    if FORBIDDEN_FLAGS & set(cmd):  # unreachable with the checks above; kept so a later edit can't slip one in
        raise ValueError("the dashboard never starts a scored run")
    return cmd


def run_blocked(source: str, own_run_going: bool, sandbox_run_going: bool) -> str | None:
    """Why the Run button is disabled, or None. One sandbox per person: a second run would close the first."""
    if own_run_going:
        return "a run you started is still going"
    if source == "sandbox" and sandbox_run_going:
        return "a sandbox run is in progress (one sandbox per person)"
    return None


def challenge_of(run_id: str) -> str | None:
    """'20261217-165910-um-asic-pad' -> 'um-asic-pad' (None if the name is not an orchestrator run dir)."""
    m = _RUN_ID.match(run_id)
    if m and m["challenge"] in challenges.challenge_ids():
        return m["challenge"]
    return None


def find_new_trace(challenge: str, before: set[Path], since: float,
                   runs_dir: Path = config.RUNS_DIR) -> Path | None:
    """Newest trace for `challenge` that did not exist in `before` and was written at or after `since`."""
    new = [p for p in runs_dir.glob("*/trace.jsonl")
           if p not in before and challenge_of(p.parent.name) == challenge and p.stat().st_mtime >= since]
    return max(new, key=lambda p: p.stat().st_mtime, default=None)


def write_launch(run_dir: Path, **meta) -> None:
    (run_dir / LAUNCH_FILE).write_text(json.dumps(meta, indent=1))


def read_launch(run_dir: Path) -> dict:
    with contextlib.suppress(OSError, json.JSONDecodeError):
        return json.loads((run_dir / LAUNCH_FILE).read_text())
    return {}


def format_value(value, unit: str = "m") -> str:
    """SI -> what an experimenter reads: 4.123e-7 m -> '412.3 nm'. Dimensionless (unit '1') stays a number."""
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        return "–"
    if unit != "m":
        return f"{value:.4g}"
    a = abs(value)
    for scale, name in ((1e-3, "mm"), (1e-6, "µm")):
        if a >= scale:
            return f"{value / scale:.4g} {name}"
    return f"{value / 1e-9:.4g} nm"


def timeline(events: list[dict]) -> list[tuple[float, str, float]]:
    """(t [s], module, confidence) for every judgement a pipeline module made, in trace order."""
    return [(float(e.get("t", 0.0)), e["module"], float(e["confidence"])) for e in events
            if e.get("module") in STAGE_MODULES and e.get("confidence") is not None]


@dataclass
class Progress:
    stages: tuple[str, ...]  # what to draw, in order; the last one is always "submit"
    done: tuple[str, ...]
    current: str | None  # None before anything happened
    dry_run: bool | None = None  # from the orchestrator decision; None until it decides
    submitted: bool = False  # True only if the instrument logged a real SUBMIT


def stage_progress(events: list[dict]) -> Progress:
    """Where the run is: align -> locate -> measure -> submit (agent runs: agent -> submit)."""
    agent = any(e.get("module") == "agent" for e in events)
    stages = ("agent", "submit") if agent else (*PIPELINE, "submit")
    done = {e["module"] for e in events if e.get("action") == "stage"}
    decision = next((e for e in reversed(events) if e.get("module") == "orchestrator"
                     and e.get("action") == "decision"), None)
    submitted = any(e.get("action") == "SUBMIT" for e in events)
    if decision is not None:
        done |= set(stages[:-1])
    if decision is not None or submitted:
        done.add("submit")
    current = next((s for s in stages if s not in done), None) if events else None
    if current is None and events:
        current = "submit"
    return Progress(stages, tuple(s for s in stages if s in done), current,
                    None if decision is None else bool(decision["params"].get("dry_run", True)), submitted)


def final_answer(events: list[dict]) -> tuple[float | None, float | None]:
    """(value, confidence): the orchestrator's decision if it made one, else the latest proposed answer."""
    for want in (("orchestrator",), ("measure", "agent")):
        for e in reversed(events):
            ans = e.get("params", {}).get("answer") if isinstance(e.get("params"), dict) else None
            if e.get("module") in want and isinstance(ans, dict) and "value" in ans:
                return ans["value"], e.get("confidence")
    return None, None


def truth_of(events: list[dict]) -> float | None:
    """Ground truth, if the run recorded it (fake runs only) as params.truth = value or {"value": value}.

    The orchestrator does not record it yet; this is the format proposed to its owner.
    """
    for e in events:
        tr = e.get("params", {}).get("truth") if isinstance(e.get("params"), dict) else None
        if isinstance(tr, dict):
            tr = tr.get("value")
        if isinstance(tr, (int, float)) and math.isfinite(tr) and tr != 0:
            return float(tr)
    return None


def rel_error(value: float | None, truth: float | None) -> float | None:
    if value is None or truth is None or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return (value - truth) / truth


def elapsed(events: list[dict]) -> float:
    """Seconds the run has used so far (instrument clock if logged, else trace time)."""
    for e in reversed(events):
        if e.get("ledger", {}).get("elapsed_s") is not None:
            return max(float(e["ledger"]["elapsed_s"]), float(e.get("t", 0.0)))
    return float(events[-1].get("t", 0.0)) if events else 0.0


def run_summary(path: Path) -> dict:
    """One History row for a trace."""
    events = load(path)
    run_dir = path.parent
    challenge = challenge_of(run_dir.name)
    meta = read_launch(run_dir)
    sp = challenges.spec(challenge) if challenge else None
    value, conf = final_answer(events)
    err = rel_error(value, truth_of(events))
    prog = stage_progress(events)
    return {
        "run": run_dir.name, "path": path, "challenge": challenge or "?",
        "seed": meta.get("seed"), "source": "LIVE" if run_dir.name.endswith("-LIVE") else meta.get("source"),
        "mode": meta.get("mode") or ("agent" if "agent" in prog.stages else "scripted" if events else None),
        "answer": format_value(value, sp.unit if sp else "m"), "value_si": value, "confidence": conf,
        "time_s": round(elapsed(events), 1) if events else None,
        "error_pct": None if err is None else round(100 * err, 3),
        "pass": None if err is None or sp is None else abs(err) <= sp.tolerance,
        "status": "done" if "submit" in prog.done else "incomplete",
    }


def is_run(path: Path, runs_dir: Path = config.RUNS_DIR) -> bool:
    """An orchestrator run (runs/<stamp>-<challenge>/trace.jsonl), not a harness case or the example."""
    return path.parent.parent == runs_dir and challenge_of(path.parent.name) is not None


def history(runs_dir: Path = config.RUNS_DIR) -> list[dict]:
    """One row per orchestrator run in runs_dir, newest first."""
    return [run_summary(p) for p in list_traces(runs_dir) if is_run(p, runs_dir)]


# ---- dark mode: Streamlit picks its theme when the page loads (?embed_options=dark_theme | light_theme), so the
# toggle reloads the page and carries the open trace and view through the reload in the URL.

def trace_key(path: Path, runs_dir: Path = config.RUNS_DIR) -> str:
    """Short, URL-safe id of a trace: its run dir relative to runs/, or 'example'."""
    if path == EXAMPLE:
        return "example"
    try:
        return path.parent.relative_to(runs_dir).as_posix()
    except ValueError:
        return path.parent.name


def trace_from_key(key: str | None, traces: list[Path], runs_dir: Path = config.RUNS_DIR) -> Path | None:
    return next((p for p in traces if key is not None and trace_key(p, runs_dir) == key), None)


def theme_query(dark: bool, trace: str | None = None, view: str | None = None) -> str:
    """Query string that reloads the page in the chosen theme, on the same trace and view."""
    params = {"embed_options": "dark_theme" if dark else "light_theme"}
    if trace:
        params["trace"] = trace
    if view:
        params["view"] = view
    return "?" + urlencode(params)
