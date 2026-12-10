import json
import shutil

import pytest
from pydantic import ValidationError

from app.benchmark import ROOT, Criterion, Task, dataset_checksum, load_tasks, validate_registry


def test_registry_distribution_and_integrity():
    tasks = load_tasks()
    categories = {t.category for t in tasks}
    assert len(categories) == 5
    for category in categories:
        group = [t for t in tasks if t.category == category]
        assert len(group) == 6
        assert sum(t.split == "heldout" for t in group) == 2
    assert len({t.id for t in tasks}) == len(tasks) == 30
    assert len(dataset_checksum()) == 64


def test_checksum_detects_content_change(tmp_path):
    root = tmp_path / "benchmarks"
    shutil.copytree(ROOT, root)
    original = dataset_checksum(root)
    p = root / "development/tasks.json"
    p.write_bytes(p.read_bytes() + b" ")
    assert dataset_checksum(root) != original
    with pytest.raises(ValueError, match="checksum"):
        load_tasks(root)


@pytest.mark.parametrize(
    "change",
    [
        {"reference": " "},
        {"reference": None},
        {"version": ""},
        {"constraints": ["Private constraint"]},
        {"alternatives": []},
        {"revised": "2000-01-01"},
    ],
)
def test_task_validation(change):
    data = load_tasks()[0].model_dump()
    with pytest.raises(ValidationError):
        Task.model_validate({**data, **change})


def test_criterion_consistency():
    data = load_tasks()[0].criteria[0].model_dump()
    for delta in [
        {"anchors": {"2": "good"}},
        {"check": None},
        {"kind": "semantic"},
        {"weight": float("nan")},
        {"weight": 0},
        {"check": {"kind": "required", "terms": []}},
        {"check": {"kind": "numeric", "value": "8/0"}},
        {"check": {"kind": "numeric", "value": "8", "relative": "-1"}},
        {"check": {"kind": "word_count", "low": 3, "high": 2}},
        {"check": {"kind": "json_schema", "fields": {"a": "nonsense"}}},
    ]:
        with pytest.raises(ValidationError):
            Criterion.model_validate({**data, **delta})


def test_task_consistency():
    task = load_tasks()[0].model_dump()
    crit = task["criteria"][0]
    for delta in [
        {"criteria": [crit, crit]},
        {"criteria": [{**crit, "weight": 0.7}]},
        {"criteria": [{**crit, "basis": "Invisible basis"}]},
        {"adversaries": [{**task["adversaries"][0], "target": "absent"}]},
        {"criteria": [{**crit, "kind": "semantic", "check": None}]},
    ]:
        with pytest.raises(ValidationError):
            Task.model_validate({**task, **delta})


def test_family_and_near_duplicate_protection():
    t = load_tasks()[0]
    with pytest.raises(ValueError, match="duplicate task"):
        validate_registry([t, t])
    twin = t.model_copy(
        update={"id": "copy", "split": "heldout", "prompt": t.prompt + " Clarification."}
    )
    with pytest.raises(ValueError, match="family"):
        validate_registry([t, twin])
    with pytest.raises(ValueError, match="near duplicate"):
        validate_registry([t, twin.model_copy(update={"family": "unrelated"})])


@pytest.mark.parametrize("field,key", [("version", None), ("counts", "development")])
def test_manifest_consistency(tmp_path, field, key):
    root = tmp_path / "benchmarks"
    shutil.copytree(ROOT, root)
    p = root / "manifest.json"
    data = json.loads(p.read_text())
    if key:
        data[field][key] = 123
    else:
        data[field] = "1.2.3"
    p.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="version|count"):
        load_tasks(root)
