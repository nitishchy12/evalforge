"""Relational keys enforce run, response and independent-review identity."""

import os

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy.engine import Engine

from app.access import state_directory

schema = MetaData()
runs = Table(
    "experiments",
    schema,
    Column("id", String(36), primary_key=True),
    Column("created", DateTime(timezone=True), nullable=False),
    Column("status", String(16), nullable=False),
    Column("config", JSON, nullable=False),
    Column("provenance", JSON, nullable=False),
    Column("tasks", JSON, nullable=False),
    Column("error", String(200)),
    Column("requests", Integer, nullable=False),
    Column("reserved_usd", Numeric(18, 8), nullable=False),
)
generations = Table(
    "generations",
    schema,
    Column("run_id", ForeignKey(runs.c.id), primary_key=True),
    Column("task_id", String, primary_key=True),
    Column("side", String(1), primary_key=True),
    Column("data", JSON, nullable=False),
)
results = Table(
    "responses",
    schema,
    Column("run_id", ForeignKey(runs.c.id), primary_key=True),
    Column("task_id", String, primary_key=True),
    Column("side", String(1), primary_key=True),
    Column("data", JSON, nullable=False),
)
pairs = Table(
    "comparisons",
    schema,
    Column("run_id", ForeignKey(runs.c.id), primary_key=True),
    Column("task_id", String, primary_key=True),
    Column("data", JSON, nullable=False),
)
assignments = Table(
    "assignments",
    schema,
    Column("token", String(36), primary_key=True),
    Column("run_id", ForeignKey(runs.c.id), nullable=False),
    Column("task_id", String, nullable=False),
    Column("reviewer", String, nullable=False),
    Column("first", String(1), nullable=False),
    Column("submission", JSON(none_as_null=True)),
    UniqueConstraint("run_id", "task_id", "reviewer"),
)
events = Table(
    "annotations",
    schema,
    Column("id", String(36), primary_key=True),
    Column("run_id", ForeignKey(runs.c.id), nullable=False),
    Column("task_id", String, nullable=False),
    Column("kind", String, nullable=False),
    Column("data", JSON, nullable=False),
    Column("created", DateTime(timezone=True), nullable=False),
)


def database(url: str | None = None) -> Engine:
    if url is None:
        url = os.getenv("EVALFORGE_DATABASE_URL")
    if not url or url == "sqlite:///var/evalforge.db":
        state_directory()
        url = "sqlite:///var/evalforge.db"
    engine = create_engine(url, hide_parameters=True, pool_pre_ping=True)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def configure(connection, record):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=10000")

    schema.create_all(engine)
    return engine
