from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture
def local_api(api, monkeypatch, owner_token):
    c, _ = api
    monkeypatch.setenv("EVALFORGE_API_URL", str(c.base_url))
    return c, owner_token


def open_app(local_api):
    page = AppTest.from_file(
        str(Path(__file__).resolve().parents[2] / "dashboard/app.py"), default_timeout=20
    )
    page.session_state["access_token"] = local_api[1]
    return page.run()


def get_widget(widgets, label):
    return next(w for w in widgets if w.label == label)


def test_stored_experiment_pages_review_and_decision(local_api):
    app = open_app(local_api)
    assert app.info and "No stored experiments" in app.info[0].value
    get_widget(app.button, "Run offline demonstration").click().run()
    assert not app.exception
    rid = local_api[0].get("/experiments").json()[0]["id"]
    rows = local_api[0].get(f"/experiments/{rid}/results").json()
    assert get_widget(app.metric, "Executed tasks").value == str(len(rows) // 2)
    for section in (
        "Model comparison",
        "Task inspection",
        "Failure analysis",
        "Reports",
        "Regression analysis",
        "Human review",
    ):
        get_widget(app.radio, "Workspace").set_value(section).run()
        assert not app.exception, (section, [e.value for e in app.exception])
        assert not app.error, (section, [e.value for e in app.error])
        if section == "Regression analysis":
            get_widget(app.selectbox, "Candidate decision").set_value("defer")
            get_widget(app.text_area, "Decision rationale").set_value(
                "The fixture results need independent evidence."
            )
            get_widget(app.button, "Record decision").click().run()
            assert app.success
    get_widget(app.text_input, "Reviewer identifier").set_value("integration-test").run()
    get_widget(app.button, "Open blind assignment").click().run()
    assert len(app.code) == 2
    get_widget(app.selectbox, "Preference").set_value("insufficient")
    get_widget(app.text_area, "Preference rationale").set_value(
        "Evidence requires a second reading."
    )
    get_widget(app.text_area, "Actionable improvement").set_value(
        "Check each stated requirement against the response."
    )
    get_widget(app.button, "Submit review").click().run()
    assert not app.error and app.success
    report = local_api[0].get(f"/experiments/{rid}/report").json()
    assert report["reviews"][0]["uncertain"]
    assert report["annotations"][0]["kind"] == "decision"
    get_widget(app.radio, "Review workflow").set_value("Adjudication").run()
    assert any("sufficiently certain" in msg.value for msg in app.info)


def test_dashboard_closed_to_unauthorized_sessions(local_api):
    page = AppTest.from_file(str(Path(__file__).resolve().parents[2] / "dashboard/app.py")).run()
    assert not page.exception and page.text_input
    assert all(b.label != "Run offline demonstration" for b in page.button)
    get_widget(page.text_input, "Owner token").set_value("invalid-test-token")
    get_widget(page.button, "Open workspace").click().run()
    assert page.error and "401" in page.error[0].value
    get_widget(page.text_input, "Owner token").set_value(local_api[1])
    get_widget(page.button, "Open workspace").click().run()
    assert get_widget(page.button, "Run offline demonstration")
    get_widget(page.button, "Lock workspace").click().run()
    assert get_widget(page.text_input, "Owner token")


def test_created_experiment_and_missing_controls(local_api):
    tasks = local_api[0].get("/tasks").json()
    created = local_api[0].post("/experiments", json={"task_ids": [tasks[0]["id"]]}).json()
    page = open_app(local_api)
    assert any("awaits execution" in message.value for message in page.info)
    get_widget(page.button, "Execute fixture experiment").click().run()
    assert local_api[0].get(f"/experiments/{created['id']}").json()["status"] == "complete"
    assert not page.exception
    # Historical report schema with no verifier-control audit attached.
    historical = AppTest.from_string(
        "from dashboard.app import failures,request\n"
        "rid=request('GET','/experiments')[0]['id']\n"
        "report=request('GET', f'/experiments/{rid}/report')\n"
        "report['controls']={}\n"
        "failures(report)"
    )
    historical.session_state["access_token"] = local_api[1]
    historical.run()
    assert not historical.exception and any(
        "no stored verifier" in m.value for m in historical.info
    )
