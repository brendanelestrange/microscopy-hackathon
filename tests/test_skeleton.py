import math

import pytest

from microscopy import align, challenges, locate, measure, orchestrator
from microscopy.orchestrator.__main__ import main as cli_main
from microscopy.types import Result


def test_snapshot_has_16_measure_challenges():
    ids = challenges.challenge_ids()
    assert len(ids) == 16
    assert {challenges.briefing(c).kind for c in ids} == {"measure"}
    for c in ids:
        s = challenges.spec(c)
        assert s.specimen in challenges.CHALLENGE_SPECIMENS
        assert 0 < s.tolerance < 0.1


@pytest.mark.parametrize("mod,keys", [(align, set()), (locate, {"x", "y"}), (measure, {"value"})])
def test_solvers_return_valid_shape(stub_inst, mod, keys):
    r = mod.solve(stub_inst, challenges.briefing("um-mems-width"))
    # measure may return no answer (confidence 0) when the stub shows nothing to measure; the orchestrator then
    # submits FALLBACK_VALUE (test_failed_measure_still_submits_placeholder)
    empty_ok = mod is measure and r.answer == {} and r.confidence == 0.0
    assert isinstance(r, Result) and (set(r.answer) == keys or empty_ok) and r.why
    assert all(math.isfinite(v) for v in r.answer.values())
    assert 0.0 <= r.confidence <= 1.0


def test_dry_run_never_submits(stub_inst):
    r = orchestrator.run(stub_inst, challenges.briefing("um-asic-pad"))
    assert stub_inst.s.submitted == []
    assert r.debug["would_submit"] and not r.debug["submitted"]
    assert set(r.debug["stages"]) == {"align", "locate", "measure"}


def test_live_needs_confirm(stub_inst):
    b = challenges.briefing("um-asic-pad")
    orchestrator.run(stub_inst, b, dry_run=False, confirm=None)
    orchestrator.run(stub_inst, b, dry_run=False, confirm=lambda b, r: False)
    assert stub_inst.s.submitted == []
    r = orchestrator.run(stub_inst, b, dry_run=False, confirm=lambda b, r: True)
    assert stub_inst.s.submitted == [r.answer] and r.debug["submitted"]


def test_broken_stage_does_not_kill_run(stub_inst, monkeypatch):
    def boom(inst, briefing):
        raise RuntimeError("bad module")

    monkeypatch.setattr(locate, "solve", boom)
    r = orchestrator.run(stub_inst, challenges.briefing("um-mems-gap"))
    assert "raised RuntimeError" in r.debug["stages"]["locate"]["why"]
    assert r.debug["would_submit"]


def test_invalid_answer_not_submitted(stub_inst):
    b = challenges.briefing("um-mems-gap")
    r = orchestrator.finalize(stub_inst, b, Result({"value": float("nan")}, 1.0), dry_run=False,
                              confirm=lambda b, r: True)
    assert stub_inst.s.submitted == [] and not r.debug["would_submit"]


@pytest.mark.parametrize("bad", [lambda i, b: Result({"value": float("nan")}, 1.0),
                                 lambda i, b: 1 / 0])
def test_failed_measure_still_submits_placeholder(stub_inst, monkeypatch, bad):
    monkeypatch.setattr(measure, "solve", bad)
    r = orchestrator.run(stub_inst, challenges.briefing("um-mems-gap"), dry_run=False, confirm=lambda b, r: True)
    assert stub_inst.s.submitted == [{"value": measure.FALLBACK_VALUE}]
    assert r.confidence == 0.0 and r.why.startswith("FALLBACK") and r.debug["fallback"]


def test_near_deadline_skips_locate_but_still_measures(stub_inst, monkeypatch):
    ran = []
    for mod in (align, locate, measure):
        monkeypatch.setattr(mod, "solve", lambda i, b, n=mod.__name__: ran.append(n) or Result(
            {"value": 2e-6} if n.endswith("measure") else {}, 0.5))
    stub_inst.ledger.run = {"time_used": orchestrator.config.SUBMIT_DEADLINE_S - 10}
    r = orchestrator.run(stub_inst, challenges.briefing("um-mems-gap"))
    assert ran == ["microscopy.measure"] and r.answer == {"value": 2e-6}

    stub_inst.ledger.run = {"time_used": orchestrator.config.SUBMIT_DEADLINE_S + 1}
    ran.clear()
    r = orchestrator.run(stub_inst, challenges.briefing("um-mems-gap"))
    assert ran == [] and r.why.startswith("FALLBACK")


def test_cli_live_requires_both_flags():
    with pytest.raises(SystemExit):
        cli_main(["--challenge", "um-mems-width", "--live"])
    with pytest.raises(SystemExit):
        cli_main(["--challenge", "um-mems-width", "--i-mean-it"])
