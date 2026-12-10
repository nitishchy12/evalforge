"""Deterministic checks for the documented answer languages. No generated code runs."""

from __future__ import annotations

import json
import operator
from collections.abc import Callable, Iterable
from decimal import Decimal, InvalidOperation
from typing import Any

from .benchmark import (
    Check,
    Content,
    CreditText,
    Criterion,
    Numeric,
    ObjectShape,
    Structured,
    Task,
    WordCount,
)
from .numbers import NumericLimit, rational

VERSION = "1.0.0"
MAX_RESPONSE_CHARS = 100_000
_MAX_JSON_DEPTH = 80


class InvalidAnswer(ValueError):
    """A response violates a declared input grammar."""


class CheckLimit(Exception):
    """The verifier reached a protection limit. Leave this observation ungraded."""


def normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise InvalidAnswer("JSON object contains duplicate field names")
    return obj


def _bad_constant(_: str) -> Any:
    raise InvalidAnswer("nonfinite JSON number")


def _decimal(raw: str) -> Decimal:
    if len(raw) > 900:
        raise CheckLimit("numeric literal exceeds the JSON verifier limit")
    try:
        result = Decimal(raw)
    except InvalidOperation as exc:
        raise CheckLimit("JSON number outside supported range") from exc
    if abs(result.adjusted()) > 900:
        raise CheckLimit("numeric exponent exceeds the JSON verifier limit")
    return result


def _json(text: str) -> Any:
    try:
        value = json.loads(
            text,
            parse_float=_decimal,
            parse_int=_decimal,
            object_pairs_hook=_unique_object,
            parse_constant=_bad_constant,
        )
    except json.JSONDecodeError as exc:
        raise InvalidAnswer(f"invalid JSON at character {exc.pos}") from exc
    except RecursionError as exc:
        raise CheckLimit("JSON nesting exceeded decoder limit") from exc
    stack = [(value, 1)]
    while stack:
        item, depth = stack.pop()
        if depth > _MAX_JSON_DEPTH:
            raise CheckLimit("JSON nesting exceeded verifier limit")
        if isinstance(item, dict):
            stack.extend((child, depth + 1) for child in item.values())
        elif isinstance(item, list):
            stack.extend((child, depth + 1) for child in item)
    return value


def _json_equal(actual: Any, expected: Any) -> bool:
    # bool is an int subclass in Python, but JSON true and 1 are distinct values.
    if type(actual) is not type(expected):
        return False
    if isinstance(actual, list):
        return len(actual) == len(expected) and all(
            _json_equal(a, b) for a, b in zip(actual, expected, strict=True)
        )
    if isinstance(actual, dict):
        return actual.keys() == expected.keys() and all(
            _json_equal(v, expected[k]) for k, v in actual.items()
        )
    return bool(actual == expected)


def _matches_type(value: Any, kind: str) -> bool:
    if kind == "integer":
        return isinstance(value, Decimal) and value == value.to_integral_value()
    kinds: dict[str, type] = {
        "boolean": bool,
        "number": Decimal,
        "string": str,
        "object": dict,
        "array": list,
        "null": type(None),
    }
    return isinstance(value, kinds[kind])


_OPS: dict[str, Callable[[int, int], int]] = {
    "add": operator.add,
    "sub": operator.sub,
    "min": min,
    "max": max,
}


def _program(expr: Any, cases: dict[int, int]) -> tuple[bool, str]:
    nodes = 0

    def compile_node(node: Any, depth: int) -> Callable[[int], int]:
        nonlocal nodes
        nodes += 1
        if nodes > 30 or depth > 8:
            raise InvalidAnswer("expression exceeds the stated size or depth")
        if node == "x":
            return lambda x: x
        if isinstance(node, Decimal) and node == node.to_integral_value() and -16 <= node <= 16:
            n = int(node)
            return lambda _: n
        if (
            not isinstance(node, list)
            or len(node) != 3
            or not isinstance(node[0], str)
            or node[0] not in _OPS
        ):
            raise InvalidAnswer("expected x, an allowed integer or a binary operation")
        op = _OPS[node[0]]
        left, right = compile_node(node[1], depth + 1), compile_node(node[2], depth + 1)
        return lambda x: op(left(x), right(x))

    run = compile_node(expr, 1)
    for x, expected in cases.items():
        actual = run(x)
        if actual != expected:
            return False, f"x={x} yields {actual}, expected {expected}"
    return True, f"all {len(cases)} input/output pairs match"


