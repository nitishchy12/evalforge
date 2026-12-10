"""Versioned human-authored pointwise rubrics, independent of automated task grades."""

import math
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import JSON, Column, Integer, String, Table, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

from app import experiments
from app.storage import schema

Identifier = Annotated[str, Field(pattern=r"^[a-z][a-z0-9-]{0,63}$")]
Text = Annotated[str, Field(min_length=1, max_length=2000)]
versions = Table(
    "rubric_versions",
    schema,
    Column("name", String(64), primary_key=True),
    Column("version", Integer, primary_key=True),
    Column("definition", JSON, nullable=False),
)


class Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, str_strip_whitespace=True, allow_inf_nan=False
    )


class Dimension(Strict):
    id: Identifier
    description: Text
    kind: Literal["binary", "ordinal", "numeric"]
    maximum: int = Field(ge=1, le=100)
    weight: float = Field(gt=0, le=1)
    anchors: dict[str, Text] = Field(min_length=2, max_length=101)
    required: bool = True
    critical: bool = False
    evidence_required: bool = True

    @model_validator(mode="after")
    def valid_scale(self) -> Self:
        if self.kind == "binary" and self.maximum != 1:
            raise ValueError("Binary scales require a maximum of one")
        levels = set(range(self.maximum + 1)) if self.kind == "ordinal" else {0, self.maximum}
        if set(self.anchors) != {str(i) for i in levels}:
            raise ValueError("Provide both endpoint anchors and each intermediate ordinal anchor")
        if self.critical and not self.required:
            raise ValueError("Critical dimensions must be required")
        return self


class Rubric(Strict):
    name: Identifier
    version: int = Field(ge=1, le=2147483647)
    aggregation: Literal["weighted_mean"] = "weighted_mean"
    criteria: list[Dimension] = Field(min_length=1, max_length=32)

    @model_validator(mode="after")
    def valid_weights(self) -> Self:
        if len({c.id for c in self.criteria}) != len(self.criteria):
            raise ValueError("Criterion identifiers must be unique")
        if not math.isclose(math.fsum(c.weight for c in self.criteria), 1, rel_tol=0, abs_tol=1e-9):
            raise ValueError("Criterion weights must sum to one")
        return self


class Rating(Strict):
    score: float | None
    evidence: Text | None = None


class Observation(Strict):
    reviewer: Annotated[str, Field(min_length=1, max_length=100)]
    ratings: dict[Identifier, Rating] = Field(min_length=1, max_length=32)


def save(engine: Engine, rubric: Rubric) -> None:
    try:
        with engine.begin() as conn:
            conn.execute(
                versions.insert().values(
                    name=rubric.name, version=rubric.version, definition=rubric.model_dump()
                )
            )
    except IntegrityError as exc:
        raise experiments.Conflict("This rubric version already exists") from exc


def listed(engine: Engine) -> list[dict]:
    with engine.connect() as conn:
        return [
            dict(row)
            for row in conn.execute(
                select(versions.c.name, versions.c.version).order_by(
                    versions.c.name, versions.c.version
                )
            ).mappings()
        ]


def get(engine: Engine, name: str, version: int) -> Rubric:
    with engine.connect() as conn:
        data = conn.scalar(
            select(versions.c.definition).where(
                versions.c.name == name, versions.c.version == version
            )
        )
    if data is None:
        raise KeyError("Unknown rubric version")
    return Rubric.model_validate(data)


def score(rubric: Rubric, observation: Observation, response: str) -> dict:
    if set(observation.ratings) != {c.id for c in rubric.criteria}:
        raise ValueError(
            "Rate each criterion once, using null for an inapplicable optional criterion"
        )
    applicable_weight = total = 0.0
    gates = []
    for criterion in rubric.criteria:
        rating = observation.ratings[criterion.id]
        value = rating.score
        if value is None:
            if criterion.required:
                raise ValueError(f"{criterion.id} requires a score")
            continue
        if not 0 <= value <= criterion.maximum or (
            criterion.kind != "numeric" and not value.is_integer()
        ):
            raise ValueError(f"{criterion.id} score is outside the declared scale")
        if (criterion.evidence_required or rating.evidence is not None) and (
            not rating.evidence or rating.evidence not in response
        ):
            raise ValueError(f"{criterion.id} needs a verbatim quote from the evaluated response")
        applicable_weight += criterion.weight
        total += criterion.weight * value / criterion.maximum
        if criterion.critical and value == 0:
            gates.append(criterion.id)
    return {
        "rubric": rubric.name,
        "version": rubric.version,
        "score": (0 if gates else total / applicable_weight) if applicable_weight else None,
        "critical_failures": gates,
        "applicable_weight": applicable_weight,
    }
