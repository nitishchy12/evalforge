"""Independent fixtures for weighted ratings and durable blind preference identity."""

from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from app import experiments
from app.api import make_app
from app.storage import database


def test_lab_browser_presents_assets_and_grades_candidate(api, owner_token, monkeypatch):
    client, _ = api
    monkeypatch.setenv("EVALFORGE_API_URL", str(client.base_url))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[2] / "dashboard/app.py"))
    app.session_state["access_token"] = owner_token
    app.run()
    next(w for w in app.radio if w.label == "Workspace").set_value("Benchmark labs").run()
    app.selectbox[0].set_value("dispatch-chart").run()
    assert not app.exception and app.image[0].captions == ["Dispatch board"]
    app.text_area[0].set_value('{"preferred":"A","leader":"Nacre","margin":4}')
    next(w for w in app.button if w.label == "Grade response").click().run()
    assert not app.exception and app.success and app.dataframe
    app.selectbox[0].set_value("harbor-capacity").run()
    assert any("desk-4" in item.value for item in app.text)


def test_rubric_studio_records_a_rating(api, owner_token, monkeypatch):
    c, _ = api
    monkeypatch.setenv("EVALFORGE_API_URL", str(c.base_url))
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[2] / "dashboard/app.py"), default_timeout=20
    )
    app.session_state["access_token"] = owner_token
    app.run()

    def button(label):
        return next(b for b in app.button if b.label == label)

    next(r for r in app.radio if r.label == "Workspace").set_value("Rubric studio").run()
    button("Validate and preview").click().run()
    assert app.success and not c.get("/rubrics").json()
    button("Save rubric version").click().run()
    assert c.get("/rubrics").json() == [{"name": "claim-support", "version": 1}]
    rid = c.post("/experiments", json={"task_ids": ["math-draw"]}).json()["id"]
    c.post(f"/experiments/{rid}/execute").raise_for_status()
    app.run()
    app.selectbox[0].set_value("claim-support v1").run()
    next(w for w in app.text_input if w.label == "Reviewer identifier").set_value(
        "synthetic-review"
    )
    next(w for w in app.selectbox if w.label == "grounding score").set_value(1)
    next(w for w in app.text_input if w.label == "grounding evidence quote").set_value(
        app.text[-1].value
    )
    button("Record rubric rating").click().run()
    assert not app.exception and app.success and not app.error
    notes = c.get(f"/experiments/{rid}/report").json()["annotations"]
    assert notes[0]["kind"] == "rubric_rating" and notes[0]["data"]["score"] == 1


RUBRIC = {
    "name": "source-grounding",
    "version": 1,
    "criteria": [
        {
            "id": "correct",
            "description": "Identifies the relevant evidence.",
            "kind": "binary",
            "maximum": 1,
            "weight": 0.25,
            "critical": True,
            "anchors": {"0": "Absent", "1": "Present"},
        },
        {
            "id": "scope",
            "description": "Reports the requested scope.",
            "kind": "ordinal",
            "maximum": 2,
            "weight": 0.5,
            "anchors": {"0": "Absent", "1": "Partial", "2": "Complete"},
        },
        {
            "id": "detail",
            "description": "Fraction of requested optional details present.",
            "kind": "numeric",
            "maximum": 100,
            "weight": 0.25,
            "required": False,
            "anchors": {"0": "None", "100": "All"},
        },
    ],
}


@pytest.mark.parametrize(
    "index,key,value",
    [
        (0, "weight", -1),
        (0, "weight", 0.3),
        (1, "id", "correct"),
        (1, "anchors", {"0": "None", "2": "All"}),
        (0, "maximum", 2),
        (0, "required", False),
        (0, "description", " "),
    ],
)
def test_invalid_rubric_rejected(api, index, key, value):
    client, _ = api
    invalid = deepcopy(RUBRIC)
    invalid["criteria"][index][key] = value
    assert client.post("/rubrics/validate", json=invalid).status_code == 422
    assert client.get("/rubrics").json() == []


def test_versioned_ratings_preserve_response_evidence_and_preferences(
    tmp_path, owner_token, monkeypatch
):
    url = f"sqlite:///{tmp_path / 'persistent.db'}"
    headers = {"Authorization": f"Bearer {owner_token}"}
    engine = database(url)
    monkeypatch.setattr(experiments.secrets, "choice", lambda _: "B")
    with TestClient(make_app(engine, access_token=owner_token), headers=headers) as c:
        assert c.post("/rubrics", json=RUBRIC).status_code == 201
        assert c.post("/rubrics", json=RUBRIC).status_code == 409
        assert c.post("/rubrics", json={**RUBRIC, "version": 2}).status_code == 201
        rid = c.post("/experiments", json={"task_ids": ["math-draw"]}).json()["id"]
        base = f"/experiments/{rid}"
        c.post(f"{base}/execute").raise_for_status()
        text = c.get(f"{base}/raw/math-draw/B").json()["text"]
        rating_path = f"{base}/responses/math-draw/B/rubrics/source-grounding/1"
        ratings = {
            "correct": {"score": 1, "evidence": text},
            "scope": {"score": 1, "evidence": text},
            "detail": {"score": None},
        }
        observation = {"reviewer": "synthetic-review", "ratings": ratings}
        invalid = deepcopy(observation)
        invalid["ratings"]["correct"]["evidence"] = "unobserved quote"
        assert c.post(rating_path, json=invalid).status_code == 422
        assert c.post(rating_path, json=observation).json()["score"] == pytest.approx(2 / 3)
        ratings["correct"]["score"] = 0
        assert c.post(rating_path, json=observation).json()["score"] == 0
        blind_path = f"{base}/tasks/math-draw/blind"
        reviewer = {"reviewer": "synthetic-review"}
        form = c.post(blind_path, json=reviewer).json()
        assert form["A"] == text
        scores = {
            side: [
                {
                    "criterion_id": crit["id"],
                    "score": 2,
                    "quote": form[side],
                    "rationale": "Synthetic persistence check.",
                }
                for crit in form["criteria"]
            ]
            for side in ("A", "B")
        }
        c.post(
            f"/reviews/{form['token']}",
            json={
                "preference": "A",
                "uncertain": False,
                "assessments": scores,
                "rationale": "Select first displayed response for mapping test.",
                "improvement": "Check against the original evidence.",
            },
        ).raise_for_status()
    engine.dispose()
    reopened = database(url)
    with TestClient(make_app(reopened, access_token=owner_token), headers=headers) as c:
        assert c.get("/rubrics").json() == [
            {"name": "source-grounding", "version": n} for n in (1, 2)
        ]
        assert c.post(blind_path, json=reviewer).json() == {**form, "submitted": True}
        report = c.get(f"{base}/report").json()
        assert report["reviews"][0]["preference"] == "B"
        assert [
            (a["task_id"], a["data"]["side"], a["data"]["version"]) for a in report["annotations"]
        ] == [("math-draw", "B", 1)] * 2
    reopened.dispose()
