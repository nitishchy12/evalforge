"""Persist the catalog, input and check evidence for each submitted offline response."""

import hashlib
import json
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, Column, String, Table, insert, select
from sqlalchemy.engine import Engine

from app.extensions import grade_extension, list_extensions
from app.labs import ROOT, grade_lab, list_labs
from app.storage import schema

records = Table(
    "lab_submissions",
    schema,
    Column("id", String(36), primary_key=True),
    Column("evidence", JSON, nullable=False),
)


def run_submission(
    engine: Engine, task: str, response: str, rationale: str | None = None
) -> dict[str, Any]:
    """Execute one bounded fixture and atomically store its observations."""
    if len(response) > 8192:
        raise ValueError("response exceeds 8192 characters")
    if rationale is not None and len(rationale) > 4000:
        raise ValueError("rationale exceeds 4000 characters")
    for catalog, grader in ((list_labs, grade_lab), (list_extensions, grade_extension)):
        for spec in catalog():
            if spec["id"] != task:
                continue
            result = grader(task, response)
            assets = {
                name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                for name in spec.get("assets", [])
            }
            entry = {
                "id": str(uuid4()),
                "created": datetime.now(UTC).isoformat(),
                "task": spec,
                "assets_sha256": assets,
                "response": response,
                "result": result,
                "version": 1,
                "spec_sha256": hashlib.sha256(
                    json.dumps(spec, sort_keys=True).encode()
                ).hexdigest(),
            }
            if rationale is not None:
                entry["rationale"] = rationale
            with engine.begin() as conn:
                conn.execute(insert(records).values(id=entry["id"], evidence=entry))
            return entry
    raise KeyError("Unknown task")


def read_submission(engine: Engine, record_id: str) -> dict[str, Any]:
    with engine.connect() as conn:
        value = conn.scalar(select(records.c.evidence).where(records.c.id == record_id))
    if value is None:
        raise KeyError("Unknown submission")
    return value
