"""Stock report acceptance controls and candidate input boundary checks."""

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from app.repo_repair import MAX_BYTES, grade

ROOT = Path(__file__).resolve().parents[2] / "benchmarks/repo-repair"


@pytest.mark.parametrize(
    "file,success,first_failure",
    [
        ("stock-report/queries/balance.sql", False, "idle-depot"),
        ("controls/reference.sql", True, None),
        ("controls/alternative.sql", True, None),
        ("controls/deduplicated.sql", False, "repeated-amounts"),
        ("controls/clamped.sql", False, "dispatch-first"),
    ],
)
def test_repository_controls(file, success, first_failure):
    candidate = subprocess.run(
        [sys.executable, "-m", "app.repo_repair", ROOT / file],
        capture_output=True,
        check=False,
        timeout=15,
    )
    report = json.loads(candidate.stdout)
    assert candidate.returncode == int(not success)
    assert report["passed"] == success and report.get("failed") == first_failure


@pytest.mark.parametrize(
    "query",
    [
        "",
        "SELECT 1; SELECT 2",
        "PRAGMA table_info(depots)",
        "DELETE FROM depots",
        "SELECT name FROM sqlite_schema",
        "SELECT random() AS depot, 0 AS balance",
        "SELECT 1" + " " * MAX_BYTES,
    ],
)
def test_reject_invalid_or_disallowed_queries(query):
    assert not grade(query)["passed"]


def test_alias_order_integer_contract():
    reference = (ROOT / "controls/reference.sql").read_text()
    assert not grade(reference.replace("AS depot,", "AS wrong,"))["passed"]
    assert not grade(reference.replace("ORDER BY d.id", "ORDER BY d.id DESC"))["passed"]
    assert not grade(reference.replace("0) AS balance", "0) + 0.0 AS balance"))["passed"]


def test_budget_and_special_files(tmp_path):
    expensive = "SELECT COUNT(*) AS depot, 0 AS balance FROM " + ",".join(
        f"depots AS d{i}" for i in range(18)
    )
    from app.repo_repair import SCENARIOS, grade_case

    with pytest.raises(sqlite3.OperationalError, match="interrupt"):
        grade_case(expensive, SCENARIOS[-1])
    fifo = tmp_path / "pending.sql"
    os.mkfifo(fifo)
    result = subprocess.run(
        [sys.executable, "-m", "app.repo_repair", fifo], check=False, capture_output=True, timeout=3
    )
    assert result.returncode == 2
