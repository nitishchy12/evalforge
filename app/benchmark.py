"""Validated task definitions and versioned, family-disjoint dataset loading."""

from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import date
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

ROOT = Path(__file__).resolve().parents[1] / "benchmarks"
Nonempty = Annotated[str, Field(min_length=1)]
Strings = Annotated[list[Nonempty], Field(min_length=1)]
Split = Literal["development", "heldout"]
Category = Literal[
    "mathematics", "software_engineering", "instruction_following", "logic", "evidence_analysis"
]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CreditText(Record):
    kind: Literal["exact", "normalized"]
    accepted: Strings


class Numeric(Record):
    kind: Literal["numeric"]
    value: Nonempty
    absolute: Nonempty = "0"
    relative: Nonempty = "0"

    @model_validator(mode="after")
    def valid_numbers(self) -> Self:
        from .numbers import rational

        rational(self.value)
        if min(rational(self.absolute), rational(self.relative)) < 0:
            raise ValueError("tolerances must be nonnegative")
        return self


class ObjectShape(Record):
    """A safe subset of JSON Schema for the flat records used in this release."""

    kind: Literal["json_schema"]
    fields: dict[
        Nonempty, Literal["string", "integer", "number", "array", "boolean", "object", "null"]
    ] = Field(min_length=1)
    additional: bool = False


class Structured(Record):
    kind: Literal["structured"]
    field: str | None = None
    accepted: list[JsonValue] = Field(min_length=1)


class WordCount(Record):
    kind: Literal["word_count"]
    low: int = Field(ge=0)
    high: int = Field(ge=0)

    @model_validator(mode="after")
    def valid_range(self) -> Self:
        if self.low > self.high:
            raise ValueError("inverted word-count range")
        return self


class Content(Record):
    kind: Literal["required", "forbidden"]
    terms: Strings


class Program(Record):
    kind: Literal["program"]
    cases: dict[int, int] = Field(min_length=1, max_length=100)


Check = Annotated[
    CreditText | Numeric | ObjectShape | Structured | WordCount | Content | Program,
    Field(discriminator="kind"),
]


class Criterion(Record):
    id: Nonempty
    description: Nonempty
    basis: Nonempty
    weight: float = Field(gt=0, le=1)
    critical: bool
    kind: Literal["objective", "semantic"]
    anchors: dict[str, Nonempty]
    check: Check | None = None

    @model_validator(mode="after")
    def check_rubric(self) -> Self:
        if set(self.anchors) != {"0", "1", "2"}:
            raise ValueError("three scoring anchors required")
        if (self.kind == "objective") != (self.check is not None):
            raise ValueError("objective criteria require a deterministic check")
        return self


class Adversary(Record):
    response: Nonempty
    target: Nonempty
    reason: Nonempty


class Task(Record):
    id: Annotated[str, Field(pattern=r"^[a-z][a-z0-9-]{1,63}$")]
    version: Nonempty
    category: Category
    family: Nonempty
    split: Split
    difficulty: Literal["introductory", "intermediate", "advanced"]
    prompt: Nonempty
    requests: Strings
    constraints: Strings
    expectations: Strings
    reference: Nonempty
    reference_explanation: Nonempty
    alternatives: Strings
    criteria: list[Criterion] = Field(min_length=1)
    adversaries: list[Adversary] = Field(min_length=1)
    common_mistakes: Strings
    sources: list[str]
    created: date
    revised: date

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if not self.reference.strip() or self.revised < self.created:
            raise ValueError("blank reference or inconsistent revision date")
        ids = {c.id for c in self.criteria}
        if len(ids) != len(self.criteria):
            raise ValueError("duplicate criterion ID")
        if not math.isclose(sum(c.weight for c in self.criteria), 1, rel_tol=0, abs_tol=1e-9):
            raise ValueError("criterion weights must sum to one")
        if any(a.target not in ids for a in self.adversaries):
            raise ValueError("unknown adversarial target")
        if not any(c.kind == "objective" for c in self.criteria):
            raise ValueError("at least one objective control required")
        bases = self.requests + self.constraints + self.expectations
        if any(c.basis not in bases for c in self.criteria):
            raise ValueError("criterion lacks traceable basis")
        if any(x not in self.prompt for x in self.requests + self.constraints):
            raise ValueError("requests and constraints must appear in the transmitted prompt")
        return self


def validate_registry(tasks: list[Task]) -> None:
    families: dict[str, str] = {}
    ids: set[str] = set()
    prompts: set[str] = set()
    split_tokens: list[tuple[str, set[str]]] = []
    for task in tasks:
        normalized = " ".join(task.prompt.casefold().split())
        if task.id in ids or normalized in prompts:
            raise ValueError(f"duplicate task ID or prompt: {task.id}")
        if families.setdefault(task.family, task.split) != task.split:
            raise ValueError(f"family crosses split: {task.family}")
        tokens = set(re.findall(r"\w+", normalized))
        for split, previous in split_tokens:
            if split != task.split and len(tokens & previous) > 0.82 * len(tokens | previous):
                raise ValueError(f"possible cross-split near duplicate: {task.id}")
        split_tokens.append((task.split, tokens))
        ids.add(task.id)
        prompts.add(normalized)


def load_tasks(root: Path = ROOT) -> list[Task]:
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    tasks: list[Task] = []
    for split in ("development", "heldout"):
        path = root / split / "tasks.json"
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != manifest["sha256"][split]:
            raise ValueError(f"dataset checksum mismatch for {split}")
        group = [Task.model_validate(obj) for obj in json.loads(data)]
        if any(task.split != split or task.version != manifest["version"] for task in group):
            raise ValueError(f"inconsistent split or version in {path}")
        if len(group) != manifest["counts"][split]:
            raise ValueError(f"unexpected task count in {path}")
        tasks.extend(group)
    validate_registry(tasks)
    return tasks


def dataset_checksum(root: Path = ROOT) -> str:
    # Hash the source bytes as well as the manifest; independent of filesystem ordering.
    digest = hashlib.sha256()
    for name in ("manifest.json", "development/tasks.json", "heldout/tasks.json"):
        digest.update(hashlib.sha256((root / name).read_bytes()).digest())
    return digest.hexdigest()
