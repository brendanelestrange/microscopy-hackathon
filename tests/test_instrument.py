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
