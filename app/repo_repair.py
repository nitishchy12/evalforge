"""Check a stock-report SQL artifact against independently computed inventory balances."""

import argparse
import json
import os
import sqlite3
import stat
from collections.abc import Sequence
from contextlib import closing
from pathlib import Path
from typing import NamedTuple

MAX_BYTES = 8192
TABLES = {"depots", "receipts", "dispatches"}
FUNCTIONS = {"sum", "coalesce", "ifnull", "total", "count", "min", "max", "abs", "nullif"}


class Scenario(NamedTuple):
    name: str
    depots: Sequence[int]
    receipts: Sequence[tuple[int, int]]
    dispatches: Sequence[tuple[int, int]]


SCENARIOS = (
    Scenario("empty-registry", (), (), ()),
    Scenario("idle-depot", (5,), (), ()),
    Scenario("dispatch-first", (13, 2), ((2, 8),), ((13, 9),)),
    Scenario("repeated-amounts", (3,), ((3, 4), (3, 4)), ((3, 2), (3, 2))),
    Scenario("mixed-ledgers", (8, 12, 4), ((8, 10), (4, 2), (8, 7)), ((8, 4), (4, 9))),
)


def authorize(
    action: int, first: str | None, second: str | None, database: str | None, origin: str | None
) -> int:
    allowed = (
        action == sqlite3.SQLITE_SELECT
        or (action == sqlite3.SQLITE_READ and first in TABLES and database in (None, "main"))
        or (action == sqlite3.SQLITE_FUNCTION and second in FUNCTIONS)
    )
    return sqlite3.SQLITE_OK if allowed else sqlite3.SQLITE_DENY


def grade_case(query: str, case: Scenario) -> bool:
    balances = dict.fromkeys(case.depots, 0)
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("CREATE TABLE depots(id INTEGER PRIMARY KEY)")
        db.executemany("INSERT INTO depots VALUES (?)", ((d,) for d in case.depots))
        for table, entries, sign in (
            ("receipts", case.receipts, 1),
            ("dispatches", case.dispatches, -1),
        ):
            db.execute(
                f"CREATE TABLE {table}(id INTEGER PRIMARY KEY, depot INTEGER NOT NULL REFERENCES depots, units INTEGER NOT NULL)"
            )
            for movement, (depot, units) in enumerate(entries, start=1):
                db.execute(f"INSERT INTO {table} VALUES(?,?,?)", (movement, depot, units))
                balances[depot] += sign * units
        db.execute("PRAGMA query_only=ON")
        db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, MAX_BYTES)
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_BYTES)
        db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 24)
        db.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 32)
        db.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 6)
        db.setlimit(sqlite3.SQLITE_LIMIT_VDBE_OP, 4000)
        db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        db.setlimit(sqlite3.SQLITE_LIMIT_VARIABLE_NUMBER, 0)
        db.set_authorizer(authorize)
        remaining = 250

        def budget() -> int:
            nonlocal remaining
            remaining -= 1
            return int(remaining <= 0)

        db.set_progress_handler(budget, 100)
        cursor = db.execute(query)
        if not cursor.description or [column[0] for column in cursor.description] != [
            "depot",
            "balance",
        ]:
            return False
        rows = cursor.fetchmany(len(balances) + 1)
        return rows == sorted(balances.items()) and all(type(v) is int for row in rows for v in row)


def grade(query: str) -> dict:
    if not query.strip() or len(query.encode()) > MAX_BYTES:
        return {"passed": False, "reason": "Expected a nonempty query of at most 8192 bytes"}
    passed: list[str] = []
    for case in SCENARIOS:
        try:
            correct = grade_case(query, case)
        except (sqlite3.Error, ValueError, MemoryError, OverflowError):
            return {
                "passed": False,
                "completed": passed,
                "failed": case.name,
                "reason": "Invalid, disallowed or over-budget SQL",
            }
        if not correct:
            return {
                "passed": False,
                "completed": passed,
                "failed": case.name,
                "reason": "Column names, row values, types or order differ",
            }
        passed.append(case.name)
    return {"passed": True, "completed": passed}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query_file", type=Path)
    path = parser.parse_args().query_file
    try:
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                parser.error("Expected a regular SQL file")
            data = handle.read(MAX_BYTES + 1)
        result = grade(data.decode("utf-8"))
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result))
    raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
