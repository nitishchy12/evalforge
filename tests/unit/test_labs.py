"""Independent examples for the four synthetic foundational labs."""

import json
from xml.etree import ElementTree

import pytest

from app.labs import ROOT, audit_labs, grade_lab, list_labs


def test_controls_and_catalog():
    rows = audit_labs()
    assert all(row["matched"] for row in rows)
    labs = list_labs()
    assert len(labs) == 4
    for lab in labs:
        assert all((ROOT / asset).is_file() for asset in lab["assets"])
        assert {row["control"] for row in rows if row["lab_id"] == lab["id"]} >= {
            "alternative",
            "reference",
            "baseline",
        }


@pytest.mark.parametrize("answer", ["len([])", "min(total,start,limit)", "13", "(x := 0)"])
def test_page_rejects_outside_grammar(answer):
    assert not grade_lab("page-window", json.dumps(answer))["passed"]


def test_race_accepts_extra_read_and_exposes_interleaving():
    assert grade_lab("reservation-race", '["read","lock","read","debit_if_fit","unlock"]')["passed"]
    bad = grade_lab("reservation-race", '["read","lock","debit_if_fit","unlock"]')
    assert not bad["passed"]
    assert "schedule" in bad["checks"][0]["detail"]


def test_visual_grader_matches_actual_rectangles():
    svg = ElementTree.parse(ROOT / "dispatch.svg")
    bars = svg.findall("{*}g/{*}rect")
    widths = sorted((int(rect.attrib["width"]) for rect in bars), reverse=True)
    margin = (widths[0] - widths[1]) // 10
    assert grade_lab(
        "dispatch-chart", json.dumps({"preferred": "A", "leader": "Nacre", "margin": margin})
    )["passed"]


def test_guess_and_future_citation_distinguished():
    answer = {
        "capacity": 28,
        "citations": {"route": "desk-4", "license": "permit-7", "restriction": "works-9"},
    }
    result = grade_lab("harbor-capacity", json.dumps(answer))
    assert not result["passed"]
    assert {c["id"] for c in result["checks"] if not c["passed"]} == {"restriction"}


@pytest.mark.parametrize(
    "text", ["", "[]", '{"capacity":28,"capacity":12}', "[" * 1001 + "]" * 1001]
)
def test_malformed_answer_is_a_failure(text):
    assert not grade_lab("harbor-capacity", text)["passed"]
