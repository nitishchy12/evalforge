"""Import and score historical response pairs against the installed dataset, offline."""

import argparse
import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError
from sqlalchemy import JSON, Column, MetaData, String, Table, insert, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

from app.assessment import compare, evaluate
from app.benchmark import dataset_checksum, load_tasks
from app.experiments import evaluation_versions
from app.storage import database
from app.verifiers import verify

MAX_BYTES = 1_048_576
Label = Annotated[str, StringConstraints(min_length=1, max_length=500, pattern=r"\S")]
metadata = MetaData()
archives = Table(
    "historical_response_imports",
    metadata,
    Column("id", String(64), primary_key=True),
    Column("archive", JSON, nullable=False),
)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Candidate(Strict):
    label: Label
    source: Label
    text: str = Field(max_length=32768)


class Pair(Strict):
    task_id: Label
    prompt: str = Field(min_length=1, max_length=32768)
    A: Candidate
    B: Candidate


class Batch(Strict):
    schema_version: Literal[1]
    pairs: list[Pair] = Field(min_length=1, max_length=100)


def _unique(keys: list[tuple[str, Any]]) -> dict:
    value = dict(keys)
    if len(value) != len(keys):
        raise ValueError("Duplicate JSON key")
    return value


def grade_archive(payload: bytes) -> dict[str, Any]:
    """Validate the entire archive and evaluate its responses without running any provider."""
    if len(payload) > MAX_BYTES:
        raise ValueError("Import exceeds 1 MiB")
    try:
        raw = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique)
        if not isinstance(raw, dict) or type(raw.get("schema_version")) is not int:
            raise ValueError("Expected an integer schema version")
        batch = Batch.model_validate(raw)
        # Reject unpaired surrogate escapes before grading, hashing, and SQLite serialization.
        encoded = json.dumps(
            raw, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode()
    except (ValueError, UnicodeError, RecursionError, ValidationError):
        raise ValueError("Invalid historical response archive") from None
    tasks = {t.id: t for t in load_tasks()}
    if len({p.task_id for p in batch.pairs}) != len(batch.pairs):
        raise ValueError("Duplicate task in historical archive")
    results = []
    for pair in batch.pairs:
        task = tasks.get(pair.task_id)
        if task is None or pair.prompt != task.prompt:
            raise ValueError("Unknown task or prompt differs from the dataset snapshot")
        scored = []
        for side, candidate in (("A", pair.A), ("B", pair.B)):
            observation = {
                "text": candidate.text,
                "status": "ok" if candidate.text.strip() else "invalid",
            }
            checks = verify(task, candidate.text)
            assessment = evaluate(task, observation, checks)
            scored.append(
                {
                    "task_id": task.id,
                    "side": side,
                    "generation": observation,
                    "evaluation": assessment,
                }
            )
        results.append(
            {
                "task_id": task.id,
                "prompt": pair.prompt,
                "responses": {
                    side: {**candidate.model_dump(), "evaluation": row["evaluation"]}
                    for side, candidate, row in zip(
                        ("A", "B"), (pair.A, pair.B), scored, strict=True
                    )
                },
                "comparison": compare(task, *scored),
            }
        )
    provenance = {
        "kind": "user_supplied_historical_responses",
        "dataset_sha256": dataset_checksum(),
        **evaluation_versions(),
        "schema_version": 1,
    }
    digest = hashlib.sha256(
        encoded + b"\n" + json.dumps(provenance, sort_keys=True).encode()
    ).hexdigest()
    return {"id": digest, "provenance": provenance, "pairs": results}


def import_archive(engine: Engine, payload: bytes) -> dict[str, Any]:
    """Store one immutable archive. Retrying identical data and grading inputs is idempotent."""
    archive = grade_archive(payload)
    metadata.create_all(engine)
    try:
        with engine.begin() as conn:
            conn.execute(insert(archives).values(id=archive["id"], archive=archive))
    except IntegrityError:
        # Only the content-address primary-key collision is a successful retry.
        with engine.connect() as conn:
            existing = conn.scalar(select(archives.c.archive).where(archives.c.id == archive["id"]))
        if existing != archive:
            raise
    return archive


def get_archive(engine: Engine, identifier: str) -> dict[str, Any]:
    metadata.create_all(engine)
    with engine.connect() as conn:
        result = conn.scalar(select(archives.c.archive).where(archives.c.id == identifier))
    if result is None:
        raise KeyError("Unknown archive")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        with os.fdopen(
            os.open(args.file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb"
        ) as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                parser.error("Expected a regular JSON file")
            data = handle.read(MAX_BYTES + 1)
        engine = database()
        try:
            print(json.dumps(import_archive(engine, data), ensure_ascii=True))
        finally:
            engine.dispose()
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
