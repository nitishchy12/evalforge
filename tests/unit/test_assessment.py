import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from app.assessment import (
    Rating,
    Review,
    agreement,
    compare,
    evaluate,
    metrics,
    regression,
    validate_review,
)
from app.benchmark import Criterion, Task


def task(semantic=True, critical=True):
    criteria = [
        Criterion.model_validate(
            {
                "id": "delivery",
                "description": "Give the delivery date.",
                "basis": "Give the delivery date.",
                "kind": "objective",
                "critical": critical,
                "weight": 0.5 if semantic else 1,
                "anchors": {"0": "Wrong date", "1": "Incomplete", "2": "Correct date"},
                "check": {"kind": "exact", "accepted": ["Tuesday"]},
            }
        )
    ]
    if semantic:
        criteria.append(
            Criterion.model_validate(
                {
                    "id": "explain",
                    "description": "Explain why the date shifted.",
                    "basis": "Explain why the date shifted.",
                    "kind": "semantic",
                    "critical": False,
                    "weight": 0.5,
                    "anchors": {
                        "0": "Wrong cause",
                        "1": "Missing causal link",
                        "2": "Reason linked to date",
                    },
                }
            )
        )
    return Task.model_construct(
        id="parcel", category="instruction_following", family="delivery", criteria=criteria
    )


def rating(cid="explain", score=2, quote="storm"):
    return {
        "criterion_id": cid,
        "score": score,
        "quote": quote,
        "rationale": "The text attributes the delay to weather.",
    }


def record(t, side="A", outcome="pass", statuses=None, grades=None):
    gen = {
        "status": statuses or "ok",
        "text": "Tuesday after storm",
        "latency_ms": 7,
        "tokens": {"output": 4},
    }
    checks = [{"criterion_id": "delivery", "status": outcome, "evidence": "Tuesday"}]
    return {
        "side": side,
        "task_id": t.id,
        "family": t.family,
        "category": t.category,
        "generation": gen,
        "checks": checks,
        "evaluation": evaluate(t, gen, checks, grades),
    }


def review(**override):
    return Review.model_validate(
        {
            "preference": "A",
            "uncertain": False,
            "assessments": {
                "A": [rating("delivery"), rating()],
                "B": [rating("delivery"), rating()],
            },
            "rationale": "Both responses mention storms.",
            "improvement": "Explain the date change.",
            **override,
        }
    )


def test_annotations_quote_attribution_and_missing():
    t = task()
    validate_review(t, "storm delayed delivery", "large storm", review())
    with pytest.raises(ValueError, match="verbatim"):
        validate_review(t, "storm", "wind", review())
    validate_review(
        t, "", "", review(uncertain=True, preference="insufficient", assessments={"A": [], "B": []})
    )
    with pytest.raises(ValueError, match="every criterion"):
        validate_review(t, "storm", "storm", review(assessments={"A": [], "B": []}))
    with pytest.raises(ValueError, match="repeated"):
        validate_review(
            t, "storm", "storm", review(assessments={"A": [rating(), rating()], "B": []})
        )
    with pytest.raises(ValidationError):
        review(uncertain=True)
    with pytest.raises(ValidationError):
        Rating.model_validate(rating(score=True))
    with pytest.raises(ValidationError):
        Rating.model_validate(rating(quote="  "))


def test_partial_scoring_and_authority():
    t = task()
    ratings = [rating(score=1), rating("delivery", score=0)]
    res = record(t, grades=ratings)["evaluation"]
    assert res["success"] is False
    assert res["objective_success"] is True
    assert res["score"] == 0.75
    assert res["criteria"][1]["severity"] == "minor"
    fail = record(t, outcome="fail", grades=[rating()])["evaluation"]
    assert fail["critical_failure"] and fail["score"] == 0
    assert fail["criteria"][0]["severity"] == "critical"
    pending = record(t)["evaluation"]
    assert pending["success"] is None and pending["score"] is None and pending["objective_success"]
    assert record(t, outcome="fail")["evaluation"]["success"] is False
    with pytest.raises(ValueError, match="verbatim"):
        record(t, grades=[rating(quote="imaginary")])


