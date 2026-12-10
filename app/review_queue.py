"""Owner-authenticated review discovery with an explicit blind response field allowlist."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import JSON, Column, ForeignKey, String, Table, delete, insert, select, update

from app import experiments
from app.storage import assignments, results, runs, schema

router = APIRouter(prefix="/review-queue", tags=["human review"])


class Identity(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    reviewer: str = Field(min_length=1, max_length=100)


drafts = Table(
    "blind_review_drafts",
    schema,
    Column("token", String(36), ForeignKey(assignments.c.token), primary_key=True),
    Column("data", JSON, nullable=False),
)


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    preference: Literal["A", "B", "tie", "insufficient"] | None = None
    fields: dict[str, str] = Field(max_length=300)


@router.post("/draft/{token}")
def save_draft(token: str, body: Draft, request: Request) -> dict[str, str]:
    engine = request.app.state.db
    with engine.begin() as conn:
        # Acquire the same assignment row used to guard final submissions.
        writable = conn.execute(
            update(assignments)
            .where(assignments.c.token == token, assignments.c.submission.is_(None))
            .values(first=assignments.c.first)
        )
        if writable.rowcount != 1:
            raise experiments.Conflict("Assignment missing or already submitted")
        rid, tid = conn.execute(
            select(assignments.c.run_id, assignments.c.task_id).where(assignments.c.token == token)
        ).one()
        snapshots = conn.scalar(select(runs.c.tasks).where(runs.c.id == rid))
        task = next(t for t in snapshots if t["id"] == tid)
        keys = {"rationale", "improvement"} | {
            f"{side}-{criterion['id']}-{field}"
            for side in ("A", "B")
            for criterion in task["criteria"]
            for field in ("score", "quote", "note")
        }
        if any(key not in keys or len(value) > 4000 for key, value in body.fields.items()):
            raise ValueError("Draft contains an unknown field or an oversized entry")
        conn.execute(delete(drafts).where(drafts.c.token == token))
        conn.execute(insert(drafts).values(token=token, data=body.model_dump()))
    return {"status": "saved"}


@router.post("/{rid}/tasks/{tid}/blind")
def assignment(rid: str, tid: str, identity: Identity, request: Request) -> dict:
    form = experiments.blind(request.app.state.db, rid, tid, identity.reviewer)
    with request.app.state.db.connect() as conn:
        draft = (
            None
            if form["submitted"]
            else conn.scalar(select(drafts.c.data).where(drafts.c.token == form["token"]))
        )
    # Human reviewers receive the published behavioral anchors and candidate text.
    # The owner-only adjudication workflow retains the reference and verifier internals.
    return {
        **{k: form[k] for k in ("token", "task_id", "prompt", "submitted", "A", "B")},
        "criteria": [{k: c[k] for k in ("id", "description", "anchors")} for c in form["criteria"]],
        "draft": draft,
    }


@router.get("")
def eligible_runs(request: Request) -> list[dict]:
    with request.app.state.db.connect() as conn:
        return [
            dict(row)
            for row in conn.execute(
                select(runs.c.id, runs.c.created, runs.c.status)
                .where(runs.c.status == "complete")
                .order_by(runs.c.created.desc())
            ).mappings()
        ]


@router.post("/{rid}")
def queue(rid: str, identity: Identity, request: Request) -> dict:
    with request.app.state.db.connect() as conn:
        if conn.scalar(select(runs.c.status).where(runs.c.id == rid)) != "complete":
            raise KeyError("Unknown completed experiment")
        # Project only task identity and success status; a blind form is the only path
        # that can return response text in this workflow.
        rows = conn.execute(
            select(results.c.task_id, results.c.data["generation"]["status"].as_string()).where(
                results.c.run_id == rid
            )
        )
        counts: dict[str, int] = {}
        for tid, status in rows:
            if status == "ok":
                counts[tid] = counts.get(tid, 0) + 1
        submitted = set(
            conn.scalars(
                select(assignments.c.task_id).where(
                    assignments.c.run_id == rid,
                    assignments.c.reviewer == identity.reviewer,
                    assignments.c.submission.is_not(None),
                )
            )
        )
    tasks = [
        {"id": tid, "submitted": tid in submitted} for tid in sorted(counts) if counts[tid] == 2
    ]
    return {"tasks": tasks, "completed": sum(t["submitted"] for t in tasks), "total": len(tasks)}
