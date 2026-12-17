"""best_stig on edge-score sweeps recorded live (seed 4, stigY -0.4..0.8 in 0.1 steps). Sandbox autoStig: 0.285."""
import numpy as np
import pytest

from microscopy.measure.stig import best_stig

X = np.round(np.linspace(-0.4, 0.8, 13), 2)
TRUTH = 0.285

# grating coupler, 30 um view: close to focus, one peak
GRATING_30 = [1359, 1849, 3084, 6149, 13809, 28332, 155278, 282133, 100397, 18968, 10511, 4472, 2028]
# pillar lattice: out of focus, the two line foci give two peaks (and a small bump between them at 30 um)
PILLARS_30 = [6179, 10126, 296672, 2172408, 3611632, 1124673, 537979, 808825, 531275, 1582349, 3506075, 1279640,
              107041]
PILLARS_8 = [-181, 263, 618, 34846, 187312, 109078, 7691, 25675, 17965, 142309, 134066, 10535, 1016]


def test_one_peak_is_taken_as_it_is():
    value, det = best_stig(X, GRATING_30)
    assert not det["two"] and value == pytest.approx(TRUTH, abs=0.02)


@pytest.mark.parametrize("scores", [PILLARS_30, PILLARS_8])
def test_two_line_foci_give_their_midpoint(scores):
    value, det = best_stig(X, scores)
    assert det["two"] and value == pytest.approx(TRUTH, abs=0.02)
    hill_climb = X[int(np.argmax(scores))]  # what climbing to the best reading gives: one line focus
    assert abs(hill_climb - TRUTH) > 0.25


def test_noise_bump_is_not_a_second_peak():
    scores = np.array(GRATING_30, dtype=float)
    scores[1] = 0.1 * scores.max()  # small bump far away
    value, det = best_stig(X, scores)
    assert not det["two"] and value == pytest.approx(TRUTH, abs=0.02)
