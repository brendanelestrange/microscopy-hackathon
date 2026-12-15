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
    assert isinstance(r, Result) and set(r.answer) == keys and r.why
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


def test_invalid_answer_not_submitted(stub_inst, monkeypatch):
    monkeypatch.setattr(measure, "solve", lambda i, b: Result({"value": float("nan")}, 1.0))
    r = orchestrator.run(stub_inst, challenges.briefing("um-mems-gap"), dry_run=False, confirm=lambda b, r: True)
    assert stub_inst.s.submitted == [] and not r.debug["would_submit"]


def test_cli_live_requires_both_flags():
    with pytest.raises(SystemExit):
        cli_main(["--challenge", "um-mems-width", "--live"])
    with pytest.raises(SystemExit):
        cli_main(["--challenge", "um-mems-width", "--i-mean-it"])
