import pytest
from sqlalchemy import select

from app import experiments
from app.benchmark import Task, load_tasks
from app.storage import database, runs


def test_contradictory_benchmark_fails_before_collection(tmp_path, monkeypatch):
    raw = load_tasks()[0].model_dump()
    raw["criteria"][0]["check"]["value"] = "0"
    task = Task.model_validate(raw)
    monkeypatch.setattr(experiments, "load_tasks", lambda: [task])
    engine = database(f"sqlite:///{tmp_path / 'runs.db'}")
    with pytest.raises(experiments.InvalidBenchmark, match="reference"):
        experiments.create(engine, experiments.Config())
    with engine.connect() as conn:
        assert conn.execute(select(runs)).first() is None
    engine.dispose()


def test_configured_local_default_initializes_private_storage(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("EVALFORGE_DATABASE_URL", "sqlite:///var/evalforge.db")
    database().dispose()
    assert (tmp_path / "var" / "evalforge.db").is_file()
    assert (tmp_path / "var").stat().st_mode & 0o077 == 0
