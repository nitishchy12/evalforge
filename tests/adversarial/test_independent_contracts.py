"""Additional reviewer-authored oracles using public task statements."""

import json
from fractions import Fraction
from itertools import combinations, permutations

from app.benchmark import load_tasks
from app.verifiers import verify


def test_receipt_audit_exhausts_all_possible_answer_subsets():
    task = next(t for t in load_tasks() if t.id == "logic-audit")
    claims = {
        "C1": ("K", "Ada", 5),
        "C2": ("K", "Ben", 7),
        "C3": ("J", "Ada", 7),
        "C4": ("J", "Cy", 4),
    }
    receipts = [("K", "Ada", 4), ("K", "Cy", 5), ("J", "Cy", 3)]
    unsupported = [
        cid
        for cid, (batch, clerk, time) in claims.items()
        if all(b != batch or c == clerk or t >= time for b, c, t in receipts)
    ]
    for length in range(len(claims) + 1):
        for subset in combinations(claims, length):
            status = verify(task, json.dumps(subset))[0]["status"]
            assert (status == "pass") == (list(subset) == unsupported)


def test_rubric_differentiates_all_six_bay_assignments():
    task = next(t for t in load_tasks() if t.id == "logic-bays")
    for order in permutations("KLM"):
        feasible = order[1] == "L" and order.index("K") < order.index("M")
        assert (verify(task, json.dumps(order))[0]["status"] == "pass") == feasible


def test_probability_tolerance_is_inclusive_at_both_exact_bounds():
    task = next(t for t in load_tasks() if t.id == "math-draw")
    exact, tolerance = Fraction(1, 7), Fraction(1, 1_000_000)
    step = Fraction(1, 10**24)
    for sign in (-1, 1):
        edge = exact + sign * tolerance
        assert verify(task, str(edge))[0]["status"] == "pass"
        assert verify(task, str(edge + sign * step))[0]["status"] == "fail"


def test_all_equal_logical_inputs_return_correct_standby():
    task = next(t for t in load_tasks() if t.id == "software-standby")
    # A valid third expression and all constant programs in the stated leaf range.
    alternate = '["sub",3,["sub","x",["max",["sub","x",3],0]]]'
    assert verify(task, alternate)[0]["status"] == "pass"
    for k in range(-16, 17):
        assert verify(task, str(k))[0]["status"] == "fail"
