import itertools
import math

import pytest

from evalforge import metrics as m


def test_binary_and_undefined():
    result = m.classification([1, 1, 1, 0, 0, None], [1, 0, 1, 0, 1, 1])
    assert result == {
        "n": 5,
        "missing": 1,
        "tp": 2,
        "tn": 1,
        "fp": 1,
        "fn": 1,
        "accuracy": 3 / 5,
        "precision": 2 / 3,
        "recall": 2 / 3,
        "specificity": 1 / 2,
        "f1": 2 / 3,
        "balanced_accuracy": (2 / 3 + 1 / 2) / 2,
    }
    assert m.classification([0], [0])["precision"] is None
    assert m.classification([], [])["accuracy"] is None


def test_regression():
    result = m.regression([2, 5, None], [0, 6, 1])
    assert result["n"] == 2 and result["missing"] == 1
    assert result["mae"] == 1.5 and result["mse"] == 2.5
    assert result["prediction_sd"] == 3 and result["rmse"] == math.sqrt(2.5)


def test_probability_bins_and_selective_risk():
    r = m.calibration([0, 1, 1, 0], [0, 0.25, 0.5, 1], bins=2, confidence_threshold=0.8)
    assert r["curve"] == [
        {"bin": 0, "count": 2, "observed": 0.5, "mean_probability": 0.125},
        {"bin": 1, "count": 2, "observed": 0.5, "mean_probability": 0.75},
    ]
    assert r["brier"] == (0.75**2 + 0.5**2 + 1) / 4
    assert r["ece"] == (0.375 + 0.25) / 2
    assert r["coverage"] == r["selective_accuracy"] == 0.5


def test_pass_at_k_against_enumeration():
    for n in range(1, 9):
        for c in range(n + 1):
            for k in range(1, n + 1):
                subsets = list(itertools.combinations(range(n), k))
                observed = sum(any(i < c for i in s) for s in subsets) / len(subsets)
                assert m.pass_at_k(n, c, k) == pytest.approx(observed)
    assert m.pass_at_k(10**18, 10**18 - 1, 1) == 1.0


def test_ranking_and_correlations():
    r = m.ranking(["off", "low", "high"], {"high": 2, "low": 1}, 3)
    assert r["reciprocal_rank"] == 0.5
    assert r["ndcg"] == (1 / math.log2(3) + 1.5) / (3 + 1 / math.log2(3))
    c = m.correlations([1, 3, 2], [2, 1, 3])
    assert c["spearman"] == pytest.approx(-0.5)
    assert c["kendall_tau_b"] == pytest.approx(-1 / 3)
    assert m.correlations([1], [2])["spearman"] is None


def test_pair_agreement_and_alpha():
    a, b = ["A", "A", "B", "C", None], ["A", "B", "A", "C", "A"]
    assert m.agreement(a, b)["percent_agreement"] == 0.5
    assert m.agreement(a, b)["kappa"] == pytest.approx(0.2)
    assert m.agreement(a, b, scale=["A", "B", "C"])["kappa"] == pytest.approx(3 / 7)
    # Two disagreeing ordered pairs on unit 2; pooled A=3,B=3 -> 18/5 expected.
    alpha = m.nominal_alpha([["A", "A"], ["A", "B"], ["B", None, "B"], ["A"]])
    assert alpha == {"units": 3, "skipped_units": 1, "missing": 1, "alpha": pytest.approx(4 / 9)}
    assert m.nominal_alpha([["A", "A"]])["alpha"] is None


@pytest.mark.parametrize(
    "fn,args",
    [
        (m.ratio, (3, 2)),
        (m.pass_at_k, (2, 1, 3)),
        (m.regression, ([float("nan")], [None])),
        (m.regression, ([1.0], [])),
        (m.classification, ([0], [2])),
        (m.calibration, ([0], [-0.1])),
        (m.ranking, (["q", "q"], {"q": 1}, 1)),
        (m.agreement, (["A"], ["B"], ["A"])),
    ],
)
def test_invalid_metric_input(fn, args):
    with pytest.raises(ValueError):
        fn(*args)
