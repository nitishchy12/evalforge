"""One-shot collection, immutable run inputs and persisted grading evidence."""

import hashlib
import secrets
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import insert, select, update
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

from app import assessment, providers
from app.benchmark import Task, dataset_checksum, load_tasks
from app.judge import judge_pair
from app.storage import assignments, events, generations, pairs, results, runs
from app.verifiers import control_report, verify

Data = dict[str, Any]
ROOT = Path(__file__).resolve().parents[1]


Basis = Literal["recorded", "adjudicated", "judge"]


class InfrastructureError(RuntimeError):
    """An experiment failed after its inputs and execution claim were saved."""


class InvalidBenchmark(ValueError):
    """A labeled objective control contradicts the configured grading contract."""


def validated_controls(tasks: list[Task]) -> Data:
    audit = control_report(tasks)
    failed = [case for case in audit["cases"] if case["status"] in ("mismatch", "error")]
    if failed:
        case = failed[0]
        raise InvalidBenchmark(
            f"Task {case['task_id']} failed its {case['control']} control; expected {case['expected']}, observed {case['observed']}"
        )
    return audit


class Conflict(ValueError):
    """The requested operation conflicts with the persisted state."""


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(default="Development comparison", min_length=1, max_length=120)
    split: Literal["development", "heldout"] = "development"
    a: providers.ProviderSpec = Field(
        default_factory=lambda: providers.ProviderSpec(provider="fixture", model="baseline")
    )
    b: providers.ProviderSpec = Field(
        default_factory=lambda: providers.ProviderSpec(provider="fixture", model="candidate")
    )
    task_ids: list[str] = Field(default_factory=list, max_length=100)
    seed: int = Field(default=17, ge=0, le=2**32 - 1)
    concurrency: int = Field(default=2, ge=1, le=8)
    max_requests: int = Field(default=120, ge=1, le=2000)
    budget_usd: Decimal = Field(default=Decimal(0), ge=0, le=10000, decimal_places=8)

    @model_validator(mode="after")
    def unique_ids(self):
        if self.split == "heldout" and "name" not in self.model_fields_set:
            self.name = "Held-out comparison"
        if any(s.provider == "fixture" and s.model == "judge" for s in (self.a, self.b)):
            raise ValueError("The judge fixture is reserved for review")
        if len(set(self.task_ids)) != len(self.task_ids):
            raise ValueError("task_ids contains duplicates")
        return self


def now() -> datetime:
    return datetime.now(UTC)


def create(engine: Engine, config: Config, *, dataset_root: Path | None = None) -> str:
    """Snapshot a bundled dataset or an operator-selected, manifest-validated directory."""
    available = load_tasks() if dataset_root is None else load_tasks(dataset_root)
    tasks = [
        t
        for t in available
        if t.split == config.split and (not config.task_ids or t.id in config.task_ids)
    ]
    if not tasks or set(config.task_ids) - {t.id for t in tasks}:
        raise ValueError("Unknown task or split mismatch")
    attempts, cost = estimate([config.a, config.b], len(tasks))
    check_limits(config, attempts, cost)
    controls = validated_controls(tasks)
    git = (
        subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False
        )
        if shutil.which("git")
        else None
    )
    provenance = {
        "dataset_version": tasks[0].version,
        "dataset_sha256": dataset_checksum()
        if dataset_root is None
        else dataset_checksum(dataset_root),
        "git_commit": git.stdout.strip() if git and git.returncode == 0 else None,
        "rubric_version": tasks[0].version,
        **evaluation_versions(),
        "provider_sha256": digest("app/providers.py"),
        "lock_sha256": digest(
            "evalforge/resolution.lock"
            if (ROOT / "evalforge/resolution.lock").is_file()
            else "uv.lock"
        ),
        "mode": "offline fixture demonstration"
        if config.a.provider == config.b.provider == "fixture"
        else "mixed fixture and live"
        if "fixture" in (config.a.provider, config.b.provider)
        else "live provider",
    }
    rid = str(uuid4())
    with engine.begin() as conn:
        conn.execute(
            insert(runs).values(
                id=rid,
                created=now(),
                status="created",
                config=config.model_dump(mode="json"),
                tasks=[t.model_dump(mode="json") for t in tasks],
                provenance=provenance,
                requests=0,
                reserved_usd=0,
            )
        )
        conn.execute(
            insert(events).values(
                id=str(uuid4()),
                run_id=rid,
                task_id="*",
                kind="controls",
                data=controls,
                created=now(),
            )
        )
    return rid


def digest(relative: str) -> str:
    return hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()


