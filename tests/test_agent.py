"""Claude agent loop, offline (ScriptedLLM / ReplayLLM). Real-API tests are marked `llm`."""

import json
import os

import pytest

from microscopy import challenges, trace
from microscopy.instrument.fake import FakeInstrument
from microscopy.orchestrator.agent import TOOLS, run_agent
from microscopy.orchestrator.llm import RecordingLLM, ReplayLLM, ScriptedLLM, demo_script

CID = "um-asic-pad"


def go(turns, **kw):
    inst = FakeInstrument.for_challenge(CID, seed=1)
    llm = ScriptedLLM(turns)
    tr = trace.MemoryTracer()
    prev = trace.set_current(tr)
    try:
        res = run_agent(inst, challenges.briefing(CID), llm=llm, **kw)
    finally:
        trace.set_current(prev)
    return res, llm, tr.events, inst


def test_demo_script_end_to_end_never_submits():
    res, _llm, events, _inst = go(demo_script(CID))
    assert res.debug["agent_stop"] == "proposed" and not res.debug["fallback"]
    assert res.debug["would_submit"] and not res.debug["submitted"]
    acts = [e["action"] for e in events if e["module"] in ("agent", "human")]
    assert "tool_call" in acts and "approval_request" in acts and "approval" in acts


def test_tool_results_go_back_in_one_user_message_with_matching_ids():
    _, llm, _, _ = go([[("get_state", {}), ("acquire_view", {})], ("text", "ok")])
    msgs = llm.requests[1]["messages"]
    assistant, user = msgs[-2], msgs[-1]
    ids = [b["id"] for b in assistant["content"] if b["type"] == "tool_use"]
    assert [b["tool_use_id"] for b in user["content"]] == ids
    img = user["content"][1]["content"]
    assert any(b["type"] == "image" for b in img)


def test_claude_cannot_invent_the_number(monkeypatch):
    from microscopy import measure

    monkeypatch.setattr(measure, "measure_feature", lambda *a, **k: _fake_measurement(True))
    turns = [("measure_feature", {}), ("propose_submit", {"value": 123.0, "confidence": 0.99, "why": "guess"})]
    res, llm, _, _ = go(turns)
    last_results = llm.requests[2]["messages"][-1]["content"]
    assert last_results[0]["is_error"] and "not within 10 %" in last_results[0]["content"]
    assert res.debug["fallback"]  # never got a valid proposal -> fallback


def test_fallback_reuses_last_tool_measurement(monkeypatch):
    from microscopy import measure

    calls = []
    monkeypatch.setattr(measure, "solve", lambda *a: calls.append(1))
    monkeypatch.setattr(measure, "measure_feature", lambda *a, **k: _fake_measurement(True))
    res, *_ = go([("measure_feature", {}), ("refusal", None)])
    assert res.debug["fallback"] and "last tool measurement" in res.why
    assert calls == [] and res.debug["would_submit"]


def test_tool_errors_are_returned_not_raised():
    _, llm, _, _ = go([("set_controls", {"values": {"seed": 3}}), ("text", "ok")])
    r = llm.requests[1]["messages"][-1]["content"][0]
    assert r["is_error"] and "not allowed" in r["content"]


def test_refusal_and_llm_errors_fall_back_to_scripted():
    res, *_ = go([("refusal", None)])
    assert res.debug["agent_stop"] == "refusal" and res.debug["fallback"] and res.debug["would_submit"]

    class Boom:
        def create(self, **kw):
            raise ConnectionError("api down")

    inst = FakeInstrument.for_challenge(CID, seed=1)
    res = run_agent(inst, challenges.briefing(CID), llm=Boom())
    assert res.debug["agent_stop"] == "llm_error" and res.debug["would_submit"]


def test_human_rejection_zeroes_confidence():
    res, *_ = go(demo_script(CID), approve=lambda p: False)
    assert res.confidence == 0.0 and "human rejected" in res.why


def test_live_submit_needs_confirm():
    calls = []
    res, *_ = go(demo_script(CID), dry_run=False, confirm=lambda b, r: calls.append(1) or False)
    assert calls == [1] and not res.debug["submitted"]


