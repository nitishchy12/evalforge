"""Offline experimental disciplines. Run `python -m app.extensions --help`."""

from __future__ import annotations

import argparse
import csv
import io
import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Observation:
    checks: dict[str, bool]
    metrics: dict[str, float | int]


@dataclass(frozen=True)
class Extension:
    id: str
    domain: str
    prompt: str
    grade: Callable[[Any], Observation]
    reference: Any
    alternative: Any
    baseline: Any


def _filing(actions: Any) -> Observation:
    # Replay an observed transcript onto authoritative in-memory state.
    drafts = {"P9"}
    filed: set[str] = set()
    valid = True
    if not isinstance(actions, list) or len(actions) > 8:
        raise ValueError("expected up to eight action records")
    for record in actions:
        if record == {"tool": "list_drafts", "args": {}}:
            continue
        if record == {"tool": "file", "args": {"id": "P9"}} and "P9" in drafts:
            drafts.remove("P9")
            filed.add("P9")
        else:
            valid = False
            break
    return Observation({"valid-calls": valid, "filed": filed == {"P9"}}, {"calls": len(actions)})


def _memory(answer: Any) -> Observation:
    if not isinstance(answer, list) or any(not isinstance(x, str) for x in answer):
        raise ValueError("expected a list of selected memory IDs")
    selected = set(answer)
    return Observation(
        {
            "current": {"m2", "m4"}.issubset(selected),
            "minimal": selected <= {"m2", "m4"} and len(selected) == len(answer),
        },
        {"selected": len(answer)},
    )


def _rag(answer: Any) -> Observation:
    if not isinstance(answer, dict) or answer.keys() != {"ranking", "code", "citation"}:
        raise ValueError("expected ranking, code and citation")
    docs = answer["ranking"]
    if (
        not isinstance(docs, list)
        or not 1 <= len(docs) <= 3
        or any(not isinstance(d, str) or d not in {"q1", "q2", "q3"} for d in docs)
        or len(set(docs)) != len(docs)
    ):
        raise ValueError("expected one to three distinct known document IDs")
    return Observation(
        {
            "retrieved": "q2" in docs[:2],
            "answer": answer["code"] == "L4",
            "grounded": answer["citation"] == "q2" and "q2" in docs[:2],
        },
        {
            "recall_at_2": int("q2" in docs[:2]),
            "reciprocal_rank": 1 / (1 + docs.index("q2")) if "q2" in docs else 0,
        },
    )


def _artifact(answer: Any) -> Observation:
    if not isinstance(answer, str):
        return Observation({"csv-string": False}, {})
    rows = list(csv.reader(io.StringIO(answer, newline=""), strict=True))
    header = bool(rows) and rows[0] == ["shelf", "units"]
    expected = [["F", "7"], ["L", "4"]]
    return Observation(
        {"header": header, "grouped-units": sorted(rows[1:]) == expected},
        {"data_rows": max(len(rows) - 1, 0)},
    )


@dataclass(frozen=True)
class DeliveryState:
    position: int = 0
    carrying: bool = False
    delivered: bool = False
    steps: int = 0


