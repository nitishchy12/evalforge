"""Grading of original offline fixtures. Candidate programs are interpreted as bounded data."""

from __future__ import annotations

import ast
import itertools
import json
import operator
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

ROOT = Path(__file__).resolve().parents[1] / "benchmarks" / "labs"


def list_labs() -> list[dict[str, Any]]:
    """Return candidate-facing specifications, including local asset filenames."""
    return json.loads((ROOT / "tasks.json").read_text(encoding="utf-8"))


def _check(identifier: str, passed: bool, detail: str) -> dict[str, Any]:
    return {"id": identifier, "passed": passed, "detail": detail}


Expression = Callable[[dict[str, int]], int]


def _compile(node: ast.expr) -> Expression:
    if isinstance(node, ast.Constant) and type(node.value) is int and 0 <= node.value <= 12:
        literal = node.value
        return lambda row: literal
    if isinstance(node, ast.Name) and node.id in {"total", "start", "limit"}:
        return lambda row: row[node.id]
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub)):
        left, right = _compile(node.left), _compile(node.right)
        op = operator.add if isinstance(node.op, ast.Add) else operator.sub
        return lambda row: op(left(row), right(row))
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in {"min", "max"}
        and len(node.args) == 2
        and not node.keywords
    ):
        left, right = map(_compile, node.args)
        fn = min if node.func.id == "min" else max
        return lambda row: fn(left(row), right(row))
    raise ValueError("unsupported page expression")