def evaluation_versions() -> Data:
    return {
        "verifier_sha256": hashlib.sha256(
            (
                digest("app/verifiers.py") + digest("app/numbers.py") + digest("app/benchmark.py")
            ).encode()
        ).hexdigest(),
        "assessment_sha256": digest("app/assessment.py"),
    }


def estimate(specs: list[providers.ProviderSpec], count: int) -> tuple[int, Decimal]:
    attempts = sum(1 if s.provider == "fixture" else s.max_retries + 1 for s in specs)
    return attempts * count, sum((providers.reserve_cost(s) for s in specs), Decimal(0)) * count


def check_limits(config, attempts, cost):
    if attempts > config.max_requests or cost > config.budget_usd:
        raise ValueError("Requested operations exceed the configured attempt or spending limit")


def get_run(engine: Engine, rid: str) -> Data:
    with engine.connect() as conn:
        row = conn.execute(select(runs).where(runs.c.id == rid)).mappings().one_or_none()
    if row is None:
        raise KeyError("Unknown experiment")
    return dict(row)


def list_runs(engine: Engine) -> list[Data]:
    with engine.connect() as conn:
        return [
            dict(r)
            for r in conn.execute(
                select(
                    runs.c.id, runs.c.created, runs.c.status, runs.c.config, runs.c.provenance
                ).order_by(runs.c.created.desc())
            ).mappings()
        ]


def fixture(task: Task, model: str) -> str:
    # A stable response profile exercises both directions of regression for demonstration.
    bucket = int(hashlib.sha256(task.id.encode()).hexdigest()[:8], 16) % 6
    misses = {0, 1, 2} if model == "baseline" else {2, 3}
    return (
        task.adversaries[0].response
        if bucket in misses
        else task.alternatives[0]
        if model == "candidate"
        else task.reference
    )


def execute(engine: Engine, rid: str) -> Data:
    run = get_run(engine, rid)
    config = Config.model_validate(run["config"])
    if any(run["provenance"].get(k) != v for k, v in evaluation_versions().items()) or run[
        "provenance"
    ]["provider_sha256"] != digest("app/providers.py"):
        raise Conflict("The implementation changed after creation. Create a new experiment")
    tasks = [Task.model_validate(t) for t in run["tasks"]]
    attempts, cost = estimate([config.a, config.b], len(tasks))
    check_limits(config, attempts, cost)
    with engine.begin() as conn:
        changed = conn.execute(
            update(runs)
            .where(runs.c.id == rid, runs.c.status == "created")
            .values(status="running", requests=attempts, reserved_usd=cost)
        )
        if changed.rowcount != 1:
            raise Conflict("Experiment execution has already been claimed")

    def collect(task: Task, spec: providers.ProviderSpec) -> Data:
        return providers.generate(
            spec,
            task,
            fixture_text=fixture(task, spec.model) if spec.provider == "fixture" else None,
        )

    try:
        # Persist generation independently so grading errors cannot destroy the original answer.
        collected: dict[tuple[str, str], Data] = {}
        with ThreadPoolExecutor(max_workers=config.concurrency) as pool:
            jobs = {
                pool.submit(collect, t, spec): (t.id, side)
                for t in tasks
                for side, spec in (("A", config.a), ("B", config.b))
            }
            for job in as_completed(jobs):
                tid, side = jobs[job]
                generation = job.result()
                with engine.begin() as conn:
                    conn.execute(
                        insert(generations).values(
                            run_id=rid, task_id=tid, side=side, data=generation
                        )
                    )
                collected[tid, side] = generation

        for task in tasks:
            graded = []
            for side in ("A", "B"):
                gen = collected[task.id, side]
                checks = verify(task, gen["text"]) if gen["status"] == "ok" else []
                graded.append(
                    {
                        "task_id": task.id,
                        "side": side,
                        "category": task.category,
                        "family": task.family,
                        "generation": gen,
                        "checks": checks,
                        "evaluation": assessment.evaluate(task, gen, checks),
                    }
                )
            a, b = graded
            preference = assessment.compare(task, a, b)
            with engine.begin() as conn:
                for row in (a, b):
                    conn.execute(
                        insert(results).values(
                            run_id=rid, task_id=task.id, side=row["side"], data=row
                        )
                    )
                conn.execute(
                    insert(pairs).values(
                        run_id=rid, task_id=task.id, data={"task_id": task.id, **preference}
                    )
                )
        with engine.begin() as conn:
            conn.execute(update(runs).where(runs.c.id == rid).values(status="complete"))
    except Exception:  # noqa: BLE001 - preserve the run state across adapter and verifier failures
        with engine.begin() as conn:
            conn.execute(
                update(runs)
                .where(runs.c.id == rid)
                .values(
                    status="failed",
                    error="Run interrupted by an infrastructure or evaluation error",
                )
            )
        raise InfrastructureError(
            "Execution stopped. Inspect the experiment status and stored generations"
        ) from None
    return get_run(engine, rid)