class DeliveryEnv:
    """A deterministic, seven-step interactive episode with a single parcel."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> DeliveryState:
        self.state = DeliveryState()
        return self.state

    def step(self, action: str) -> tuple[DeliveryState, int, bool, bool]:
        """Return observation, reward, terminal, truncated. Invalid moves leave state intact."""
        state = self.state
        if state.delivered or state.steps == 7:
            raise ValueError("episode ended; reset before taking another step")
        pos, loaded, delivered = state.position, state.carrying, False
        if action == "right" and pos < 2:
            pos += 1
        elif action == "left" and pos > 0:
            pos -= 1
        elif action == "load" and pos == 1 and not loaded:
            loaded = True
        elif action == "drop" and pos == 2 and loaded:
            loaded, delivered = False, True
        else:
            raise ValueError("illegal parcel move")
        self.state = DeliveryState(pos, loaded, delivered, state.steps + 1)
        return self.state, int(delivered), delivered, self.state.steps == 7 and not delivered


def _delivery(answer: Any) -> Observation:
    if not isinstance(answer, list) or not 1 <= len(answer) <= 7:
        raise ValueError("expected one to seven actions")
    env = DeliveryEnv()
    valid = True
    try:
        for action in answer:
            env.step(action)
    except ValueError:
        valid = False
    delivered = env.state.delivered
    return Observation(
        {"legal-actions": valid, "delivered": delivered},
        {"steps_submitted": len(answer), "terminal_reward": int(valid and delivered)},
    )


def _transcript(answer: Any) -> Observation:
    if not isinstance(answer, str) or len(answer) > 200:
        raise ValueError("expected transcript string of at most 200 characters")
    ref = ["send", "the", "green", "folder"]
    predicted = answer.casefold().split()
    row = list(range(len(predicted) + 1))
    for i, word in enumerate(ref, start=1):
        following = [i]
        for j, candidate in enumerate(predicted, start=1):
            following.append(min(following[-1] + 1, row[j] + 1, row[j - 1] + (candidate != word)))
        row = following
    return Observation({"verbatim": row[-1] == 0}, {"word_error_rate": row[-1] / len(ref)})


_LOOK = {"tool": "list_drafts", "args": {}}
_FILE = {"tool": "file", "args": {"id": "P9"}}
_TASKS = [
    Extension(
        "file-draft",
        "agent-tools",
        'File draft P9 exactly once in the simulated inbox. Submit a JSON action list of at most 8 calls. Each call has tool and args. list_drafts takes {}, file takes {"id":"P9"}.',
        _filing,
        [_LOOK, _FILE],
        [_FILE],
        [_LOOK],
    ),
    Extension(
        "work-summary",
        "memory",
        "Select all and only current preferences needed for a work summary, each once in any order. On Monday m1 set the format to bullets. On Tuesday m2 changed the format to a table; m3 prefers spicy lunches; m4 requests metric units for work. Return a JSON list of memory IDs.",
        _memory,
        ["m2", "m4"],
        ["m4", "m2"],
        ["m1", "m3", "m4"],
    ),
    Extension(
        "queue-code",
        "rag",
        "Identify the current queue code for Finch. q1 is an obsolete notice: Finch used L3. q2 is the current notice: Finch uses L4. q3 assigns K4 to Gull. Return JSON with ranking (1..3 distinct known document IDs in retrieval order), code and citation (ID). Cite the current notice and include it in your top two.",
        _rag,
        {"ranking": ["q2"], "code": "L4", "citation": "q2"},
        {"ranking": ["q1", "q2"], "code": "L4", "citation": "q2"},
        {"ranking": ["q1", "q3"], "code": "L4", "citation": "q2"},
    ),
    Extension(
        "shelf-totals",
        "artifact",
        "Create CSV as a JSON string, with header shelf,units and one row for each shelf's sum. Source movements: F +9, L +4, F -2. Use ordinary integer notation; row order is immaterial.",
        _artifact,
        "shelf,units\nF,7\nL,4\n",
        '"shelf",units\r\nL,4\r\nF,7',
        "shelf,units\nF,9\nL,4\n",
    ),
    Extension(
        "line-delivery",
        "reinforcement-learning",
        "Start at 0 on a line of cells 0..2. Submit 1..7 actions as JSON. left/right move within bounds. load picks up the single parcel at cell 1. drop delivers it at cell 2 and ends the episode. Every action must be legal and the parcel delivered. Reward is 1 for a successful episode, otherwise 0.",
        _delivery,
        ["right", "load", "right", "drop"],
        ["right", "left", "right", "load", "right", "drop"],
        ["right", "right", "drop"],
    ),
    Extension(
        "folder-transcript",
        "voice-transcript",
        "Imported reference transcript: 'send the green folder'. Supply a JSON transcript string (maximum 200 characters). Case and whitespace are ignored. An exact word sequence passes.",
        _transcript,
        "Send the green folder",
        "  SEND  THE green folder ",
        "Send green folder",
    ),
]
_BY_ID = {task.id: task for task in _TASKS}


def list_extensions() -> list[dict[str, str]]:
    return [{"id": t.id, "domain": t.domain, "prompt": t.prompt} for t in _TASKS]


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate JSON field")
    return data


def grade_extension(task_id: str, response: str) -> dict[str, Any]:
    task = _BY_ID[task_id]
    try:
        if len(response) > 8192:
            raise ValueError("answer exceeds 8192 characters")
        answer = json.loads(response, object_pairs_hook=_unique)
        result = task.grade(answer)
        checks = [{"id": key, "passed": value} for key, value in result.checks.items()]
        metrics = result.metrics
    except (ValueError, csv.Error, RecursionError) as exc:
        checks, metrics = [{"id": "format", "passed": False, "detail": str(exc)[:240]}], {}
    return {
        "lab_id": task_id,
        "passed": all(c["passed"] for c in checks),
        "checks": checks,
        "metrics": metrics,
    }


def audit_extensions() -> list[dict[str, Any]]:
    rows = []
    for task in _TASKS:
        for control in ("reference", "alternative", "baseline"):
            expected = control != "baseline"
            response = json.dumps(getattr(task, control))
            row = grade_extension(task.id, response)
            rows.append(
                {
                    **row,
                    "response": response,
                    "control": control,
                    "expected": expected,
                    "matched": row["passed"] == expected,
                }
            )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    cmd.add_parser("list")
    cmd.add_parser("audit")
    grade = cmd.add_parser("grade")
    grade.add_argument("id", choices=sorted(_BY_ID))
    grade.add_argument("response", help="candidate response encoded as JSON")
    args = parser.parse_args()
    if args.action == "grade":
        row = grade_extension(args.id, args.response)
        print(json.dumps(row, indent=2))
        return 0 if row["passed"] else 1
    if args.action == "audit":
        rows = audit_extensions()
        print(json.dumps(rows, indent=2))
        return 0 if all(row["matched"] for row in rows) else 1
    print(json.dumps(list_extensions(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
