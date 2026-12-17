import numpy as np
import pytest

from microscopy.instrument import Instrument, TouchAlarmRisk


class FakeSession:
    def __init__(self):
        self.ro = {"wdMin": 1e-3, "touchAlarm": False, "probeCurrent": 1e-10, "frameTime": 0.5}

    def readouts(self):
        return dict(self.ro)

    def acquire(self):
        return np.zeros((768, 1024), np.uint16), dict(self.ro)

    def set(self, **values):
        return {"ok": True, "applied": values}

    def submit(self, **answer):
        return {"correct": True}


def test_ledger_tracks_images_and_dose():
    inst = Instrument(FakeSession(), max_rps=1000)
    inst.acquire()
    inst.acquire()
    assert inst.ledger.images == 2
    assert inst.ledger.dose_est_C == pytest.approx(1e-10)


def test_touch_guard_blocks_low_wd():
    inst = Instrument(FakeSession(), max_rps=1000)
    with pytest.raises(TouchAlarmRisk):
        inst.set(wd=1.05e-3)
    inst.set(wd=5e-3)  # comfortably above wdMin
    assert inst.ledger.writes == 1


def test_stage_limits():
    inst = Instrument(FakeSession(), max_rps=1000)
    with pytest.raises(ValueError):
        inst.move_to(1e-3, 0)


def test_touch_alarm_counted_once_per_onset():
    fs = FakeSession()
    inst = Instrument(fs, max_rps=1000)
    fs.ro["touchAlarm"] = True
    inst.readouts()
    inst.readouts()
    assert inst.ledger.touch_alarms == 1


class SimClockSession(FakeSession):
    """Simulated clock: Instrument.acquire skips the /readouts call when it knows the frame time."""

    def __init__(self):
        super().__init__()
        self.clock = {"mode": "simulated", "scale": 1.0}
        self.calls: list[tuple] = []

    def readouts(self):
        self.calls.append(("readouts",))
        return dict(self.ro)

    def wait(self, seconds):
        self.calls.append(("wait", round(seconds, 3)))
        return {"ok": True, "readouts": dict(self.ro)}

    def image(self):
        self.calls.append(("image",))
        return np.zeros((768, 1024), np.uint16)

    def set(self, **values):
        if "res" in values:
            self.ro["frameTime"] = 2.0
        return super().set(**values)


def test_simulated_acquire_reads_frame_time_once():
    s = SimClockSession()
    inst = Instrument(s, max_rps=1000)
    inst.acquire()
    inst.set(focus=0.01)  # cannot change the frame time
    inst.acquire()
    assert s.calls == [("readouts",), ("wait", 0.55), ("image",), ("wait", 0.55), ("image",)]
    assert inst.ledger.requests == 3 and inst.ledger.images == 2


def test_simulated_acquire_rereads_after_scan_change():
    s = SimClockSession()
    inst = Instrument(s, max_rps=1000)
    inst.acquire()
    s.calls.clear()
    inst.set(res="1024x768")  # may change the frame time: forget it
    inst.acquire()
    assert s.calls == [("readouts",), ("wait", 2.05), ("image",)]


def test_simulated_acquire_waits_out_a_longer_frame():
    s = SimClockSession()
    inst = Instrument(s, max_rps=1000)
    inst.acquire()
    s.ro["frameTime"] = 1.5  # changed behind our back (a key we wrongly thought safe)
    s.calls.clear()
    inst.acquire()
    assert s.calls == [("wait", 0.55), ("wait", 1.0), ("image",)]
