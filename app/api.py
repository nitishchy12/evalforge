"""Local experiment and review API. Structured errors omit provider secrets and SQL."""

import secrets
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import experiments as ex
from app import preferences
from app.access import owner_token, validate_token
from app.assessment import Review
from app.benchmark import Task, dataset_checksum, load_tasks
from app.lab_api import router as lab_router
from app.providers import ProviderSpec
from app.reporting import export
from app.review_queue import router as review_router
from app.storage import database, generations, results

Data = dict[str, Any]
Name = Annotated[str, Field(min_length=1, max_length=100, pattern=r"^\S(?:.*\S)?$")]
Reason = Annotated[str, Field(min_length=1, max_length=4000, pattern=r"\S")]
Side = Literal["A", "B"]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Reviewer(Model):
    reviewer: Name


class Resolution(Reviewer):
    reason: Reason


class Decision(Model):
    baseline: str
    candidate: str
    base_side: Side = "A"
    cand_side: Side = "B"
    basis: ex.Basis = "recorded"
    decision: Literal["retain", "reject", "defer"]
    reason: Reason


class RunSummary(BaseModel):
    id: str
    created: datetime
    status: Literal["created", "running", "complete", "failed"]
    config: ex.Config
    provenance: Data


class Run(RunSummary):
    tasks: list[Task]
    error: str | None
    requests: int
    reserved_usd: float


class EvaluationReport(Run):
    basis: ex.Basis
    applied_events: dict[str, str]
    rows: list[Data]
    pairs: list[Data]
    annotations: list[Data]
    reviews: list[Data]
    agreement: Data
    metrics: Data
    controls: Data


class BlindForm(BaseModel):
    token: str
    task_id: str
    prompt: str
    reference: str
    criteria: list[Data]
    submitted: bool
    A: str
    B: str


bearer = HTTPBearer(auto_error=False, scheme_name="Local owner token")