def _page(answer: Any) -> list[dict[str, Any]]:
    if not isinstance(answer, str) or len(answer) > 200:
        raise ValueError("expected an expression of at most 200 characters")
    tree = ast.parse(answer.strip(), mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 32:
        raise ValueError("expression exceeds 32 AST nodes")
    execute = _compile(tree.body)
    for total, start, limit in itertools.product(range(13), repeat=3):
        expected = len(range(total)[start : start + limit])
        value = execute({"total": total, "start": start, "limit": limit})
        if value != expected:
            return [_check("row-count", False, f"{total=}, {start=}, {limit=}: got {value}")]
    return [_check("row-count", True, "matched independent slice lengths on all 2197 inputs")]


class Client(NamedTuple):
    pc: int = 0
    snapshot: int | None = None
    accepted: bool | None = None


def _serial(
    capacity: int, needs: tuple[int, int], order: tuple[int, int]
) -> tuple[int, bool, bool]:
    accepted = [False, False]
    for actor in order:
        if capacity >= needs[actor]:
            accepted[actor] = True
            capacity -= needs[actor]
    return capacity, accepted[0], accepted[1]


def _schedules(program: list[str], capacity: int, needs: tuple[int, int]) -> tuple[bool, str]:
    allowed = {_serial(capacity, needs, order) for order in ((0, 1), (1, 0))}
    pending = [(capacity, -1, (Client(), Client()), "")]
    seen: set[tuple[int, int, tuple[Client, Client]]] = set()
    while pending:
        available, owner, clients, trace = pending.pop()
        state = available, owner, clients
        if state in seen:
            continue
        seen.add(state)
        if all(client.pc == len(program) for client in clients):
            outcomes = (available, clients[0].accepted, clients[1].accepted)
            if owner != -1 or outcomes not in allowed:
                return False, f"nonserial outcome or retained mutex after schedule {trace}"
            continue
        progress = False
        for actor, client in enumerate(clients):
            if client.pc == len(program):
                continue
            op = program[client.pc]
            next_owner, remaining = owner, available
            snapshot, accepted = client.snapshot, client.accepted
            if op == "lock":
                if owner != -1:
                    continue
                next_owner = actor
            elif op == "unlock":
                if owner != actor:
                    return False, f"actor {actor} released unowned lock after schedule {trace}"
                next_owner = -1
            elif op == "read":
                snapshot = available
            else:
                basis = available if op == "atomic_debit" else snapshot
                if basis is None or accepted is not None:
                    return False, f"missing snapshot or duplicate decision after schedule {trace}"
                accepted = basis >= needs[actor]
                if accepted:
                    remaining = basis - needs[actor]
            nxt = Client(client.pc + 1, snapshot, accepted)
            updated = (clients[0], nxt) if actor else (nxt, clients[1])
            pending.append((remaining, next_owner, updated, trace + str(actor)))
            progress = True
        if not progress:
            return False, f"deadlock after schedule {trace}"
    return True, ""


def _race(program: Any) -> list[dict[str, Any]]:
    ops = {"lock", "unlock", "read", "debit_if_fit", "atomic_debit"}
    if (
        not isinstance(program, list)
        or not 1 <= len(program) <= 6
        or any(not isinstance(op, str) or op not in ops for op in program)
    ):
        raise ValueError("expected one to six supported protocol operations")
    for capacity, a, b in itertools.product(range(4), (1, 2), (1, 2)):
        passed, detail = _schedules(program, capacity, (a, b))
        if not passed:
            return [
                _check("serial-state", False, f"capacity={capacity}, demands={(a, b)}: {detail}")
            ]
    return [_check("serial-state", True, "all reachable schedules match a serial result")]


def _chart(answer: Any) -> list[dict[str, Any]]:
    if not isinstance(answer, dict):
        return [_check("format", False, "expected a chart response object")]
    return [
        _check("format", answer.keys() == {"preferred", "leader", "margin"}, "required keys"),
        _check("preference", str(answer.get("preferred")).casefold() == "a", "comparison label"),
        _check("leader", str(answer.get("leader")).casefold() == "nacre", "highest bar"),
        _check(
            "margin", type(answer.get("margin")) is int and answer["margin"] == 4, "27 minus 23"
        ),
    ]


def _research(answer: Any) -> list[dict[str, Any]]:
    if not isinstance(answer, dict):
        return [_check("format", False, "expected a research response object")]
    citations = answer.get("citations")
    evidence = {"route": "desk-4", "license": "permit-7", "restriction": "works-8"}
    return [
        _check(
            "format",
            answer.keys() == {"capacity", "citations"}
            and isinstance(citations, dict)
            and citations.keys() == evidence.keys(),
            "answer and source fields",
        ),
        _check(
            "capacity",
            type(answer.get("capacity")) is int and answer["capacity"] == 28,
            "36 less 8",
        ),
        *[
            _check(claim, isinstance(citations, dict) and citations.get(claim) == source, source)
            for claim, source in evidence.items()
        ],
    ]


_GRADERS = {
    "page-window": _page,
    "reservation-race": _race,
    "dispatch-chart": _chart,
    "harbor-capacity": _research,
}


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def grade_lab(lab_id: str, response: str) -> dict[str, Any]:
    """Grade JSON text. Unknown task IDs raise KeyError, malformed answers fail."""
    grader = _GRADERS[lab_id]
    try:
        if not isinstance(response, str) or len(response) > 8192:
            raise ValueError("expected at most 8192 JSON characters")
        answer = json.loads(response, object_pairs_hook=_object)
        checks = grader(answer)
    except (ValueError, SyntaxError, RecursionError) as exc:
        checks = [_check("format", False, str(exc)[:240])]
    return {"lab_id": lab_id, "passed": all(c["passed"] for c in checks), "checks": checks}


def audit_labs() -> list[dict[str, Any]]:
    """Run bundled controls against the same public grading entry point."""
    controls = json.loads((ROOT / "controls.json").read_text(encoding="utf-8"))
    rows = []
    for slug, candidates in controls.items():
        for name, candidate in candidates.items():
            expected = name in {"reference", "alternative"}
            result = grade_lab(slug, json.dumps(candidate))
            rows.append(
                {
                    **result,
                    "response": json.dumps(candidate, ensure_ascii=False),
                    "control": name,
                    "expected": expected,
                    "matched": result["passed"] == expected,
                }
            )
    return rows