def test_error_exclusion_and_comparison_readability():
    t = task(False)
    a = record(t)
    b = record(t, "B", "fail")
    actual = compare(t, a, b)
    assert (
        actual["preference"] == "A"
        and "Tuesday" in actual["rationale"]
        and "date" in actual["improvement"]
    )
    assert compare(t, record(t, outcome="fail"), b)["preference"] == "tie"
    assert compare(t, a, record(t, "B", statuses="invalid"))["preference"] == "insufficient"
    for checks in ([], [{"criterion_id": "oops"}], a["checks"] * 2):
        assert evaluate(t, a["generation"], checks)["status"] == "evaluation_error"
    for state in ("error", "unexpected"):
        assert record(t, outcome=state)["evaluation"]["success"] is None
    with pytest.raises(ValueError):
        compare(t, b, a)
    with pytest.raises(ValueError):
        evaluate(t, {"status": "unknown"}, [])


@given(st.integers(0, 2), st.integers(0, 2), st.booleans(), st.booleans())
def test_ranking_symmetry_range(x, y, ok1, ok2):
    t = task(critical=False)
    a = record(t, "A", "pass" if ok1 else "fail", grades=[rating(score=x)])
    b = record(t, "B", "pass" if ok2 else "fail", grades=[rating(score=y)])
    assert 0 <= a["evaluation"]["score"] <= 1
    outcome = compare(t, a, b)["preference"]
    swapped = compare(t, {**b, "side": "A"}, {**a, "side": "B"})
    assert swapped["preference"] == {"A": "B", "B": "A", "tie": "tie"}[outcome]


def test_metrics_normalize_mixed_denominators():
    t = task(False)
    a = record(t)
    b = record(t, "B", "fail")
    invalid = {**record(t, statuses="invalid"), "task_id": "other"}
    error = {**record(t, "B", statuses="error"), "task_id": "other"}
    out = metrics([a, b, invalid, error], [compare(t, a, b)])
    assert out["sides"]["A"]["success"] == {"count": 1, "denominator": 2, "rate": 0.5}
    assert out["sides"]["B"]["success"]["denominator"] == 1
    assert out["sides"]["B"]["provider_error"]["rate"] == 0.5
    assert out["sides"]["A"]["instruction_success"]["count"] == 1
    assert out["sides"]["A"]["tokens"]["output"]["value"] == 8
    assert out["sides"]["A"]["cost_usd"] == {"value": None, "denominator": 0}
    assert out["paired"]["excluded"] == ["other"]
    assert metrics([], [])["pairwise"]["A"]["rate"] is None
    with pytest.raises(ValueError):
        metrics([a, a], [])
    with pytest.raises(ValueError):
        metrics([], [{"task_id": "x", "preference": "oops"}])


def test_paired_regression_family_clusters_and_exact_discordance():
    def rows(states):
        return [
            {
                "task_id": str(i),
                "family": str(i),
                "category": "logic",
                "evaluation": {"success": val},
            }
            for i, val in enumerate(states)
        ]

    a = rows([True, False, False, None, True, False])
    b = rows([False, True, True, True])
    out = regression(a, b, 17, independent_tasks=True)
    assert out["improved"] == ["1", "2"] and out["regressed"] == ["0"]
    assert out["excluded"] == ["3", "4", "5"] and out["delta"] == pytest.approx(1 / 3)
    assert out["mcnemar_exact_p"] == 1 and out["bootstrap_95"] == [-1, 1]
    assert regression(a, b, 17)["mcnemar_exact_p"] is None
    assert regression(a, b, 17)["bootstrap_95"] == out["bootstrap_95"]
    b[0]["family"] = a[0]["family"] = "1"
    assert regression(a, b, 17, True)["mcnemar_exact_p"] is None
    with pytest.raises(ValueError, match="Duplicate"):
        regression(a + a, b)
    with pytest.raises(ValueError, match="metadata"):
        regression(a, [{**b[0], "family": "xx"}])


def test_kappa_on_common_assignments_with_linear_weights():
    def vote(user, key, p, score):
        return {
            "task_id": key,
            "reviewer": user,
            "preference": p,
            "assessments": {"A": [rating(score=score)], "B": []},
        }

    votes = [
        vote("x", "one", "A", 0),
        vote("x", "two", "B", 2),
        vote("y", "one", "A", 1),
        vote("y", "two", "A", 2),
    ]
    assert "not been established" in agreement(votes[:2])["note"]
    result = agreement(votes)["pairs"][0]
    assert result["preference"]["raw"]["rate"] == 0.5
    assert result["preference"]["kappa"] == 0
    assert result["ordinal_linear"]["kappa"] == pytest.approx(0.5)
    assert agreement([votes[0], votes[2]])["pairs"][0]["preference"]["kappa"] is None
    with pytest.raises(ValueError, match="Duplicate"):
        agreement(votes + votes)