def authorize(
    request: Request, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> None:
    if request.url.path == "/health":
        return
    if credentials is None or not secrets.compare_digest(
        credentials.credentials.encode(), request.app.state.access_token.encode()
    ):
        raise HTTPException(
            status_code=401,
            detail="A valid local owner token is required",
            headers={"WWW-Authenticate": "Bearer"},
        )


def make_app(engine: Engine | None = None, *, access_token: str | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(api: FastAPI):
        api.state.access_token = (
            validate_token(access_token) if access_token is not None else owner_token()
        )
        api.state.db = engine if engine is not None else database()
        try:
            yield
        finally:
            if engine is None:
                api.state.db.dispose()

    api = FastAPI(
        title="EvalForge", version="1.1.1", lifespan=lifespan, dependencies=[Depends(authorize)]
    )
    api.include_router(lab_router)
    api.include_router(review_router)
    api.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "api", "testserver", "[::1]"],
    )

    @api.middleware("http")
    async def browser_origin(request: Request, call_next):
        origin = request.headers.get("origin")
        if (
            request.method not in ("GET", "HEAD", "OPTIONS")
            and origin
            and origin != str(request.base_url).rstrip("/")
        ):
            return JSONResponse(
                {"error": "cross_origin", "message": "Cross-origin writes are disabled"},
                status_code=403,
            )
        return await call_next(request)

    @api.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        return JSONResponse(
            {
                "error": "invalid_request",
                "fields": [{"loc": e["loc"], "type": e["type"]} for e in exc.errors()],
            },
            status_code=422,
        )

    @api.exception_handler(KeyError)
    async def missing(request, exc):
        return JSONResponse({"error": "not_found", "message": str(exc.args[0])}, status_code=404)

    @api.exception_handler(ex.InvalidBenchmark)
    async def invalid_benchmark(request, exc):
        return JSONResponse({"error": "invalid_benchmark", "message": str(exc)}, status_code=422)

    @api.exception_handler(ex.Conflict)
    async def conflict(request, exc):
        return JSONResponse({"error": "conflict", "message": str(exc)}, status_code=409)

    @api.exception_handler(ValueError)
    async def invalid(request, exc):
        # Only report domain validation here. Pydantic errors can contain raw inputs.
        message = str(exc) if type(exc) is ValueError else "Invalid configuration or review"
        return JSONResponse({"error": "validation", "message": message}, status_code=422)

    @api.exception_handler(ex.InfrastructureError)
    async def infrastructure_error(request, exc):
        return JSONResponse(
            {"error": "infrastructure_failure", "message": str(exc)}, status_code=500
        )

    @api.exception_handler(SQLAlchemyError)
    async def db_error(request, exc):
        return JSONResponse(
            {"error": "storage_unavailable", "message": "Experiment storage is unavailable"},
            status_code=503,
        )

    @api.get("/health")
    def health() -> dict[str, str]:
        with api.state.db.connect() as conn:
            conn.execute(select(1))
        return {"status": "ok"}

    @api.get("/datasets")
    def datasets() -> list[Data]:
        tasks = load_tasks()
        return [
            {
                "version": tasks[0].version,
                "sha256": dataset_checksum(),
                "tasks": len(tasks),
                "splits": {s: sum(t.split == s for t in tasks) for s in ("development", "heldout")},
            }
        ]

    @api.get("/tasks")
    def tasks(split: Literal["development", "heldout"] = "development") -> list[Task]:
        return [t for t in load_tasks() if t.split == split]

    @api.get("/tasks/{tid}")
    def task(tid: str) -> Task:
        for t in load_tasks():
            if t.id == tid:
                return t
        raise KeyError("Unknown task")

    @api.post("/tasks/validate")
    def validate(task: Task) -> dict[str, str]:
        ex.validated_controls([task])
        return {"id": task.id, "status": "controls_valid"}

    @api.get("/experiments", response_model=list[RunSummary])
    def runs() -> list[Data]:
        return ex.list_runs(api.state.db)

    @api.post("/rubrics/validate", response_model=preferences.Rubric)
    def validate_rubric(body: preferences.Rubric):
        return body

    @api.post("/rubrics", status_code=201, response_model=preferences.Rubric)
    def save_rubric(body: preferences.Rubric):
        preferences.save(api.state.db, body)
        return body

    @api.get("/rubrics")
    def rubrics() -> list[Data]:
        return preferences.listed(api.state.db)

    @api.get("/rubrics/{name}/{version}", response_model=preferences.Rubric)
    def rubric(name: str, version: int):
        return preferences.get(api.state.db, name, version)

    @api.post("/experiments/{rid}/responses/{tid}/{side}/rubrics/{name}/{version}", status_code=201)
    def apply_rubric(
        rid: str, tid: str, side: Side, name: str, version: int, body: preferences.Observation
    ) -> Data:
        definition = preferences.get(api.state.db, name, version)
        generation = raw(rid, tid, side)
        if generation["status"] != "ok":
            raise ex.Conflict("An observed response is required")
        result = preferences.score(definition, body, generation["text"])
        return ex.annotate(
            api.state.db, rid, tid, "rubric_rating", {**body.model_dump(), **result, "side": side}
        )

    @api.post("/experiments", status_code=status.HTTP_201_CREATED, response_model=Run)
    def create(config: ex.Config):
        rid = ex.create(api.state.db, config)
        return ex.get_run(api.state.db, rid)

    @api.post("/experiments/{rid}/execute", response_model=Run)
    def execute(rid: str):
        return ex.execute(api.state.db, rid)

    @api.get("/experiments/{rid}", response_model=Run)
    def run(rid: str):
        return ex.get_run(api.state.db, rid)

    @api.get("/experiments/{rid}/responses/{tid}/{side}")
    def response(rid: str, tid: str, side: Side) -> Data:
        with api.state.db.connect() as conn:
            row = conn.scalar(
                select(results.c.data).where(
                    results.c.run_id == rid, results.c.task_id == tid, results.c.side == side
                )
            )
        if row is None:
            raise KeyError("Unknown response")
        return row

    @api.get("/experiments/{rid}/raw/{tid}/{side}")
    def raw(rid: str, tid: str, side: Side) -> Data:
        with api.state.db.connect() as conn:
            gen = conn.scalar(
                select(generations.c.data).where(
                    generations.c.run_id == rid,
                    generations.c.task_id == tid,
                    generations.c.side == side,
                )
            )
        if gen is None:
            raise KeyError("Unknown generation")
        return gen

    @api.get("/experiments/{rid}/report", response_model=EvaluationReport)
    def report(rid: str, basis: ex.Basis = "recorded"):
        return ex.report(api.state.db, rid, basis)

    @api.get("/experiments/{rid}/results")
    def grades(rid: str) -> list[Data]:
        return ex.report(api.state.db, rid)["rows"]

    @api.get("/experiments/{rid}/pairs")
    def pairs(rid: str) -> list[Data]:
        return ex.report(api.state.db, rid)["pairs"]

    @api.get("/experiments/{rid}/export/{fmt}")
    def download(
        rid: str, fmt: Literal["json", "csv", "md", "html"], basis: ex.Basis = "recorded"
    ) -> Response:
        body, mime = export(ex.report(api.state.db, rid, basis), fmt)
        return Response(
            content=body,
            media_type=mime,
            headers={"Content-Disposition": f'attachment; filename="evalforge-{rid}.{fmt}"'},
        )

    @api.post("/experiments/{rid}/tasks/{tid}/blind", response_model=BlindForm)
    def blind(rid: str, tid: str, body: Reviewer):
        return ex.blind(api.state.db, rid, tid, body.reviewer)

    @api.post("/reviews/{token}", status_code=201)
    def review(token: str, body: Review) -> dict[str, str]:
        ex.submit(api.state.db, token, body)
        return {"status": "recorded"}

    @api.post("/experiments/{rid}/tasks/{tid}/resolve")
    def resolve(rid: str, tid: str, body: Resolution) -> Data:
        return ex.resolve(api.state.db, rid, tid, body.reviewer, body.reason)

    @api.post("/experiments/{rid}/tasks/{tid}/judge")
    def judge(rid: str, tid: str, spec: ProviderSpec) -> Data:
        return ex.judge(api.state.db, rid, tid, spec)

    @api.get("/regression")
    def regression(
        baseline: str,
        candidate: str,
        base_side: Side = "A",
        cand_side: Side = "B",
        basis: ex.Basis = "recorded",
    ) -> Data:
        return ex.regression(api.state.db, baseline, candidate, base_side, cand_side, basis)

    @api.post("/decisions", status_code=201)
    def decide(body: Decision) -> Data:
        evidence = regression(
            body.baseline, body.candidate, body.base_side, body.cand_side, body.basis
        )
        return ex.annotate(
            api.state.db,
            body.candidate,
            "*",
            "decision",
            {**body.model_dump(), "analysis": evidence},
        )

    return api


app = make_app()
