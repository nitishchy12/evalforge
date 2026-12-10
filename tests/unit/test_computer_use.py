import pytest

from evalforge.computer_use import ExportSettings


def test_save_and_cancel_affect_durable_state():
    env = ExportSettings()
    for action in ("open settings", "select json", "back", "open settings"):
        env.step(action)
    assert env.observe().selected == "csv"
    env.step("select json")
    assert not env.success()
    assert env.step("save").finished and env.success()
    with pytest.raises(ValueError):
        env.step("save")
    assert env.reset().report_format == "csv"


def test_irrelevant_actions_consume_budget():
    env = ExportSettings()
    for _ in range(6):
        env.step("save")
    assert env.observe().finished and not env.success()
