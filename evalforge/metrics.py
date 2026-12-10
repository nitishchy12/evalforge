"""Small evaluation metrics with explicit denominators and undefined results."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterable, Sequence
from numbers import Real
from statistics import fmean, pvariance
from typing import Any

from scipy.stats import kendalltau, spearmanr


def ratio(numerator: int, denominator: int) -> float | None:
    """A count rate, e.g. detected mutations / eligible mutants."""
    if (
        any(type(v) is not int or v < 0 for v in (numerator, denominator))
        or numerator > denominator
    ):
        raise ValueError("expected integer counts 0 <= numerator <= denominator")
    return numerator / denominator if denominator else None


def _number(x: Any) -> float:
    if isinstance(x, bool) or not isinstance(x, Real) or not math.isfinite(x):
        raise ValueError("expected finite real number")
    return float(x)


def _bit(x: Any) -> int:
    if type(x) not in (bool, int) or x not in (0, 1):
        raise ValueError("expected binary label 0 or 1")
    return int(x)


def _probability(x: Any) -> float:
    value = _number(x)
    if not 0 <= value <= 1:
        raise ValueError("probability outside [0,1]")
    return value


def _pairs(truth: Iterable, pred: Iterable, left, right) -> tuple[list, int]:
    complete = []
    missing = 0
    for a, b in zip(truth, pred, strict=True):
        a = None if a is None else left(a)
        b = None if b is None else right(b)
        if a is None or b is None:
            missing += 1
        else:
            complete.append((a, b))
    return complete, missing


def classification(truth: Iterable, prediction: Iterable) -> dict[str, Any]:
    rows, missing = _pairs(truth, prediction, _bit, _bit)
    counts = Counter(rows)
    tp, tn, fp, fn = (counts[x] for x in ((1, 1), (0, 0), (0, 1), (1, 0)))
    recall, specificity = ratio(tp, tp + fn), ratio(tn, tn + fp)
    return {
        "n": len(rows),
        "missing": missing,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "accuracy": ratio(tp + tn, len(rows)),
        "precision": ratio(tp, tp + fp),
        "recall": recall,
        "specificity": specificity,
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "balanced_accuracy": (recall + specificity) / 2
        if recall is not None and specificity is not None
        else None,
    }


def regression(truth: Iterable, prediction: Iterable) -> dict[str, Any]:
    rows, missing = _pairs(truth, prediction, _number, _number)
    errors = [b - a for a, b in rows]
    if errors:
        try:
            mae = fmean(abs(e) for e in errors)
            mse = fmean(e * e for e in errors)
            variance = pvariance(b for _, b in rows)
            if not all(math.isfinite(x) for x in (mae, mse, variance)):
                raise ValueError("metric outside finite float range")
        except OverflowError as exc:
            raise ValueError("metric outside finite float range") from exc
        return {
            "n": len(rows),
            "missing": missing,
            "mae": mae,
            "mse": mse,
            "rmse": math.sqrt(mse),
            "prediction_variance": variance,
            "prediction_sd": math.sqrt(variance),
        }
    return {
        "n": 0,
        "missing": missing,
        "mae": None,
        "mse": None,
        "rmse": None,
        "prediction_variance": None,
        "prediction_sd": None,
    }


def calibration(
    truth: Iterable, probabilities: Iterable, bins: int = 10, confidence_threshold: float = 0.5
) -> dict[str, Any]:
    if type(bins) is not int or not 1 <= bins <= 1000:
        raise ValueError("bins must be 1..1000")
    threshold = _probability(confidence_threshold)
    if threshold < 0.5:
        raise ValueError("class confidence threshold must be >= 0.5")
    rows, missing = _pairs(truth, probabilities, _bit, _probability)
    buckets: list[list[tuple[int, float]]] = [[] for _ in range(bins)]
    retained = correct = 0
    for label, p in rows:
        buckets[min(int(p * bins), bins - 1)].append((label, p))
        if max(p, 1 - p) >= threshold:
            retained += 1
            correct += int((p >= 0.5) == label)
    curve = []
    error = 0.0
    for i, bucket in enumerate(buckets):
        if bucket:
            observed, mean_p = fmean(a for a, _ in bucket), fmean(b for _, b in bucket)
            error += abs(observed - mean_p) * len(bucket)
            curve.append(
                {"bin": i, "count": len(bucket), "observed": observed, "mean_probability": mean_p}
            )
    return {
        "n": len(rows),
        "missing": missing,
        "bins": bins,
        "curve": curve,
        "brier": fmean((p - y) ** 2 for y, p in rows) if rows else None,
        "ece": error / len(rows) if rows else None,
        "retained": retained,
        "coverage": ratio(retained, len(rows)),
        "selective_accuracy": ratio(correct, retained),
    }


def pass_at_k(n: int, correct: int, k: int) -> float:
    """Estimated probability that a uniform k-subset includes a successful sample."""
    if any(type(i) is not int for i in (n, correct, k)) or not (0 <= correct <= n and 1 <= k <= n):
        raise ValueError("require integer 0<=correct<=n and 1<=k<=n")
    if correct == 0:
        return 0.0
    if n - correct < k:
        return 1.0
    # Product symmetry reduces the number of factors for highly unbalanced tasks.
    a, b = sorted((k, correct))

    def log_miss(remaining: int) -> float:
        if 2 * b <= remaining:
            return math.log1p(-b / remaining)
        return math.log(remaining - b) - math.log(remaining)

    return -math.expm1(math.fsum(log_miss(n - i) for i in range(a)))


def ranking(ranked: Sequence[str], relevance: dict[str, int], k: int) -> dict[str, float | None]:
    if type(k) is not int or k < 1 or len(set(ranked)) != len(ranked):
        raise ValueError("k must be positive and document IDs distinct")
    if any(not isinstance(doc, str) or not doc for doc in [*ranked, *relevance]):
        raise ValueError("expected nonempty document IDs")
    if any(type(s) is not int or not 0 <= s <= 30 for s in relevance.values()):
        raise ValueError("relevance grades must be integers 0..30")
    actual = [relevance.get(doc, 0) for doc in ranked[:k]]
    ideal = sorted(relevance.values(), reverse=True)[:k]

    def dcg(scores: list[int]) -> float:
        return math.fsum((2**s - 1) / math.log2(i + 2) for i, s in enumerate(scores))

    best = dcg(ideal)
    return {
        "reciprocal_rank": next((1 / i for i, s in enumerate(actual, 1) if s), 0.0)
        if best
        else None,
        "ndcg": dcg(actual) / best if best else None,
    }


def correlations(x: Iterable, y: Iterable) -> dict[str, Any]:
    rows, missing = _pairs(x, y, _number, _number)
    a, b = [a for a, _ in rows], [b for _, b in rows]
    defined = len(set(a)) >= 2 and len(set(b)) >= 2
    return {
        "n": len(rows),
        "missing": missing,
        "spearman": float(spearmanr(a, b).statistic) if defined else None,
        "kendall_tau_b": float(kendalltau(a, b).statistic) if defined else None,
    }


def _label(x: Any) -> str:
    if not isinstance(x, str) or not x:
        raise ValueError("expected nonempty category name")
    return x


def agreement(
    first: Iterable, second: Iterable, scale: Sequence[str] | None = None
) -> dict[str, Any]:
    rows, missing = _pairs(first, second, _label, _label)
    a, b = Counter(x for x, _ in rows), Counter(y for _, y in rows)
    if scale is not None:
        levels = {_label(s): i for i, s in enumerate(scale)}
        if len(levels) != len(scale) or not (a.keys() | b.keys()) <= levels.keys():
            raise ValueError("scale must contain each observed label exactly once")

    def distance(x: str, y: str) -> int:
        return int(x != y) if scale is None else abs(levels[x] - levels[y])

    seen = sum(distance(x, y) for x, y in rows)
    expected = sum(c * d * distance(x, y) for x, c in a.items() for y, d in b.items())
    return {
        "n": len(rows),
        "missing": missing,
        "percent_agreement": ratio(sum(x == y for x, y in rows), len(rows)),
        "kappa": 1 - len(rows) * seen / expected if expected else None,
    }


def nominal_alpha(units: Iterable[Iterable[str | None]]) -> dict[str, Any]:
    """Coincidence-weighted nominal Krippendorff alpha for arbitrary rater counts."""
    pooled: Counter[str] = Counter()
    observed = 0.0
    eligible = skipped = missing = 0
    for unit in units:
        labels = list(unit)
        missing += labels.count(None)
        counts = Counter(_label(x) for x in labels if x is not None)
        m = counts.total()
        if m < 2:
            skipped += 1
            continue
        eligible += 1
        pooled.update(counts)
        observed += sum(c * (m - c) for c in counts.values()) / (m - 1)
    total = pooled.total()
    expected = sum(c * (total - c) for c in pooled.values()) / (total - 1) if total > 1 else 0
    return {
        "units": eligible,
        "skipped_units": skipped,
        "missing": missing,
        "alpha": 1 - observed / expected if expected else None,
    }