def report(engine: Engine, rid: str, basis: Basis = "recorded") -> Data:
    run = get_run(engine, rid)
    with engine.connect() as conn:
        rows = list(
            conn.scalars(
                select(results.c.data)
                .where(results.c.run_id == rid)
                .order_by(results.c.task_id, results.c.side)
            )
        )
        comparisons = list(
            conn.scalars(
                select(pairs.c.data).where(pairs.c.run_id == rid).order_by(pairs.c.task_id)
            )
        )
        notes = [
            dict(n)
            for n in conn.execute(
                select(events).where(events.c.run_id == rid).order_by(events.c.created, events.c.id)
            ).mappings()
        ]
        reviews = [
            {"task_id": r.task_id, "reviewer": r.reviewer, **r.submission}
            for r in conn.execute(
                select(assignments).where(
                    assignments.c.run_id == rid, assignments.c.submission.is_not(None)
                )
            )
        ]
    applied: dict[str, str] = {}
    if basis != "recorded":
        kind = "resolution" if basis == "adjudicated" else "llm_judge"
        latest = {n["task_id"]: n for n in notes if n["kind"] == kind}
        for row in rows:
            item = latest.get(row["task_id"])
            if item and (basis == "adjudicated" or item["data"]["status"] == "assessed"):
                row["evaluation"] = item["data"]["evaluations"][row["side"]]
                row["assessment_event_id"] = item["id"]
                applied[row["task_id"]] = item["id"]
        for i, pair in enumerate(comparisons):
            tid = pair["task_id"]
            if tid in applied:
                source = latest[tid]["data"]
                comparisons[i] = {
                    **(source["pair"] if basis == "adjudicated" else source["rubric_pair"]),
                    "assessment_event_id": applied[tid],
                }
    controls: Data = next((n["data"] for n in notes if n["kind"] == "controls"), {})
    return {
        **run,
        "rows": rows,
        "pairs": comparisons,
        "basis": basis,
        "applied_events": applied,
        "annotations": [n for n in notes if n["kind"] != "controls"],
        "reviews": reviews,
        "agreement": assessment.agreement(reviews),
        "metrics": assessment.metrics(rows, comparisons, run["config"]["seed"]),
        "controls": controls,
    }


def task_pair(engine: Engine, rid: str, tid: str):
    run = get_run(engine, rid)
    task = next((Task.model_validate(t) for t in run["tasks"] if t["id"] == tid), None)
    if task is None:
        raise KeyError("Unknown task for this experiment")
    with engine.connect() as conn:
        rows = list(
            conn.scalars(
                select(results.c.data)
                .where(results.c.run_id == rid, results.c.task_id == tid)
                .order_by(results.c.side)
            )
        )
    if len(rows) != 2 or any(r["generation"]["status"] != "ok" for r in rows):
        raise Conflict("Two complete responses are required for review")
    return task, rows, run


def blind(engine: Engine, rid: str, tid: str, reviewer: str) -> Data:
    task, rows, _ = task_pair(engine, rid, tid)
    where = (
        assignments.c.run_id == rid,
        assignments.c.task_id == tid,
        assignments.c.reviewer == reviewer,
    )
    try:
        with engine.begin() as conn:
            if not conn.scalar(select(assignments.c.token).where(*where)):
                conn.execute(
                    insert(assignments).values(
                        token=str(uuid4()),
                        run_id=rid,
                        task_id=tid,
                        reviewer=reviewer,
                        first=secrets.choice(("A", "B")),
                    )
                )
    except IntegrityError:
        pass  # A concurrent opener may already have acquired this reviewer's assignment.
    with engine.connect() as conn:
        item = conn.execute(select(assignments).where(*where)).mappings().one()
    if item["first"] == "B":
        rows.reverse()
    return {
        "token": item["token"],
        "task_id": tid,
        "prompt": task.prompt,
        "reference": task.reference,
        "criteria": [c.model_dump(mode="json") for c in task.criteria],
        "submitted": item["submission"] is not None,
        "A": rows[0]["generation"]["text"],
        "B": rows[1]["generation"]["text"],
    }


