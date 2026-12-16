"""Column alignment: the maths on its own, then the whole thing on the offline microscope."""

import math

import numpy as np
import pytest

from microscopy import align, config, trace
from microscopy.align.column import parabola_peak_offset, zero_of_distance_meter
from microscopy.instrument.fake import FakeInstrument, FakeTwinError


def test_parabola_finds_the_exact_peak():
    def f(x):
        return -3.0 * (x - 0.4) ** 2

    assert parabola_peak_offset(f(-0.1), f(0.0), f(0.1), 0.1) == pytest.approx(0.4)


def test_parabola_without_a_peak_steps_uphill():
    assert parabola_peak_offset(0.0, 1.0, 2.0, 0.1) == pytest.approx(0.1)
    assert parabola_peak_offset(2.0, 1.0, 0.0, 0.1) == pytest.approx(-0.1)
    assert parabola_peak_offset(1.0, 1.0, 1.0, 0.1) == 0.0


def test_distance_meter_is_solved_for_any_scale():
    target = np.array([0.28, -0.25])
    pts = np.array([[0.0, 0.0], [0.2, 0.0], [-0.2, 0.0], [0.0, 0.2]])
    for scale in (6.0, 35.0):
        values = scale * np.linalg.norm(pts - target, axis=1)
        assert zero_of_distance_meter(pts, values) == pytest.approx(target)


def test_distance_meter_rejects_flat_readings():
    pts = np.array([[0.0, 0.0], [0.2, 0.0], [-0.2, 0.0], [0.0, 0.2]])
    assert zero_of_distance_meter(pts, np.full(4, 5.0)) is None


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
@pytest.mark.parametrize("cid", ["um-asic-pad", "um-mems-width"])
def test_column_is_aligned_from_the_challenge_start(cid, seed):
    inst = FakeInstrument.for_challenge(cid, seed=seed)  # scored-like: the autos are locked
    assert inst.s.transmission() < 0.9
    writes = inst.ledger.writes
    meters = align.align_column(inst)
    err = inst.s.errors()  # hidden truth: the solver never sees this
    assert inst.s.transmission() > 0.95
    assert math.hypot(err["apX"], err["apY"]) < 0.03
    assert math.hypot(err["scX"], err["scY"]) < 0.05
    assert meters["gun_pct"] >= 95
    assert inst.ledger.writes - writes <= 60  # a third of the run's budget
    assert inst.ledger.touch_alarms == 0


def test_already_aligned_column_is_left_alone():
    inst = FakeInstrument.for_challenge("um-asic-pad", seed=2, scored=False)
    before = inst.s.errors()
    align.align_column(inst)
    assert inst.s.errors() == pytest.approx(before)
    assert inst.ledger.writes == 0


def test_missing_meters_change_nothing(stub_inst):
    meters = align.align_column(stub_inst)
    assert meters["gun_pct"] is None
    assert stub_inst.ledger.writes == 0


def break_server(inst, first_bad_write, bad_writes, status=503):
    """Make the fake server refuse `bad_writes` writes in a row, starting at the given one."""
    real, count = inst.s.set, {"n": 0}

    def flaky(**values):
        count["n"] += 1
        if first_bad_write <= count["n"] < first_bad_write + bad_writes:
            raise FakeTwinError(status, "server busy", "busy", retry_after=0.001)
        return real(**values)

    inst.s.set = flaky


@pytest.mark.parametrize("write", [8, 11, 18])  # during the gun, aperture and stigmator-centre search
def test_recovers_from_an_outage(write):
    inst = FakeInstrument.for_challenge("um-asic-pad", seed=2)
    inst.retry_until_s = 0  # client gives up at once, so the error reaches align's own outage recovery
    break_server(inst, write, 5)
    align.align_column(inst)
    err = inst.s.errors()
    assert inst.s.transmission() > 0.95
    assert math.hypot(err["apX"], err["apY"]) < 0.03
    assert math.hypot(err["scX"], err["scY"]) < 0.05


def test_server_that_stays_down_still_raises(monkeypatch):
    monkeypatch.setattr(config, "OUTAGE_PATIENCE_S", 0.05)
    inst = FakeInstrument.for_challenge("um-asic-pad", seed=2)
    inst.retry_until_s = 0  # client gives up at once, so only align's outage patience is tested
    break_server(inst, 8, 10_000)
    with pytest.raises(FakeTwinError):
        align.align_column(inst)


def test_other_errors_are_not_hidden():
    inst = FakeInstrument.for_challenge("um-asic-pad", seed=2)
    break_server(inst, 8, 1, status=409)  # e.g. the run is over: recovering would be wrong
    with pytest.raises(FakeTwinError):
        align.align_column(inst)


def test_every_probe_is_logged():
    inst = FakeInstrument.for_challenge("um-asic-pad", seed=2)
    seen = len(trace.get().events)
    align.align_column(inst)
    probes = [e["params"] for e in trace.get().events[seen:] if e["action"] == "probe"]
    assert {p["meter"] for p in probes} == {"gun_transmission", "wobble_px", "stig_shift_px"}
    assert all(math.isfinite(p["reading"]) for p in probes)
    assert {"gtX", "gtY", "gsX", "gsY"} <= set(probes[0])


def freeze_panel(inst, refresh_on_wait):
    """Panel texts keep their old value until the clock moves, as seen in the real sandbox."""
    raw_readouts, raw_wait = inst.s.readouts, inst.s.wait
    shown = {"panel": raw_readouts()["panel"]}

    def wait(seconds):
        out = raw_wait(seconds)
        if refresh_on_wait:
            shown["panel"] = raw_readouts()["panel"]
        return {**out, "readouts": {**raw_readouts(), **shown}}

    inst.s.readouts = lambda: {**raw_readouts(), **shown}
    inst.s.wait = wait


def test_aligns_when_the_panel_only_refreshes_with_the_clock():
    inst = FakeInstrument.for_challenge("um-asic-pad", seed=2)
    freeze_panel(inst, refresh_on_wait=True)
    align.align_column(inst)
    err = inst.s.errors()
    assert math.hypot(err["apX"], err["apY"]) < 0.03
    assert math.hypot(err["scX"], err["scY"]) < 0.05


def test_gives_up_early_on_a_meter_that_never_moves():
    inst = FakeInstrument.for_challenge("um-asic-pad", seed=2)
    freeze_panel(inst, refresh_on_wait=False)
    before, seen = inst.controls(), len(trace.get().events)
    align.align_column(inst)
    after, events = inst.controls(), trace.get().events[seen:]
    assert [e["params"]["meter"] for e in events if e["action"] == "meter_frozen"] == ["wobble_px", "stig_shift_px"]
    assert all(after[k] == before[k] for k in ("apX", "apY", "scX", "scY"))  # put back where they were
