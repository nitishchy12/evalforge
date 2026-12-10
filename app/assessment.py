"""Task-local judgments, paired comparisons and descriptive experiment statistics."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Sequence
from itertools import combinations
from typing import TYPE_CHECKING, Annotated, Any, Literal

import numpy as np
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)
from scipy.stats import binomtest

if TYPE_CHECKING:
    from app.benchmark import Task


Record = dict[str, Any]
Preference = Literal["A", "B", "tie", "insufficient"]
Prose = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Rating(_Strict):
    criterion_id: Prose
    score: int = Field(ge=0, le=2)
    quote: str = Field(min_length=1, max_length=4000)
    rationale: Prose

    @field_validator("quote")
    @classmethod
    def nonblank(cls, quote: str) -> str:
        if not quote.strip():
            raise ValueError("Evidence must contain visible response text")
        return quote


class Assessments(_Strict):
    A: list[Rating] = Field(max_length=100)
    B: list[Rating] = Field(max_length=100)


class Review(_Strict):
    assessments: Assessments
    preference: Preference
    uncertain: bool
    rationale: Prose
    improvement: Prose

    @model_validator(mode="after")
    def explicit_abstention(self) -> Review:
        if self.uncertain != (self.preference == "insufficient"):
            raise ValueError("Use insufficient for an uncertain comparison")
        return self


def _validate_ratings(task: Task, text: str, ratings: list[Rating], complete: bool) -> None:
    expected = {criterion.id for criterion in task.criteria}
    seen: set[str] = set()
    for item in ratings:
        if item.criterion_id not in expected or item.criterion_id in seen:
            raise ValueError("Criterion is unknown or repeated")
        if item.quote not in text:
            raise ValueError("Evidence must occur verbatim in the displayed response")
        seen.add(item.criterion_id)
    if complete and seen != expected:
        raise ValueError("Both responses need a rating for every criterion")


def validate_review(task: Task, text_a: str, text_b: str, review: Review) -> None:
    """Check quote attribution before resolving anonymous labels to stored responses."""
    _validate_ratings(task, text_a, review.assessments.A, not review.uncertain)
    _validate_ratings(task, text_b, review.assessments.B, not review.uncertain)


def evaluate(
    task: Task,
    generation: Record,
    checks: list[Record],
    ratings: Sequence[Rating | Record] | None = None,
) -> Record:
    """Score each criterion once. Human or judge ratings may resolve semantic criteria."""
    status = generation["status"]
    base: Record = {
        "success": None,
        "critical_failure": None,
        "score": None,
        "objective_success": None,
        "status": "provider_error",
        "criteria": [],
    }
    if status == "error":
        return base
    if status == "invalid":
        return {**base, "success": False, "status": "invalid"}
    if status != "ok":
        raise ValueError("Unknown generation status")
    objective = {c.id for c in task.criteria if c.kind == "objective"}
    by_id = {c["criterion_id"]: c for c in checks}
    if len(by_id) != len(checks) or set(by_id) != objective:
        return {
            **base,
            "status": "evaluation_error",
            "detail": "Objective check IDs do not match rubric",
        }
    parsed = [Rating.model_validate(r) for r in ratings or []]
    _validate_ratings(task, generation["text"], parsed, False)
    annotations = {r.criterion_id: r for r in parsed}
    results = []
    weighted = 0.0
    weights = 0.0
    for criterion in task.criteria:
        score: int | None = None
        evidence = ""
        if criterion.kind == "objective":
            check = by_id[criterion.id]
            outcome = check["status"]
            if outcome not in ("pass", "fail", "error"):
                return {**base, "status": "evaluation_error", "detail": "Unknown verifier status"}
            score = {"pass": 2, "fail": 0}.get(outcome)
            evidence = check["evidence"]
        elif rating := annotations.get(criterion.id):
            score = rating.score
            evidence = rating.quote
            outcome = ("fail", "partial", "pass")[score]
        else:
            outcome = "pending"
        results.append(
            {
                "criterion_id": criterion.id,
                "kind": criterion.kind,
                "status": outcome,
                "score": score,
                "critical": criterion.critical,
                "severity": ("critical" if criterion.critical else "major")
                if outcome == "fail"
                else ("minor" if outcome == "partial" else None),
                "expected": criterion.description,
                "evidence": evidence,
            }
        )
        if score is not None:
            weighted += criterion.weight * score / 2
        weights += criterion.weight
    objective_states = [r["status"] for r in results if r["kind"] == "objective"]
    base["criteria"] = results
    has_error = "error" in objective_states
    if objective_states and not has_error:
        base["objective_success"] = all(s == "pass" for s in objective_states)
    if has_error:
        return {**base, "status": "evaluation_error"}
    failed = any(r["status"] in ("partial", "fail") for r in results)
    pending = any(r["status"] == "pending" for r in results)
    critical_fail = any(r["critical"] and r["status"] == "fail" for r in results)
    pending_critical = any(r["critical"] and r["status"] == "pending" for r in results)
    base["critical_failure"] = True if critical_fail else (None if pending_critical else False)
    base["success"] = False if failed else (None if pending else True)
    base["score"] = 0.0 if critical_fail else (None if pending else weighted / weights)
    base["status"] = "pending_review" if pending else "evaluated"
    return base


def compare(task: Task, row_a: Record, row_b: Record) -> Record:
    """Apply critical gates before comparing within-task rubric scores."""
    for side, row in (("A", row_a), ("B", row_b)):
        if row["task_id"] != task.id or row["side"] != side:
            raise ValueError("Comparison requires ordered responses to the same task")
    a, b = (row["evaluation"] for row in (row_a, row_b))
    details = []
    priority = ""
    difference = next(
        (
            x["criterion_id"]
            for x, y in zip(a["criteria"], b["criteria"], strict=False)
            if x["status"] != y["status"]
        ),
        None,
    )
    for side, row in (("A", row_a), ("B", row_b)):
        ev = row["evaluation"]
        example = next((x for x in ev["criteria"] if x["criterion_id"] == difference), None)
        if not example:
            example = next((x for x in ev["criteria"] if x["status"] in ("fail", "partial")), None)
        if example is None and ev["criteria"]:
            example = ev["criteria"][0]
        if example:
            details.append(
                f"{side} {example['criterion_id']} = {example['status']} ({example['evidence']})."
            )
            raw = row["generation"].get("text", "")
            if raw and example["evidence"] not in raw:
                details.append(f"{side} response excerpt: {raw[:120]!r}.")
            if example["status"] in ("fail", "partial"):
                priority = example["expected"]
        else:
            details.append(f"{side} has status {ev['status']}.")
    pref: Preference
    if any(ev["status"] != "evaluated" for ev in (a, b)):
        pref = "insufficient"
        basis = "Both responses need complete, valid assessments for ranking."
        improvement = (
            "Inspect the recorded status and complete the missing assessment or generation."
        )
    elif a["critical_failure"] != b["critical_failure"]:
        pref = "B" if a["critical_failure"] else "A"
        basis = "One response violated a critical requirement."
        improvement = next(
            x["expected"]
            for x in (a if a["critical_failure"] else b)["criteria"]
            if x["critical"] and x["status"] == "fail"
        )
    elif a["critical_failure"]:
        pref = "tie"
        basis = "Both responses violated a critical requirement and received the same capped score."
        improvement = next(
            x["expected"] for x in a["criteria"] if x["critical"] and x["status"] == "fail"
        )
    elif abs(a["score"] - b["score"]) <= 1e-12:
        pref = "tie"
        basis = "The completed rubric scores are equal."
        improvement = (
            priority
            or f"Keep the next response aligned with this requirement: {task.criteria[0].description}"
        )
    else:
        pref = "A" if a["score"] > b["score"] else "B"
        basis = f"Weighted fulfillment of the task rubric was {a['score']:.3f} for A and {b['score']:.3f} for B."
        loser = b if pref == "A" else a
        improvement = next(x["expected"] for x in loser["criteria"] if x["status"] != "pass")
    return {
        "task_id": task.id,
        "preference": pref,
        "rationale": " ".join([f"Decision {pref}.", *details, basis]),
        "improvement": improvement,
    }


def _rate(count: int, denominator: int) -> Record:
    return {
        "count": count,
        "denominator": denominator,
        "rate": count / denominator if denominator else None,
    }


def _observed(values: list[bool | None]) -> Record:
    return _rate(sum(v is True for v in values), sum(v is not None for v in values))


def _quantity(values: list[float], mean: bool = False) -> Record:
    value = sum(values) / len(values) if mean and values else sum(values)
    return {"value": value if values else None, "denominator": len(values)}


def _side_metrics(rows: list[Record]) -> Record:
    n = len(rows)
    generations = [r["generation"] for r in rows]
    evaluations = [r["evaluation"] for r in rows]
    category: dict[str, list[bool | None]] = defaultdict(list)
    criteria: dict[str, list[bool | None]] = defaultdict(list)
    for row in rows:
        ev = row["evaluation"]
        category[row["category"]].append(ev["success"])
        for item in ev["criteria"]:
            outcome = item["status"]
            criteria[f"{row['task_id']}/{item['criterion_id']}"].append(
                outcome == "pass" if outcome in ("pass", "fail", "partial") else None
            )
    latency = [g["latency_ms"] for g in generations if g.get("latency_ms") is not None]
    token_keys = sorted({k for g in generations for k in (g.get("tokens") or {})})
    return {
        "attempts": n,
        "success": _observed([ev["success"] for ev in evaluations]),
        "objective_success": _observed([ev["objective_success"] for ev in evaluations]),
        "critical_failure": _observed([ev["critical_failure"] for ev in evaluations]),
        "category": {k: _observed(v) for k, v in category.items()},
        "criterion": {k: _observed(v) for k, v in criteria.items()},
        "instruction_success": _observed(
            [
                r["evaluation"]["success"]
                for r in rows
                if r["category"].lower().replace(" ", "_") == "instruction_following"
            ]
        ),
        "invalid_response": _rate(sum(g["status"] == "invalid" for g in generations), n),
        "provider_error": _rate(sum(g["status"] == "error" for g in generations), n),
        "evaluation_error": _rate(sum(ev["status"] == "evaluation_error" for ev in evaluations), n),
        "pending_review": _rate(sum(ev["status"] == "pending_review" for ev in evaluations), n),
        "mean_latency_ms": _quantity(latency, mean=True),
        "tokens": {
            k: _quantity(
                [g["tokens"][k] for g in generations if (g.get("tokens") or {}).get(k) is not None]
            )
            for k in token_keys
        },
        "cost_usd": _quantity(
            [g["cost_usd"] for g in generations if g.get("cost_usd") is not None]
        ),
    }


def metrics(rows: list[Record], pairs: list[Record], seed: int = 0) -> Record:
    keys = {(r["side"], r["task_id"]) for r in rows}
    if len(keys) != len(rows) or any(side not in ("A", "B") for side, _ in keys):
        raise ValueError("A task may be observed at most once per side")
    counts = Counter(p["preference"] for p in pairs)
    if counts.keys() - {"A", "B", "tie", "insufficient"} or len(
        {p["task_id"] for p in pairs}
    ) != len(pairs):
        raise ValueError("Invalid or duplicate paired comparison")
    sides = {s: _side_metrics([r for r in rows if r["side"] == s]) for s in ("A", "B")}
    return {
        "sides": sides,
        "pairwise": {p: _rate(counts[p], len(pairs)) for p in ("A", "B", "tie", "insufficient")},
        "paired": regression(
            [r for r in rows if r["side"] == "A"], [r for r in rows if r["side"] == "B"], seed
        ),
    }


def regression(
    baseline_rows: list[Record],
    candidate_rows: list[Record],
    seed: int = 0,
    independent_tasks: bool = False,
) -> Record:
    """Compare a single configuration on each side, joined by task ID."""
    left, right = ({r["task_id"]: r for r in rows} for rows in (baseline_rows, candidate_rows))
    if len(left) != len(baseline_rows) or len(right) != len(candidate_rows):
        raise ValueError("Duplicate task IDs within a configuration")
    improved: list[str] = []
    regressed: list[str] = []
    unchanged: list[str] = []
    excluded: list[str] = []
    family_deltas: dict[str, list[int]] = defaultdict(list)
    for tid in sorted(left.keys() | right.keys()):
        if tid not in left or tid not in right:
            excluded.append(tid)
            continue
        if (left[tid]["family"], left[tid]["category"]) != (
            right[tid]["family"],
            right[tid]["category"],
        ):
            raise ValueError("Task metadata changed between configurations")
        a, b = left[tid]["evaluation"]["success"], right[tid]["evaluation"]["success"]
        if a is None or b is None:
            excluded.append(tid)
            continue
        delta = int(b) - int(a)
        family_deltas[left[tid]["family"]].append(delta)
        (improved if delta > 0 else regressed if delta < 0 else unchanged).append(tid)
    n = len(improved) + len(regressed) + len(unchanged)
    clusters = list(family_deltas.values())
    interval = None
    if len(clusters) >= 2:
        rng = np.random.default_rng(seed)
        draw = rng.integers(len(clusters), size=(2000, len(clusters)))
        sums = np.array([sum(c) for c in clusters])
        sizes = np.array([len(c) for c in clusters])
        estimates = sums[draw].sum(axis=1) / sizes[draw].sum(axis=1)
        interval = np.quantile(estimates, [0.025, 0.975]).tolist()
    discordant = len(improved) + len(regressed)
    p = None
    if independent_tasks and len(clusters) == n and discordant:
        p = float(binomtest(len(improved), discordant, 0.5).pvalue)
    return {
        "improved": improved,
        "regressed": regressed,
        "unchanged": unchanged,
        "excluded": excluded,
        "denominator": n,
        "families": len(clusters),
        "delta": (len(improved) - len(regressed)) / n if n else None,
        "bootstrap_95": interval,
        "bootstrap_unit": "task family",
        "bootstrap_samples": 2000 if interval else 0,
        "seed": seed,
        "mcnemar_exact_p": p,
        "discordant_pairs": discordant,
        "independent_tasks": independent_tasks,
    }


def _kappa(xs: list[Any], ys: list[Any], ordinal: bool = False) -> Record:
    """Compute pair-specific agreement; zero expected disagreement is undefined."""
    n = len(xs)
    x, y = Counter(xs), Counter(ys)

    def distance(a: Any, b: Any) -> float:
        return abs(a - b) / 2 if ordinal else float(a != b)

    observed = sum(distance(a, b) for a, b in zip(xs, ys, strict=True))
    expected = sum(nx * ny * distance(a, b) for a, nx in x.items() for b, ny in y.items())
    return {
        "denominator": n,
        "raw": _rate(sum(a == b for a, b in zip(xs, ys, strict=True)), n),
        "kappa": (1 - n * observed / expected) if n >= 2 and expected > 0 else None,
    }


def agreement(reviews: list[Record]) -> Record:
    """Pair human reviewers on canonical response IDs within one experiment."""
    reviewers: dict[str, dict[str, Record]] = defaultdict(dict)
    for r in reviews:
        reviewer, task = r["reviewer"], r["task_id"]
        if task in reviewers[reviewer]:
            raise ValueError("Duplicate reviewer/task submission")
        reviewers[reviewer][task] = r
    summaries: list[Record] = []
    for u, v in combinations(sorted(reviewers), 2):
        shared = sorted(reviewers[u].keys() & reviewers[v].keys())
        xs, ys = [], []
        ordinal_x, ordinal_y = [], []
        for task in shared:
            first, second = reviewers[u][task], reviewers[v][task]
            xs.append(first["preference"])
            ys.append(second["preference"])
            for side in ("A", "B"):
                a, b = (
                    {x["criterion_id"]: x["score"] for x in r.get("assessments", {}).get(side, [])}
                    for r in (first, second)
                )
                for cid in sorted(a.keys() & b.keys()):
                    ordinal_x.append(a[cid])
                    ordinal_y.append(b[cid])
        summaries.append(
            {
                "reviewers": [u, v],
                "preference": _kappa(xs, ys),
                "ordinal_linear": _kappa(ordinal_x, ordinal_y, ordinal=True),
            }
        )
    return {
        "reviewers": len(reviewers),
        "pairs": summaries,
        "note": "Pairwise agreement on shared assignments."
        if any(s["preference"]["denominator"] >= 2 for s in summaries)
        else "Inter-rater reliability has not been established.",
    }
