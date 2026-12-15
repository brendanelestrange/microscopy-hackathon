"""Dashboard reads only trace.jsonl; the shipped example must always render."""

from pathlib import Path

from microscopy import trace
from microscopy.dashboard.data import EXAMPLE, list_traces, load, state_at

APP = Path(__file__).resolve().parents[1] / "src" / "microscopy" / "dashboard" / "app.py"


def test_example_trace_is_shipped_and_valid():
    events = load(EXAMPLE)
    assert len(events) > 20 and all(e["v"] == trace.SCHEMA_VERSION for e in events)
    assert EXAMPLE in list_traces()


def test_state_at_end_of_example():
    events = load(EXAMPLE)
    s = state_at(events, len(events) - 1, EXAMPLE.parent)
    assert s.image is not None and s.image.exists()
    assert {"align", "locate", "measure"} <= set(s.modules)
    assert s.ledger["writes"] > 0 and s.answer and "value" in s.answer
    assert s.controls  # cumulative `set` params


def test_state_tracks_approval_requests(tmp_path):
    tr = trace.MemoryTracer()
    tr.emit("agent", "approval_request", params={"answer": {"value": 1e-6}}, why="submit?")
    assert state_at(tr.events, 0, tmp_path).pending_approval is not None
    tr.emit("human", "approval", params={"approved": True})
    assert state_at(tr.events, 1, tmp_path).pending_approval is None


def test_app_renders_example_headless(monkeypatch):
    from streamlit.testing.v1 import AppTest

    from microscopy.dashboard import data

    monkeypatch.setattr(data, "list_traces", lambda *a, **k: [EXAMPLE])
    at = AppTest.from_file(str(APP), default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    assert any("writes" in m.label for m in at.metric)
