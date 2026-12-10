import hashlib
import json

from evalforge import Config, create, database, execute, load_tasks, report


def test_custom_dataset_uses_frozen_inputs(tmp_path):
    group = load_tasks()
    manifest = {"version": "custom", "counts": {}, "sha256": {}}
    for split in ("development", "heldout"):
        sample = next(t for t in group if t.split == split)
        data = sample.model_dump(mode="json")
        data.update(version="custom", id=f"custom-{split}")
        raw = json.dumps([data]).encode()
        folder = tmp_path / split
        folder.mkdir()
        (folder / "tasks.json").write_bytes(raw)
        manifest["counts"][split] = 1
        manifest["sha256"][split] = hashlib.sha256(raw).hexdigest()
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    engine = database(f"sqlite:///{tmp_path}/data.db")
    try:
        rid = create(engine, Config(), dataset_root=tmp_path)
        (tmp_path / "manifest.json").unlink()
        execute(engine, rid)
        result = report(engine, rid)
        assert result["provenance"]["dataset_version"] == "custom"
        assert [t["id"] for t in result["tasks"]] == ["custom-development"]
    finally:
        engine.dispose()
