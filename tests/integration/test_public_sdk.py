from fastapi.testclient import TestClient

from app.api import make_app
from evalforge import (
    Config,
    EvaluatorRegistry,
    create,
    database,
    execute,
    export,
    load_tasks,
    report,
)


def test_public_sdk_round_trip(tmp_path):
    engine = database(f"sqlite:///{tmp_path}/sdk.db")
    try:
        task = next(t for t in load_tasks() if t.split == "development")
        run = create(engine, Config(task_ids=[task.id]))
        execute(engine, run)
        evidence = report(engine, run)
        document, mime = export(evidence, "html")
        assert mime == "text/html" and run in document and len(evidence["rows"]) == 2
        registry = EvaluatorRegistry[bool]()
        registry.register("answer", lambda text: text.strip() == "7")
        assert registry.grade("answer", "7 ") and not registry.grade("answer", "0")
        token = "T" * 40
        with TestClient(make_app(engine, access_token=token)) as client:
            assert client.get("/labs").status_code == 401
            headers = {"Authorization": "Bearer " + token}
            catalog = client.get("/labs", headers=headers).json()
            assert len(catalog) >= 4
            result = client.post("/labs/page-window/grade", headers=headers, json={"response": "0"})
            assert result.status_code == 200 and result.json()["passed"] is False
            stored = client.post(
                "/labs/line-delivery/submissions",
                headers=headers,
                json={"response": '["right","load","right","drop"]'},
            )
            assert stored.status_code == 201 and stored.json()["result"]["passed"]
            path = "/labs/submissions/" + stored.json()["id"]
            assert client.get(path).status_code == 401
            assert client.get(path, headers=headers).json() == stored.json()
            chart = client.post(
                "/labs/dispatch-chart/submissions",
                headers=headers,
                json={
                    "response": '{"preferred":"A","leader":"Nacre","margin":4}',
                    "rationale": "The bar labels show a four-crate margin.",
                },
            )
            assert chart.status_code == 201 and chart.json()["result"]["passed"]
            retrieved = client.get("/labs/submissions/" + chart.json()["id"], headers=headers)
            assert retrieved.json()["rationale"] == "The bar labels show a four-crate margin."
            assert client.get("/labs/controls").status_code == 401
            controls = client.get("/labs/controls", headers=headers).json()
            assert len(controls) == 35 and all(c["matched"] and c["response"] for c in controls)
    finally:
        engine.dispose()
