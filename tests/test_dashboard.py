"""Dashboard reads only trace.jsonl; the shipped example must always render."""

import json
import os
import time
from pathlib import Path

import pytest

from microscopy import challenges, trace
from microscopy.dashboard import data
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


# ---- experimenter front end ------------------------------------------------------------------------------


def _ev(seq, module, action, t=0.0, params=None, confidence=None, ledger=None):
    return {"v": 1, "run_id": "r", "seq": seq, "t": t, "module": module, "action": action,
            "params": params or {}, "confidence": confidence, "why": "", "ledger": ledger or {}, "image": None}


@pytest.mark.parametrize("cid", challenges.challenge_ids())
@pytest.mark.parametrize("source", data.SOURCES)
@pytest.mark.parametrize("mode", data.MODES)
def test_run_command_is_always_a_dry_run(cid, source, mode):
    cmd = data.orchestrator_cmd(cid, 3, source, mode, python="py")
    assert cmd[:3] == ["py", "-m", "microscopy.orchestrator"]
    assert not data.FORBIDDEN_FLAGS & set(cmd)
    assert cmd[cmd.index("--challenge") + 1] == cid and cmd[cmd.index("--seed") + 1] == "3"
    assert cmd[cmd.index("--source") + 1] == source and cmd[cmd.index("--mode") + 1] == mode


@pytest.mark.parametrize("bad", [{"source": "live"}, {"mode": "--live"}, {"challenge": "--i-mean-it"},
                                 {"challenge": "nope"}])
def test_run_command_refuses_anything_else(bad):
    args = {"challenge": "um-asic-pad", "seed": 1, "source": "fake", "mode": "scripted"} | bad
    with pytest.raises(ValueError):
        data.orchestrator_cmd(**args)


def test_run_is_blocked_while_a_sandbox_run_is_going():
    assert data.run_blocked("sandbox", False, True)  # any tab's sandbox run blocks a second one
    assert data.run_blocked("fake", False, True) is None  # fake runs never touch the sandbox
    assert data.run_blocked("fake", True, False)  # one run at a time per tab
    assert data.run_blocked("sandbox", False, False) is None


def test_app_never_mentions_the_scored_flags():
    src = APP.read_text()
    assert "--live" not in src and "--i-mean-it" not in src and "i_mean_it" not in src


@pytest.mark.parametrize("value,unit,want", [
    (4.123e-7, "m", "412.3 nm"), (5.97502557762262e-05, "m", "59.75 µm"), (2.5e-3, "m", "2.5 mm"),
    (8e-9, "m", "8 nm"), (0.51234, "1", "0.5123"), (1.7, "1", "1.7"), (None, "m", "–"), (float("nan"), "m", "–"),
])
def test_format_value(value, unit, want):
    assert data.format_value(value, unit) == want


def test_challenge_of_run_dir_names():
    assert data.challenge_of("20261217-165910-um-asic-pad") == "um-asic-pad"
    assert data.challenge_of("20261217-165910-um-lens-pillar-diameter") == "um-lens-pillar-diameter"
    assert data.challenge_of("20261217-165910-um-asic-pad-LIVE") == "um-asic-pad"
    assert data.challenge_of("example") is None and data.challenge_of("20261217-165910-foo") is None


def test_timeline_keeps_judgements_of_pipeline_modules_only():
    events = [_ev(0, "instrument", "set", 0.1), _ev(1, "align", "probe", 0.2),
              _ev(2, "align", "result", 0.3, confidence=0.0), _ev(3, "instrument", "x", 0.4, confidence=0.5),
              _ev(4, "measure", "result", 1.5, confidence=0.8), _ev(5, "orchestrator", "decision", 1.6,
                                                                     confidence=0.8)]
    assert data.timeline(events) == [(0.3, "align", 0.0), (1.5, "measure", 0.8), (1.6, "orchestrator", 0.8)]
    assert data.timeline([]) == []


def test_stage_progress_walks_the_pipeline():
    ev = [_ev(0, "instrument", "set")]
    assert data.stage_progress([]).current is None
    assert data.stage_progress(ev).current == "align"
    ev.append(_ev(1, "align", "stage"))
    assert data.stage_progress(ev).current == "locate"
    ev += [_ev(2, "locate", "stage"), _ev(3, "measure", "stage")]
    p = data.stage_progress(ev)
    assert p.current == "submit" and p.done == ("align", "locate", "measure") and p.dry_run is None
    ev.append(_ev(4, "orchestrator", "decision", params={"answer": {"value": 1e-6}, "dry_run": True}))
    p = data.stage_progress(ev)
    assert p.done == ("align", "locate", "measure", "submit") and p.dry_run is True and not p.submitted


def test_stage_progress_agent_run():
    ev = [_ev(0, "agent", "llm_call")]
    p = data.stage_progress(ev)
    assert p.stages == ("agent", "submit") and p.current == "agent"


def test_example_trace_reads_in_plain_units():
    events = load(EXAMPLE)
    value, _conf = data.final_answer(events)
    assert value is not None and data.format_value(value).endswith(("nm", "µm", "mm"))
    assert data.stage_progress(events).current == "submit" or "submit" in data.stage_progress(events).done
    assert data.timeline(events)


