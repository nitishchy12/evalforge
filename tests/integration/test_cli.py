"""Exercise the command entry point, including evidence preservation on repeated runs."""

import csv
import json
import sys

import pytest

from app import cli


def test_demo_repeat_creates_fresh_exports(monkeypatch, tmp_path, capsys):
    db_url = f"sqlite:///{tmp_path / 'qa.db'}"
    monkeypatch.setenv("EVALFORGE_DATABASE_URL", db_url)
    monkeypatch.setattr(sys, "argv", ["evalforge", "demo", "--output", str(tmp_path / "runs")])
    cli.main()
    first = json.loads(capsys.readouterr().out)
    directory = tmp_path / "runs" / first["id"]
    contents = {f.name: f.read_bytes() for f in directory.iterdir()}
    assert set(contents) == {"experiment.json", "experiment.md", "experiment.csv"}
    assert first["pairs"] == 20 and first["rows"] == 40
    data = json.loads(contents["experiment.json"])
    assert data["id"] == first["id"]
    assert data["provenance"]["mode"] == "offline fixture demonstration"
    with (directory / "experiment.csv").open(newline="") as fp:
        assert len(list(csv.DictReader(fp))) == first["rows"]
    cli.main()
    second = json.loads(capsys.readouterr().out)
    assert first["id"] != second["id"]
    assert {f.name: f.read_bytes() for f in directory.iterdir()} == contents


def test_audit_labels_and_protects_existing_record(monkeypatch, tmp_path, capsys):
    target = tmp_path / "audit.json"
    monkeypatch.setattr(sys, "argv", ["evalforge", "audit", "--output", str(target)])
    cli.main()
    summary = json.loads(capsys.readouterr().out)
    stored = json.loads(target.read_text())
    assert (
        summary["positives"] == stored["positives"] and summary["negatives"] == stored["negatives"]
    )
    assert stored["positives"] >= 60 and stored["negatives"] >= 30
    assert len({case["task_id"] for case in stored["cases"]}) == 30
    assert summary["errors"] == 0 and summary["false_positives"] == summary["false_negatives"] == 0
    with pytest.raises(FileExistsError):
        cli.main()
    assert json.loads(target.read_text()) == stored

    # A detector regression must fail a CI job even when no output file is requested.
    monkeypatch.setattr(sys, "argv", ["evalforge", "audit"])
    monkeypatch.setattr(cli, "control_report", lambda _: {**stored, "false_negatives": 1})
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 1
