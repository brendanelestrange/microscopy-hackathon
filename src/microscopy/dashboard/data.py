"""Trace -> dashboard state. Pure functions (no Streamlit) so they are testable offline.

The dashboard reads ONLY trace.jsonl files (schema in microscopy/trace.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from microscopy import config, trace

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
        if ev["action"] in ("TOUCH_ALARM", "error"):
            st.alarms.append(ev)
    st.recent = events[max(0, i + 1 - recent) : i + 1][::-1]
    return st
