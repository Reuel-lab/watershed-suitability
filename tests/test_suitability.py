import numpy as np
import pytest

from wsa import config, suitability


def test_ahp_consistent_matrix():
    # A perfectly consistent matrix built from weights 0.5, 0.3, 0.2.
    w = np.array([0.5, 0.3, 0.2])
    matrix = w[:, None] / w[None, :]
    weights, cr = suitability.ahp_weights(matrix)
    assert np.allclose(weights, w)
    assert cr == pytest.approx(0, abs=1e-9)


def test_project_ahp_matrix_is_acceptably_consistent():
    weights, cr = suitability.ahp_weights(config.AHP_MATRIX)
    assert np.isclose(weights.sum(), 1)
    assert cr < 0.10


def test_scoring_curves():
    x = np.array([0.0, 2.0, 7.0, 12.0, 20.0])
    assert np.allclose(suitability.decreasing(x, 2, 12), [1, 1, 0.5, 0, 0])
    t = suitability.trapezoid(np.array([0, 1.5, 3, 10, 25, 60, 80.0]), (1.5, 60), (3, 25))
    assert np.allclose(t, [0, 0, 1, 1, 1, 0, 0])


def test_constraints_zero_out_the_score():
    slope = np.array([[5.0, 20.0], [5.0, 5.0]])
    dist = np.array([[200.0, 200.0], [10.0, 200.0]])
    hand = np.array([[5.0, 5.0], [5.0, 0.5]])
    area = np.ones((2, 2), bool)
    allowed = suitability.constraints(slope, dist, hand, area)
    assert allowed.tolist() == [[True, False], [False, False]]
    scores = suitability.criterion_scores(slope, dist, hand)
    weights, _ = suitability.ahp_weights(config.AHP_MATRIX)
    score = suitability.weighted_overlay(scores, weights, allowed)
    assert score[0, 0] > 0 and (score[~allowed] == 0).all()
    assert 0 <= score.max() <= 1