def _evaluate(check: Check, text: str) -> tuple[bool, str]:
    if isinstance(check, CreditText):
        if check.kind == "exact":
            return text in check.accepted, "compared full text including whitespace"
        return normalize(text) in {
            normalize(t) for t in check.accepted
        }, "compared casefolded tokens"
    if isinstance(check, Numeric):
        try:
            actual = rational(text)
        except NumericLimit as exc:
            raise CheckLimit(str(exc)) from exc
        except ValueError as exc:
            raise InvalidAnswer(str(exc)) from exc
        target = rational(check.value)
        tolerance = max(rational(check.absolute), rational(check.relative) * abs(target))
        difference = abs(actual - target)
        return difference <= tolerance, f"absolute difference {difference}; allowed {tolerance}"
    if isinstance(check, WordCount):
        count = len(text.split())
        return check.low <= count <= check.high, f"{count} whitespace-separated words"
    if isinstance(check, Content):
        if check.kind == "required":
            missing_terms = [term for term in check.terms if term not in text]
            return not missing_terms, f"missing literal strings: {missing_terms}"
        found = [term for term in check.terms if term.casefold() in text.casefold()]
        return not found, f"prohibited case-insensitive substrings found: {found}"
    value = _json(text)
    if isinstance(check, ObjectShape):
        if not isinstance(value, dict):
            return False, "root must be an object"
        missing = check.fields.keys() - value.keys()
        extra = value.keys() - check.fields.keys()
        wrong = [
            k for k, typ in check.fields.items() if k in value and not _matches_type(value[k], typ)
        ]
        return (
            not missing and (check.additional or not extra) and not wrong,
            f"missing={sorted(missing)}, extra={sorted(extra)}, incorrectly typed={wrong}",
        )
    if isinstance(check, Structured):
        if check.field is not None:
            if not isinstance(value, dict) or check.field not in value:
                return False, f"missing required field {check.field}"
            value = value[check.field]
        return (
            any(_json_equal(value, _json(json.dumps(w))) for w in check.accepted),
            "compared JSON types and values with accepted structures",
        )
    return _program(value, check.cases)


def _verify_one(criterion: Criterion, text: str) -> dict[str, Any]:
    check = criterion.check
    metadata = {"verifier_version": VERSION, "type": check.kind if check else None}
    try:
        if check is None:
            raise RuntimeError("objective criterion has no verifier")
        if len(text) > MAX_RESPONSE_CHARS:
            raise CheckLimit("response exceeds verifier size limit")
        passed, detail = _evaluate(check, text)
        status = "pass" if passed else "fail"
    except InvalidAnswer as exc:
        status, detail = "fail", str(exc)
    except CheckLimit as exc:
        status, detail = "error", str(exc)
        metadata["error_class"] = "infrastructure_limit"
    except Exception as exc:  # noqa: BLE001 - isolate checker defects from model scores
        status, detail = (
            "error",
            f"verifier could not evaluate this criterion ({type(exc).__name__})",
        )
        metadata["error_class"] = "verifier_error"
    return {
        "criterion_id": criterion.id,
        "status": status,
        "expected": criterion.description,
        "observed": detail,
        "evidence": text[:2048],
        "explanation": detail,
        "metadata": {
            **metadata,
            "response_chars": len(text),
            "evidence_truncated": len(text) > 2048,
        },
    }


def verify(task: Task, text: str) -> list[dict[str, Any]]:
    return [_verify_one(c, text) for c in task.criteria if c.kind == "objective"]


def control_report(tasks: Iterable[Task]) -> dict[str, Any]:
    """Positive = whole objective battery. Negative = the explicitly targeted criterion."""
    cases: list[dict[str, Any]] = []
    for task in tasks:
        samples: list[tuple[str, str, str | None]] = [
            ("reference", task.reference, None),
            *(("alternative", t, None) for t in task.alternatives),
            *(("adversary", a.response, a.target) for a in task.adversaries),
        ]
        for label, response, target in samples:
            results = verify(task, response)
            selected = [
                r["status"] for r in results if target is None or r["criterion_id"] == target
            ]
            expected = "pass" if target is None else "fail"
            if not selected:
                observed, status = "pending_semantic_review", "review"
            elif "error" in selected:
                observed, status = "error", "error"
            else:
                observed = "fail" if "fail" in selected else "pass"
                status = "match" if observed == expected else "mismatch"
            cases.append(
                {
                    "task_id": task.id,
                    "control": label,
                    "criterion_id": target,
                    "expected": expected,
                    "observed": observed,
                    "status": status,
                    "response": response,
                    "results": results,
                }
            )
    eligible = [c for c in cases if c["status"] in {"match", "mismatch"}]
    positives = sum(c["expected"] == "pass" for c in eligible)
    negatives = len(eligible) - positives
    fp = sum(c["expected"] == "fail" and c["observed"] == "pass" for c in eligible)
    fn = sum(c["expected"] == "pass" and c["observed"] == "fail" for c in eligible)
    return {
        "cases": cases,
        "positives": positives,
        "negatives": negatives,
        "false_positives": fp,
        "false_negatives": fn,
        "false_positive_rate": fp / negatives if negatives else None,
        "adversarial_detection_rate": (negatives - fp) / negatives if negatives else None,
        "false_negative_rate": fn / positives if positives else None,
        "errors": sum(c["status"] == "error" for c in cases),
        "manual_cases": sum(c["status"] == "review" for c in cases),
    }