def submit(engine: Engine, token: str, review: assessment.Review) -> None:
    with engine.connect() as conn:
        item = (
            conn.execute(select(assignments).where(assignments.c.token == token))
            .mappings()
            .one_or_none()
        )
    if item is None:
        raise KeyError("Unknown review assignment")
    task, rows, _ = task_pair(engine, item["run_id"], item["task_id"])
    if item["first"] == "B":
        rows.reverse()
    assessment.validate_review(
        task, rows[0]["generation"]["text"], rows[1]["generation"]["text"], review
    )
    data = review.model_dump(mode="json")
    if item["first"] == "B":
        data["assessments"]["A"], data["assessments"]["B"] = (
            data["assessments"]["B"],
            data["assessments"]["A"],
        )
        data["preference"] = {"A": "B", "B": "A"}.get(data["preference"], data["preference"])
    data["displayed_first"] = item["first"]
    with engine.begin() as conn:
        changed = conn.execute(
            update(assignments)
            .where(assignments.c.token == token, assignments.c.submission.is_(None))
            .values(submission=data)
        )
        if changed.rowcount != 1:
            raise Conflict("This assignment already has a submission")


def annotate(engine: Engine, rid: str, tid: str, kind: str, data: Data) -> Data:
    with engine.begin() as conn:
        conn.execute(
            insert(events).values(
                id=str(uuid4()), run_id=rid, task_id=tid, kind=kind, data=data, created=now()
            )
        )
    return data


def resolve(engine: Engine, rid: str, tid: str, reviewer: str, reason: str) -> Data:
    task, rows, _ = task_pair(engine, rid, tid)
    with engine.connect() as conn:
        data = conn.scalar(
            select(assignments.c.submission).where(
                assignments.c.run_id == rid,
                assignments.c.task_id == tid,
                assignments.c.reviewer == reviewer,
            )
        )
    if not data or data["uncertain"] or data["preference"] == "insufficient":
        raise Conflict("Resolution requires a completed, sufficiently certain review")
    for row in rows:
        row["evaluation"] = assessment.evaluate(
            task, row["generation"], row["checks"], ratings=data["assessments"][row["side"]]
        )
    return annotate(
        engine,
        rid,
        tid,
        "resolution",
        {
            "selected_reviewer": reviewer,
            "reason": reason,
            "human_preference": data["preference"],
            "pair": assessment.compare(task, *rows),
            "evaluations": {r["side"]: r["evaluation"] for r in rows},
        },
    )


def judge(engine: Engine, rid: str, tid: str, spec: providers.ProviderSpec) -> Data:
    task, rows, run = task_pair(engine, rid, tid)
    config = Config.model_validate(run["config"])
    attempts, cost = estimate([spec], 2)
    with engine.begin() as conn:
        changed = conn.execute(
            update(runs)
            .where(
                runs.c.id == rid,
                runs.c.status == "complete",
                runs.c.requests + attempts <= config.max_requests,
                runs.c.reserved_usd + cost <= config.budget_usd,
            )
            .values(requests=runs.c.requests + attempts, reserved_usd=runs.c.reserved_usd + cost)
        )
        if changed.rowcount != 1:
            raise Conflict("Judge exceeds the remaining experiment budget or run is incomplete")
    data = judge_pair(
        spec,
        task,
        rows[0]["generation"]["text"],
        rows[1]["generation"]["text"],
        candidate_models=(
            config.a.model,
            config.b.model,
            rows[0]["generation"]["model"],
            rows[1]["generation"]["model"],
        ),
    )
    if data["status"] == "assessed":
        review = assessment.Review.model_validate(data["review"])
        for row, ratings in zip(rows, [review.assessments.A, review.assessments.B], strict=True):
            row["evaluation"] = assessment.evaluate(task, row["generation"], row["checks"], ratings)
        data["rubric_pair"] = assessment.compare(task, *rows)
        data["evaluations"] = {r["side"]: r["evaluation"] for r in rows}
        if data["preference"] != data["rubric_pair"]["preference"]:
            data.update(
                status="review_required",
                reason="Judge preference conflicts with the verified rubric",
            )
    return annotate(engine, rid, tid, "llm_judge", data)


def regression(
    engine: Engine,
    baseline: str,
    candidate: str,
    base_side: str,
    cand_side: str,
    basis: Basis = "recorded",
) -> Data:
    a, b = (get_run(engine, r) for r in (baseline, candidate))
    keys = ("dataset_sha256", "rubric_version", "verifier_sha256", "assessment_sha256")
    if any(a["provenance"][k] != b["provenance"][k] for k in keys) or a["tasks"] != b["tasks"]:
        raise Conflict("Compared experiments need identical task snapshots and grading versions")
    if any(run["status"] != "complete" for run in (a, b)):
        raise Conflict("Both experiments must be complete")

    left, right = (report(engine, r, basis) for r in (baseline, candidate))
    paired = assessment.regression(
        [r for r in left["rows"] if r["side"] == base_side],
        [r for r in right["rows"] if r["side"] == cand_side],
        a["config"]["seed"],
    )
    return {
        **paired,
        "basis": basis,
        "baseline_events": left["applied_events"],
        "candidate_events": right["applied_events"],
    }
