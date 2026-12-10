import json
from typing import get_args

import pytest
from sqlalchemy import func, select

from app.benchmark import load_tasks
from app.providers import ProviderSpec
from app.storage import database, runs
from evalforge.capabilities import CAPABILITIES, require
from evalforge.imports import MAX_BYTES, archives, get_archive, grade_archive, import_archive


def pair(ident="math-draw"):
    task = next(t for t in load_tasks() if t.id == ident)
    return {
        "task_id": ident,
        "prompt": task.prompt,
        "A": {
            "label": "Archived candidate X",
            "source": "Unverified operator transcript page 3",
            "text": task.reference,
        },
        "B": {
            "label": "Archived candidate Y",
            "source": "Unverified operator transcript page 4",
            "text": "1/10",
        },
    }


def test_archive_roundtrip(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Import attempted generation")

    monkeypatch.setattr("app.providers.generate_prompt", forbidden)
    url = f"sqlite:///{tmp_path / 'archive.db'}"
    engine = database(url)
    batch = {"schema_version": 1, "pairs": [pair()]}
    result = import_archive(engine, json.dumps(batch).encode())
    assert import_archive(engine, json.dumps(batch, indent=2).encode()) == result
    assert result["provenance"]["kind"] == "user_supplied_historical_responses"
    assert result["pairs"][0]["comparison"]["preference"] == "A"
    assert result["pairs"][0]["responses"]["B"]["source"] == batch["pairs"][0]["B"]["source"]
    assert result["pairs"][0]["responses"]["A"]["label"] == "Archived candidate X"
    with engine.connect() as c:
        assert c.scalar(select(func.count()).select_from(runs)) == 0
        assert c.scalar(select(func.count()).select_from(archives)) == 1
    engine.dispose()
    reopened = database(url)
    assert get_archive(reopened, result["id"]) == result
    reopened.dispose()


def test_invalid_pair_rolls_back_entire_batch(tmp_path):
    engine = database(f"sqlite:///{tmp_path / 'invalid.db'}")
    get_missing = "nonexistent"
    with pytest.raises(KeyError):
        get_archive(engine, get_missing)
    batch = {"schema_version": 1, "pairs": [pair(), {**pair(), "task_id": "unknown"}]}
    with pytest.raises(ValueError, match="Unknown task"):
        import_archive(engine, json.dumps(batch).encode())
    with engine.connect() as c:
        assert c.scalar(select(func.count()).select_from(archives)) == 0
    engine.dispose()


@pytest.mark.parametrize(
    "change", ["changed-prompt", "duplicate", "invented-metadata", "blank-source", "surrogate"]
)
def test_bad_provenance(change):
    item = pair()
    if change == "changed-prompt":
        item["prompt"] += " Extra."
    elif change == "invented-metadata":
        item["B"]["latency_ms"] = 3
    elif change == "blank-source":
        item["B"]["source"] = " "
    elif change == "surrogate":
        item["A"]["text"] = "\ud800"
    payload = {"schema_version": 1, "pairs": [item, item] if change == "duplicate" else [item]}
    with pytest.raises(ValueError):
        grade_archive(json.dumps(payload).encode())


@pytest.mark.parametrize(
    "payload",
    [b'{"schema_version":1,"schema_version":1}', b"x" * (MAX_BYTES + 1), b"\xff", b"[" * 1200],
)
def test_rejects_ambiguous_oversized_or_invalid_json(payload):
    with pytest.raises(ValueError):
        grade_archive(payload)


def test_registry_is_closed_over_real_adapters():
    assert set(CAPABILITIES) == set(get_args(ProviderSpec.model_fields["provider"].annotation))
    for provider in CAPABILITIES:
        require(provider, ["text"])
        with pytest.raises(ValueError):
            require(provider, ["voice"])
    for provider in ("gemini", "openai", "anthropic", "local"):
        require(provider, ["system_instruction", "token_limit"])
        with pytest.raises(ValueError):
            require(provider, ["offline_replay"])
    require("fixture", ["offline_replay"])
    with pytest.raises(ValueError):
        require("future", [])
    with pytest.raises(TypeError):
        require("openai", "text")
