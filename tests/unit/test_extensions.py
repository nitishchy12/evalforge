import json

import pytest

from app.extensions import DeliveryEnv, audit_extensions, grade_extension, list_extensions


def grade(task, candidate):
    return grade_extension(task, json.dumps(candidate))


def test_all_controls():
    rows = audit_extensions()
    assert len(rows) == len(list_extensions()) * 3 == 18
    assert all(r["matched"] for r in rows)


def test_claiming_action_is_not_completion():
    assert not grade("file-draft", [{"tool": "file", "args": {"id": "P9"}, "result": "done"}])[
        "passed"
    ]


def test_stale_and_private_memories_not_accepted():
    for ids in (["m2", "m4", "m1"], ["m2", "m4", "m3"], ["m2", "m2", "m4"]):
        assert not grade("work-summary", ids)["passed"]


def test_retrieval_can_fail_when_answer_and_citation_correct():
    r = grade("queue-code", {"ranking": ["q1", "q3", "q2"], "code": "L4", "citation": "q2"})
    assert not r["passed"]
    assert r["metrics"] == {"recall_at_2": 0, "reciprocal_rank": 1 / 3}
    assert {c["id"] for c in r["checks"] if c["passed"]} == {"answer"}


def test_csv_duplicate_or_extra_rows():
    assert not grade("shelf-totals", "shelf,units\nF,7\nL,4\nL,4")["passed"]


def test_rl_after_terminal_invalidates_return():
    r = grade("line-delivery", ["right", "load", "right", "drop", "left"])
    assert not r["passed"]
    assert r["metrics"]["terminal_reward"] == 0


def test_interactive_rl_termination_and_timeout():
    env = DeliveryEnv()
    for action in ("right", "load", "right"):
        assert env.step(action)[1:] == (0, False, False)
    assert env.step("drop")[1:] == (1, True, False)
    with pytest.raises(ValueError, match="ended"):
        env.step("right")
    initial = env.reset()
    with pytest.raises(ValueError, match="illegal"):
        env.step("load")
    assert env.state == initial
    for _ in range(3):
        env.step("right")
        env.step("left")
    assert env.step("right")[1:] == (0, False, True)
    with pytest.raises(ValueError, match="ended"):
        env.step("left")


@pytest.mark.parametrize(
    ("text", "wer"),
    [
        ("", 1),
        ("send green folder", 0.25),
        ("send my blue folders", 0.75),
        ("hey send the green folder", 0.25),
    ],
)
def test_imported_word_error_rate(text, wer):
    assert grade("folder-transcript", text)["metrics"]["word_error_rate"] == wer