def test_tool_schemas_are_valid():
    names = [t["name"] for t in TOOLS]
    assert len(names) == len(set(names)) and "propose_submit" in names
    for t in TOOLS:
        assert t["input_schema"]["type"] == "object" and t["description"]


def test_cassette_roundtrip(tmp_path):
    path = tmp_path / "c.json"
    inst = FakeInstrument.for_challenge(CID, seed=1)
    run_agent(inst, challenges.briefing(CID), llm=RecordingLLM(ScriptedLLM(demo_script(CID)), path))
    n = len(json.loads(path.read_text()))
    inst = FakeInstrument.for_challenge(CID, seed=1)
    res = run_agent(inst, challenges.briefing(CID), llm=ReplayLLM(path))
    assert n >= 7 and res.debug["agent_stop"] == "proposed"


@pytest.mark.llm
def test_real_claude_runs_on_fake():
    """Costs a few cents. Run: uv run pytest -m llm  (needs ANTHROPIC_API_KEY or `ant auth login`)."""
    if not os.environ.get("ANTHROPIC_API_KEY") and not os.path.exists(os.path.expanduser("~/.config/anthropic")):
        pytest.skip("no Anthropic credentials")
    inst = FakeInstrument.for_challenge(CID, seed=1)
    res = run_agent(inst, challenges.briefing(CID))
    assert res.debug["would_submit"] and res.debug["turns"] >= 1


def _fake_measurement(good: bool):
    from microscopy.measure.generic import Measurement

    return Measurement(value=4.13e-7, value_px=3.0, n_samples=12, spread=1.6, method="otsu-runs",
                       details={"good": good})


def test_good_false_measurement_is_never_submitted(monkeypatch):
    """Live um-asic-pad: a good=false streak width (4.13e-7 m) was submitted through fallback 1."""
    from microscopy import measure
    from microscopy.types import Result

    monkeypatch.setattr(measure, "measure_feature", lambda *a, **k: _fake_measurement(False))
    monkeypatch.setattr(measure, "solve", lambda *a: Result({"value": 6.0e-5}, 0.5, "solver"))
    turns = [("measure_feature", {}), ("propose_submit", {"value": None, "confidence": 0.5, "why": "x"}),
             ("refusal", None)]
    res, llm, _, _ = go(turns)
    first = llm.requests[1]["messages"][-1]["content"][0]["content"]
    assert '"accepted": false' in first
    rejected = llm.requests[2]["messages"][-1]["content"][0]
    assert rejected["is_error"] and "no accepted measurement" in rejected["content"]
    assert res.answer["value"] == 6.0e-5 and "scripted measure" in res.why


def test_good_true_measurement_is_accepted(monkeypatch):
    from microscopy import measure

    monkeypatch.setattr(measure, "measure_feature", lambda *a, **k: _fake_measurement(True))
    res, *_ = go([("measure_feature", {}), ("propose_submit", {"value": None, "confidence": 0.7, "why": "x"})])
    assert res.answer["value"] == 4.13e-7 and not res.debug["fallback"]


def test_budget_warning_before_turns_run_out(monkeypatch):
    from microscopy import config

    monkeypatch.setattr(config, "LLM_MAX_TURNS", 8)
    _res, llm, events, _ = go([("get_state", {})] * 8)
    assert any(e["action"] == "budget_warning" for e in events)
    texts = [b.get("text", "") for r in llm.requests for b in (r["messages"][-1]["content"]
             if isinstance(r["messages"][-1]["content"], list) else [])]
    assert any("Budget nearly spent" in t for t in texts)


def test_heavy_tool_refused_when_actions_would_run_out():
    """Live um-lens-period: a refocus (39-64 actions) ran past the 180-action budget and the run ended unsubmitted."""
    from microscopy.orchestrator import agent

    inst = FakeInstrument.for_challenge(CID, seed=1)
    tools = agent.Tools(inst, challenges.briefing(CID), None)
    inst.ledger.writes = agent.WRITE_BUDGET - 50
    with pytest.raises(ValueError, match="call propose_submit now"):
        tools.call("refocus", {})
    assert tools.call("get_state", {})  # cheap tools still work