def test_truth_and_error():
    assert data.truth_of([_ev(0, "measure", "result", params={"answer": {"value": 1.0}})]) is None
    ev = [_ev(0, "orchestrator", "truth", params={"truth": {"value": 4e-7}})]
    assert data.truth_of(ev) == 4e-7
    assert data.truth_of([_ev(0, "orchestrator", "truth", params={"truth": 2.0})]) == 2.0
    assert data.rel_error(4.04e-7, 4e-7) == pytest.approx(0.01)
    assert data.rel_error(None, 4e-7) is None and data.rel_error(1.0, None) is None


def _write_trace(run_dir, events):
    run_dir.mkdir(parents=True)
    (run_dir / "trace.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    return run_dir / "trace.jsonl"


def test_find_new_trace_picks_the_run_that_started_after_the_press(tmp_path):
    old = _write_trace(tmp_path / "20261217-100000-um-asic-pad", [_ev(0, "align", "probe")])
    os.utime(old, (time.time() - 100, time.time() - 100))
    other = _write_trace(tmp_path / "20261217-100001-um-lens-diameter", [_ev(0, "align", "probe")])
    before, since = {old, other}, time.time() - 1
    assert data.find_new_trace("um-asic-pad", before, since, tmp_path) is None
    new = _write_trace(tmp_path / "20261217-100105-um-asic-pad", [_ev(0, "align", "probe")])
    _write_trace(tmp_path / "20261217-100106-um-asic-m1-width", [_ev(0, "align", "probe")])
    assert data.find_new_trace("um-asic-pad", before, since, tmp_path) == new


def test_history_rows(tmp_path):
    ledger = {"elapsed_s": 3.2, "writes": 4}
    done = _write_trace(tmp_path / "20261217-100000-um-lens-diameter", [
        _ev(0, "align", "stage", 0.1, confidence=0.0),
        _ev(1, "orchestrator", "truth", 0.1, params={"truth": {"value": 4.0e-5}}),
        _ev(2, "measure", "result", 3.0, params={"answer": {"value": 4.04e-5}}, confidence=0.7, ledger=ledger),
        _ev(3, "orchestrator", "decision", 3.1, params={"answer": {"value": 4.04e-5}, "dry_run": True},
            confidence=0.7)])
    data.write_launch(done.parent, challenge="um-lens-diameter", seed=2, source="fake", mode="scripted")
    half = _write_trace(tmp_path / "20261217-100500-um-pic-grating-duty", [
        _ev(0, "measure", "result", 1.0, params={"answer": {"value": 0.4312}}, confidence=0.5)])
    _write_trace(tmp_path / "harness-x" / "um-asic-pad-s1-fake" / "measure", [_ev(0, "measure", "result")])
    rows = {r["run"]: r for r in data.history(tmp_path)}
    assert set(rows) == {done.parent.name, half.parent.name}  # harness cases are not runs
    r = rows[done.parent.name]
    assert (r["challenge"], r["seed"], r["source"], r["mode"]) == ("um-lens-diameter", 2, "fake", "scripted")
    assert r["answer"] == "40.4 µm" and r["confidence"] == 0.7 and r["time_s"] == 3.2
    assert r["error_pct"] == pytest.approx(1.0) and r["pass"] is True and r["status"] == "done"
    h = rows[half.parent.name]
    assert h["answer"] == "0.4312" and h["seed"] is None and h["error_pct"] is None and h["status"] == "incomplete"
    assert data.EXAMPLE not in {x["path"] for x in rows.values()}


def test_app_renders_history_and_run_panel(monkeypatch, tmp_path):
    from streamlit.testing.v1 import AppTest

    from microscopy.dashboard import data as d

    monkeypatch.setattr(d, "list_traces", lambda *a, **k: [EXAMPLE])
    at = AppTest.from_file(str(APP), default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    assert any(b.label == "Run" for b in at.sidebar.button)
    assert at.sidebar.selectbox[0].value == "um-lens-diameter"
    assert {r.label for r in at.sidebar.radio} >= {"Source", "Mode"}
    assert any(m.label == "answer" for m in at.metric)
    at.session_state["view"] = "History"
    at.run()
    assert not at.exception, at.exception


def test_theme_reload_url_keeps_trace_and_view(tmp_path):
    run = _write_trace(tmp_path / "20261217-100000-um-asic-pad", [_ev(0, "align", "probe")])
    key = data.trace_key(run, tmp_path)
    assert key == "20261217-100000-um-asic-pad" and data.trace_key(EXAMPLE, tmp_path) == "example"
    assert data.trace_from_key(key, [EXAMPLE, run], tmp_path) == run
    assert data.trace_from_key("example", [EXAMPLE, run], tmp_path) == EXAMPLE
    assert data.trace_from_key("gone", [run], tmp_path) is None and data.trace_from_key(None, [run], tmp_path) is None
    assert data.theme_query(True, key, "History") == \
        "?embed_options=dark_theme&trace=20261217-100000-um-asic-pad&view=History"
    assert data.theme_query(False) == "?embed_options=light_theme"
