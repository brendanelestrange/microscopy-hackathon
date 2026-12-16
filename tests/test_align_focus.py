"""Autofocus: the score on real sandbox images, then the search on the offline microscope."""

import numpy as np
import pytest
from PIL import Image

from microscopy import align, config
from microscopy.align.focus import edge_score
from microscopy.imaging import sharpness
from microscopy.instrument.fake import FakeInstrument

PAD = "um-asic-pad"


def live(name: str) -> np.ndarray:
    """Crop of a real sandbox frame (ASIC seed 2, 2026-12-15)."""
    return np.asarray(Image.open(config.ROOT / "tests" / "data" / f"live_asic2_{name}.png"))


def test_score_ranks_real_images_correctly():
    sharp, blurred, empty = (edge_score(live(n)) for n in ("pad_sharp", "pad_blurred", "empty"))
    assert sharp[0] > 10 * blurred[0] > 0
    assert sharp[1] > config.FOCUS_MIN_SIGNIFICANCE
    assert empty[1] < config.FOCUS_MIN_SIGNIFICANCE  # noise and charging streaks, no specimen detail
    # The old metric got this backwards, which is why focus went the wrong way live.
    assert sharpness(live("empty")) > sharpness(live("pad_sharp"))


def on_pad(seed: int) -> FakeInstrument:
    inst = FakeInstrument.for_challenge(PAD, seed=seed, scored=False)
    t = inst.scene.targets[PAD]
    inst.set(stageX=t["x"], stageY=t["y"], mag=0.127 / config.FOCUS_FOV_M, srot=0.0, rot=0.0, tilt=0.0)
    return inst


@pytest.mark.parametrize("start_error_m", [-9e-4, -5e-4, 0.0, 3.3e-4, 9e-4])
def test_finds_focus_from_either_side(start_error_m):
    inst = on_pad(seed=2)
    inst.set(focus=inst.s.focus_true() + start_error_m)
    writes = inst.ledger.writes
    assert align.autofocus(inst) > 0
    assert abs(inst.s.errors()["focus"]) < 5e-5
    assert inst.ledger.writes - writes <= 12


def test_empty_view_leaves_focus_alone():
    inst = on_pad(seed=2)
    inst.scene.layers = []  # nothing but background and noise
    inst.set(focus=0.0107)
    assert align.autofocus(inst) == 0.0
    assert inst.controls()["focus"] == pytest.approx(0.0107)


def test_one_round_spoiled_by_charging_does_not_lose_the_peak():
    """Real readings from photonic seed 2: the middle three came after surface charge had changed the image."""
    from microscopy.align.focus import _peak

    focus_um = [9510.8, 10010.8, 10510.8, 11010.8, 11510.8, 11096.6, 11221.6, 11346.6]
    scores = [1240, 5036, 13717, 84036, 41444, 24650, 37755, 59018]
    assert abs(_peak([f * 1e-6 for f in focus_um], scores) * 1e6 - 10913) < 60  # 10913: the sandbox autofocus


def test_autostig_recovers_diagonal_astigmatism():
    from microscopy.align import autostig
    from microscopy.harness import truth
    from microscopy.instrument.fake import FakeInstrument

    cid = "um-mems-width"
    inst = FakeInstrument.for_challenge(cid, seed=2)
    truth.make_aligned(inst)
    truth.go_to_target(inst, cid)
    inst.set(mag=0.127 / 30e-6)
    true = inst.controls()["stigY"]
    inst.set(stigY=true + 0.3)
    assert autostig(inst) == pytest.approx(true, abs=0.05)
