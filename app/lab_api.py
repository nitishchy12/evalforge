"""Offline lab catalog and grading interface; authentication is inherited from the app."""

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from app.extensions import list_extensions
from app.lab_records import read_submission, run_submission
from app.labs import ROOT, grade_lab, list_labs

router = APIRouter(prefix="/labs", tags=["offline labs"])


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    response: str = Field(max_length=8192)


@router.get("")
def catalog():
    return list_labs()


@router.get("/experimental")
def experimental():
    return list_extensions()


@router.post("/{task}/submissions", status_code=201)
def record(task: str, submission: Submission, request: Request):
    return run_submission(request.app.state.db, task, submission.response)


@router.get("/submissions/{record_id}")
def retrieve(record_id: str, request: Request):
    return read_submission(request.app.state.db, record_id)


@router.get("/{task}/assets/{name}")
def asset(task: str, name: str):
    for spec in list_labs():
        if spec["id"] == task and name in spec["assets"]:
            return FileResponse(ROOT / name, headers={"X-Content-Type-Options": "nosniff"})
    raise KeyError("Unknown lab asset")


@router.post("/{task}/grade")
def grade(task: str, submission: Submission):
    return grade_lab(task, submission.response)
