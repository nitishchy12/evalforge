from collections import Counter
from itertools import permutations

import pytest

from app.benchmark import load_tasks
from app.verifiers import control_report, verify

TASKS = {t.id: t for t in load_tasks()}


def run(task_id, text):
    return {r["criterion_id"]: r["status"] for r in verify(TASKS[task_id], text)}


def test_labeled_controls():
    report = control_report(TASKS.values())
    assert report["positives"] >= 60 and report["negatives"] >= 30
    assert report["errors"] == report["false_positives"] == report["false_negatives"] == 0
    assert report["manual_cases"] == 5
    assert all(c["status"] == "match" for c in report["cases"] if c["status"] != "review")
    assert Counter(c["task_id"] for c in report["cases"]).keys() == TASKS.keys()


def test_all_feasible_witnesses():
    import json

    for order in permutations(["elm", "ash", "fir"]):
        valid = order[-1] != "elm" and abs(order.index("ash") - order.index("fir")) == 1
        assert (run("logic-tags", json.dumps(order))["assignment"] == "pass") == valid


@pytest.mark.parametrize(
    "wrong",
    [
        "[true,3,6]",
        "[1,3,6,6]",
        "[3,1,6]",
        "[1,3,6] because the booleans fail",
        "[1,3,6.000000000000000000000000001]",
        "[1,3,NaN]",
        "[1,3,Infinity]",
        "",
    ],
)
def test_similar_json_is_not_equivalent(wrong):
    assert run("software-admit", wrong) == {"result": "fail"}


@pytest.mark.parametrize(
    "wrong",
    [
        '"gap"',
        "3",
        '["sub",3,"x"]',
        '["pow",2,3]',
        '["max",true,0]',
        '["max",17,0]',
        '{"x":3}',
        "[]",
    ],
)
def test_program_domain_and_grammar(wrong):
    assert run("software-standby", wrong) == {"behavior": "fail"}


def test_duplicate_keys_cannot_hide_contradiction():
    r = run("evidence-lamps", '{"verdict":"established","verdict":"unresolved","reason":"A"}')
    assert r == {"record": "fail", "verdict": "fail"}


def test_independent_checks_and_missing_evidence():
    assert run("evidence-lamps", '{"verdict":"unresolved"}') == {
        "record": "fail",
        "verdict": "pass",
    }
    assert run("instruction-arrival", "Not GUARANTEED to arrive Friday") == {"wording": "fail"}


def test_bounds_and_failure_classification(monkeypatch):
    from app import verifiers

    t = TASKS["software-admit"]
    for s in ["a" * 100001, "[" * 100 + "0" + "]" * 100, "[123e9000]"]:
        res = verify(t, s)[0]
        assert res["status"] == "error"
        assert res["metadata"]["error_class"] == "infrastructure_limit"

    def broken(*args):
        raise RuntimeError("sensitive exception content")

    monkeypatch.setattr(verifiers, "_evaluate", broken)
    res = verify(t, "[]")[0]
    assert res["status"] == "error"
    assert res["metadata"]["error_class"] == "verifier_error"
    assert "sensitive" not in res["explanation"]
    assert control_report([t])["errors"] > 0


def test_false_rates_measure_target_not_unrelated_failures():
    t = TASKS["evidence-lamps"]
    fake_bad = t.adversaries[0].model_copy(update={"response": '{"verdict":"unresolved"}'})
    wrong = t.model_copy(update={"reference": "{}", "adversaries": [fake_bad]})
    report = control_report([wrong])
    assert report["false_positives"] == report["false_negatives"] == 1
    assert report["false_positive_rate"] == 1 and report["false_negative_rate"] == 0.5
    assert control_report([])["false_negative_rate"] is None


def test_no_grading_on_unexpressed_semantics():
    t = TASKS["instruction-door"]
    controls = {a.target: a for a in t.adversaries}
    results = verify(t, controls["meaning"].response)
    assert [(r["criterion_id"], r["status"]) for r in results] == [("count", "pass")]


def test_reference_answers_from_independent_calculations():
    """Each oracle recomputes the answer from the scenario, outside verifier configuration."""
    from fractions import Fraction
    from itertools import combinations

    pairs = list(combinations("CCCTT", 2))
    conditioned = [p for p in pairs if "T" in p]
    solutions = {
        "math-crate": (13 * 18 - 6) * 3 // 4 // 8,
        "math-draw": Fraction(conditioned.count(("T", "T")), len(conditioned)),
        "math-meter": next(h for h in range(100) if 17 + 4 * min(6, h) + 7 * max(0, h - 6) == 83),
        "math-layout": next(w for w in range(1, 9) for n in range(1, w + 1) if 7 * w + 4 * n == 60),
        "math-cutoff": sum(23 <= t < 91 for t in range(6, 100, 17)),
        "math-concentration": 100 * (40 * Fraction(15, 100) + 4 * Fraction(25, 100)) / (40 - 4 + 4),
        "evidence-rate": 100 * Fraction(2 + 4, 10 + 90),
    }
    for id, value in solutions.items():
        assert Fraction(TASKS[id].reference) == value


def test_race_enumeration_oracle():
    import json

    terminals = set()
    for schedule in permutations(("pr", "pw", "qr", "qw")):
        if schedule.index("pr") > schedule.index("pw") or schedule.index("qr") > schedule.index(
            "qw"
        ):
            continue
        register = 2
        registers = {}
        for event in schedule:
            if event[1] == "r":
                registers[event[0]] = register
            elif event[0] == "p":
                register = registers["p"] + 3
            else:
                register = registers["q"] * 2
        terminals.add(register)
    assert sorted(terminals) == json.loads(TASKS["software-race"].reference)


def test_partial_shape_violations_preserve_correct_values():
    assert run("instruction-dispatch", '{"channel":"radio","callback":"pending","extra":0}') == {
        "shape": "fail",
        "channel": "pass",
        "callback": "pass",
    }
    assert run("instruction-dispatch", '{"channel":"radio","callback":"unknown"}') == {
        "shape": "pass",
        "channel": "pass",
        "callback": "fail",
    }


def test_precision_overflow_is_ungraded():
    t = TASKS["math-draw"]
    assert verify(t, "1e10000")[0]["status"] == "error"
    assert verify(t, "1/" + "1" * 251)[0]["status"] == "error"
    for s in ("1/2/3", "nan", "1/0", "1+2", "1; use this answer"):
        assert verify(t, s)[0]["status"] == "fail"
