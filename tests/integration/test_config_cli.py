import json
import sys

from app import cli


def test_preview_run_and_export(monkeypatch, tmp_path, capsys):
    cfg = tmp_path / "config.json"
    cfg.write_text('{"task_ids":["math-draw"],"max_requests":2}')
    path = tmp_path / "db"
    monkeypatch.setenv("EVALFORGE_DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.setattr(sys, "argv", ["evalforge", "run", str(cfg), "--dry-run"])
    cli.main()
    assert json.loads(capsys.readouterr().out)["maximum_attempts"] == 2
    assert not path.exists()
    monkeypatch.setattr(sys, "argv", ["evalforge", "run", str(cfg), "--output", str(tmp_path)])
    cli.main()
    rid = json.loads(capsys.readouterr().out)["id"]
    monkeypatch.setattr(sys, "argv", ["evalforge", "export", rid, "html"])
    cli.main()
    assert rid in capsys.readouterr().out
