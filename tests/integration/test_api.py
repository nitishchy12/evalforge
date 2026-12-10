"""Persistence and HTTP boundary tests. Each test gets a private file-backed database."""

import csv
import io
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Event

import pytest
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app import experiments, providers
from app.api import make_app
from app.storage import generations


def new(client, *task_ids, **settings):
    result = client.post("/experiments", json={"task_ids": task_ids, **settings})
    assert result.status_code == 201, result.text
    return f"/experiments/{result.json()['id']}"


def run(client, *task_ids, **settings):
    path = new(client, *task_ids, **settings)
    result = client.post(f"{path}/execute")
    assert result.status_code == 200, result.text
    return path


def test_dataset_configuration_and_export(api, app_server, owner_token):
    c, engine = api
    assert c.get("/health").json() == {"status": "ok"}
    assert "/experiments/{rid}/execute" in c.get("/openapi.json").json()["paths"]
    registry = c.get("/datasets").json()[0]
    assert registry["splits"] == {"development": 20, "heldout": 10}
    assert len(c.get("/tasks?split=heldout").json()) == 10
    task = c.get("/tasks/math-draw").json()
    assert c.post("/tasks/validate", json=task).status_code == 200
    assert c.post("/tasks/validate", json={**task, "reference": ""}).status_code == 422
    assert c.get("/tasks/unknown").status_code == 404

    path = run(c, "math-draw", "software-standby")
    rid = path.rsplit("/", 1)[1]
    report = c.get(f"{path}/report").json()
    assert c.get("/experiments").json()[0]["id"] == rid
    assert report["provenance"]["dataset_sha256"] == registry["sha256"]
    assert report["provenance"]["mode"] == "offline fixture demonstration"
    assert report["status"] == "complete"
    assert report["requests"] == 4
    rows = c.get(f"{path}/results").json()
    assert rows == report["rows"]
    assert c.get(f"{path}/pairs").json() == report["pairs"]
    assert c.get(f"{path}/responses/math-draw/A").json() in rows
    assert c.get(f"{path}/responses/math-draw/C").status_code == 422
    assert c.get(f"{path}/responses/unknown/A").status_code == 404
    with engine.connect() as connection:
        originals = connection.execute(select(generations)).all()
    assert len(originals) == 4
    for original in originals:
        row = next(
            r for r in rows if (r["task_id"], r["side"]) == (original.task_id, original.side)
        )
        assert original.data == row["generation"]

    exported = c.get(f"{path}/export/json")
    assert exported.json()["rows"] == rows
    assert rid in exported.headers["content-disposition"]
    assert len(list(csv.DictReader(io.StringIO(c.get(f"{path}/export/csv").text)))) == 4
    markdown = c.get(f"{path}/export/md").text
    assert "offline fixture" in markdown and "math-draw" in markdown
    assert c.get(f"{path}/export/xml").status_code == 422
    assert c.get("/experiments/missing").status_code == 404

    # Reopen the same database through a fresh application instance.
    with app_server(make_app(engine, access_token=owner_token), owner_token) as reopened:
        assert reopened.get(f"{path}/report").json()["pairs"] == report["pairs"]


@pytest.mark.parametrize(
    "config",
    [
        {"task_ids": ["math-draw", "math-draw"]},
        {"task_ids": ["math-draw"], "split": "heldout"},
        {"concurrency": 0},
        {"budget_usd": -1},
        {"max_requests": 1, "task_ids": ["math-draw"]},
        {"a": {"provider": "fixture", "model": "judge"}},
    ],
)
def test_invalid_experiments_do_not_persist(api, config):
    c, _ = api
    assert c.post("/experiments", json=config).status_code == 422
    assert c.get("/experiments").json() == []


def test_live_disabled_and_spending_ceiling(api, monkeypatch):
    c, _ = api
    config = {
        "task_ids": ["math-draw"],
        "a": {"provider": "openai", "model": "mock-model", "max_retries": 1},
    }
    monkeypatch.setenv("EVALFORGE_ALLOW_LIVE", "0")
    monkeypatch.setenv("OPENAI_API_KEY", "private-qa-marker")
    result = c.post("/experiments", json=config)
    assert result.status_code == 422 and "private-qa-marker" not in result.text
    monkeypatch.setenv("EVALFORGE_ALLOW_LIVE", "1")
    monkeypatch.setenv("EVALFORGE_PRICING_JSON", '{"openai/mock-model":{"max_attempt_usd":"0.25"}}')
    assert c.post("/experiments", json={**config, "budget_usd": "0.49"}).status_code == 422
    # Creation reserves no paid operation. Two attempts on one side require exactly $0.50.
    result = c.post("/experiments", json={**config, "budget_usd": "0.50"})
    assert result.status_code == 201 and result.json()["requests"] == 0
    assert "private-qa-marker" not in result.text


def test_concurrent_execute_one_collection(api, monkeypatch):
    c, _ = api
    path = new(c, "math-draw")
    original = providers.generate
    entered, release = Event(), Event()
    calls = []

    def observed(spec, task, **kwargs):
        calls.append(spec.model)
        entered.set()
        assert release.wait(10)
        return original(spec, task, **kwargs)

    monkeypatch.setattr(providers, "generate", observed)
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(c.post, f"{path}/execute")
        try:
            assert entered.wait(10)
            assert c.get(path).json()["status"] == "running"
            assert c.post(f"{path}/execute").status_code == 409
        finally:
            release.set()
        assert first.result(timeout=10).status_code == 200
    assert sorted(calls) == ["baseline", "candidate"]
    assert c.post(f"{path}/execute").status_code == 409
    assert len(c.get(f"{path}/results").json()) == 2


def test_stale_grade_version_blocks_collection(api, monkeypatch):
    c, _ = api
    path = new(c, "math-draw")
    monkeypatch.setattr(experiments, "evaluation_versions", lambda: {"verifier_sha256": "changed"})
    assert c.post(f"{path}/execute").status_code == 409
    assert c.get(path).json()["requests"] == 0


def test_missing_generation_does_not_count_as_model_failure(api, monkeypatch):
    c, _ = api
    generate = providers.generate

    def outage(spec, task, **kwargs):
        result = generate(spec, task, **kwargs)
        if spec.model == "baseline":
            result.update(status="error", error="timeout", text="", raw=None)
        return result

    monkeypatch.setattr(providers, "generate", outage)
    path = run(c, "math-draw")
    data = c.get(f"{path}/report").json()
    a = data["metrics"]["sides"]["A"]
    assert a["success"]["denominator"] == 0 and a["success"]["rate"] is None
    assert a["provider_error"]["count"] == 1
    assert data["metrics"]["paired"]["excluded"] == ["math-draw"]
    assert data["pairs"][0]["preference"] == "insufficient"
    assert c.post(f"{path}/tasks/math-draw/blind", json={"reviewer": "test"}).status_code == 409


def test_grading_failure_preserves_originals(api, monkeypatch):
    c, engine = api
    path = new(c, "math-draw")

    def fail_check(*args):
        raise RuntimeError("private-qa-marker")

    monkeypatch.setattr(experiments, "verify", fail_check)
    failed = c.post(f"{path}/execute")
    assert failed.status_code >= 500
    assert "private-qa-marker" not in failed.text
    assert c.get(path).json()["status"] == "failed"
    with engine.connect() as connection:
        originals = list(connection.scalars(select(generations.c.data)))
    assert sorted(x["text"] for x in originals) == ["1/10", "2/14"]
    for side in ("A", "B"):
        assert c.get(f"{path}/raw/math-draw/{side}").json() in originals
    assert failed.json()["error"]
    assert c.get(f"{path}/results").json() == []


def test_blinded_semantic_resolution_keeps_objective_evidence(api, monkeypatch):
    c, _ = api
    path = run(c, "instruction-door")
    base = f"{path}/tasks/instruction-door"
    before = c.get(f"{path}/report").json()
    assert before["pairs"][0]["preference"] == "insufficient"
    monkeypatch.setattr(experiments.secrets, "choice", lambda _: "B")
    form = c.post(f"{base}/blind", json={"reviewer": "test-reviewer"}).json()
    assert set(form) == {
        "token",
        "submitted",
        "task_id",
        "prompt",
        "reference",
        "criteria",
        "A",
        "B",
    }
    assert form["A"] == c.get(f"{path}/responses/instruction-door/B").json()["generation"]["text"]
    assert form == c.post(f"{base}/blind", json={"reviewer": "test-reviewer"}).json()
    # A deliberately conflicting objective annotation checks the authoritative scorer.
    ratings = {
        side: [
            {
                "criterion_id": crit["id"],
                "score": 0 if crit["kind"] == "objective" else 2,
                "rationale": "Synthetic annotation checks the update path.",
                "quote": form[side],
            }
            for crit in form["criteria"]
        ]
        for side in ("A", "B")
    }
    review = {
        "preference": "A",
        "uncertain": False,
        "assessments": ratings,
        "rationale": "Synthetic test reviewer selects the first displayed response.",
        "improvement": "Preserve the location and time constraints.",
    }
    invalid = deepcopy(review)
    invalid["assessments"]["B"][0]["quote"] = "nonexistent passage"
    token_path = f"/reviews/{form['token']}"
    assert c.post(token_path, json=invalid).status_code == 422
    assert c.post(token_path, json=review).status_code == 201
    assert c.post(token_path, json=review).status_code == 409
    assert c.post("/reviews/missing", json=review).status_code == 404
    assert (
        c.post(f"{base}/resolve", json={"reviewer": "absent", "reason": "test"}).status_code == 409
    )
    resolution = c.post(
        f"{base}/resolve",
        json={"reviewer": "test-reviewer", "reason": "QA checks the computed scores."},
    ).json()
    assert resolution["human_preference"] == "B" and resolution["pair"]["preference"] == "tie"
    assert all(x["score"] == 1.0 for x in resolution["evaluations"].values())
    after = c.get(f"{path}/report").json()
    assert after["pairs"] == before["pairs"]
    assert after["agreement"]["reviewers"] == 1
    assert after["reviews"][0]["assessments"]["A"] == ratings["B"]
    assert after["annotations"][0]["kind"] == "resolution"
    assert c.get(f"{path}/report?basis=adjudicated").json()["pairs"][0]["preference"] == "tie"


def test_swapped_judge_consumes_atomic_budget(api):
    c, _ = api
    path = run(c, "instruction-door", max_requests=4)
    judge = f"{path}/tasks/instruction-door/judge"
    body = {"provider": "fixture", "model": "judge"}
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: c.post(judge, json=body), range(2)))
    assert sorted(r.status_code for r in responses) == [200, 409]
    result = next(r.json() for r in responses if r.is_success)
    assert result["status"] == "review_required" and result["preference"] == "insufficient"
    assert [r["swapped"] for r in result["orders"]] == [False, True]
    report = c.get(f"{path}/report").json()
    assert report["requests"] == 4 and report["reviews"] == []
    assert report["annotations"][0]["kind"] == "llm_judge"


def test_regression_requires_equivalent_experiments(api):
    c, _ = api
    left = run(c, "math-draw", "software-standby").split("/")[-1]
    right = new(c, "math-draw", "software-standby").split("/")[-1]
    params = {"baseline": left, "candidate": right, "base_side": "A", "cand_side": "B"}
    assert c.get("/regression", params=params).status_code == 409
    assert c.post(f"/experiments/{right}/execute").is_success
    comparison = c.get("/regression", params=params).json()
    assert comparison["improved"] == ["math-draw"]
    assert comparison["unchanged"] == ["software-standby"]
    assert comparison["denominator"] == 2
    dec = c.post(
        "/decisions",
        json={
            **params,
            "decision": "defer",
            "reason": "A scripted pair cannot justify deployment.",
        },
    )
    assert dec.status_code == 201
    assert dec.json()["analysis"] == comparison
    incompatible = run(c, "math-draw").split("/")[-1]
    assert c.get("/regression", params={**params, "candidate": incompatible}).status_code == 409


def test_browser_boundaries_and_database_errors(api, monkeypatch):
    c, engine = api
    assert c.get("/health", headers={"host": "unrecognized.invalid"}).status_code == 400
    assert (
        c.post(
            "/experiments", json={}, headers={"Origin": "https://unrecognized.invalid"}
        ).status_code
        == 403
    )
    invalid = c.post("/experiments", json={"a": {"max_tokens": "private-qa-marker"}})
    assert invalid.status_code == 422 and "private-qa-marker" not in invalid.text

    def unavailable():
        raise OperationalError("private-qa-marker", None, RuntimeError())

    monkeypatch.setattr(engine, "connect", unavailable)
    response = c.get("/health")
    assert response.status_code == 503
    assert (
        response.json()["error"] == "storage_unavailable"
        and "private-qa-marker" not in response.text
    )


def test_exports_treat_response_as_text(api, monkeypatch):
    c, _ = api
    text = "=SUM(1,2)\n<strong>sample</strong> [read](https://example.invalid/)"
    monkeypatch.setattr(experiments, "fixture", lambda task, model: text)
    path = run(c, "math-draw")
    assert c.get(f"{path}/export/json").json()["rows"][0]["generation"]["text"] == text
    rows = list(csv.DictReader(io.StringIO(c.get(f"{path}/export/csv").text)))
    assert rows[0]["response"] == "'" + text
    md = c.get(f"{path}/export/md").text
    assert "<strong>sample</strong>" not in md and "[read](https://example.invalid/)" not in md


def test_certain_judge_cannot_override_objective_winner(api, monkeypatch):
    c, _ = api
    path = run(c, "math-draw")
    a, b = [c.get(f"{path}/responses/math-draw/{s}").json() for s in ("A", "B")]
    assert a["evaluation"]["score"] == 0 and b["evaluation"]["score"] == 1

    def synthetic_assessment(spec, task, left, right, **kwargs):
        ratings = {
            side: [
                {
                    "criterion_id": k.id,
                    "score": 2 if side == "A" else 0,
                    "quote": text,
                    "rationale": "Synthetic test judgment contradicts the arithmetic.",
                }
                for k in task.criteria
            ]
            for side, text in (("A", left), ("B", right))
        }
        return {
            "source": "test double",
            "status": "assessed",
            "preference": "A",
            "orders": [],
            "review": {
                "assessments": ratings,
                "preference": "A",
                "uncertain": False,
                "rationale": "Synthetic test favors the incorrect response.",
                "improvement": "Recompute the conditional probability.",
            },
        }

    monkeypatch.setattr(experiments, "judge_pair", synthetic_assessment)
    answer = c.post(
        f"{path}/tasks/math-draw/judge", json={"provider": "fixture", "model": "judge"}
    ).json()
    assert answer["status"] == "review_required" and answer["rubric_pair"]["preference"] == "B"
    report = c.get(f"{path}/report?basis=judge").json()
    assert report["pairs"][0]["preference"] == "B" and report["applied_events"] == {}


def test_private_routes_require_owner_token(api):
    c, _ = api

    def anonymous(method, path, **kwargs):
        request = c.build_request(method, path, **kwargs)
        del request.headers["Authorization"]
        return c.send(request)

    assert anonymous("GET", "/health").status_code == 200
    assert anonymous("GET", "/openapi.json").status_code == 200
    for method, path in [
        ("GET", "/experiments"),
        ("GET", "/tasks"),
        ("POST", "/experiments"),
        ("GET", "/experiments/absent/export/json"),
        ("GET", "/experiments/absent/raw/test/A"),
    ]:
        result = anonymous(method, path, json={} if method == "POST" else None)
        assert result.status_code == 401
        assert result.headers["www-authenticate"] == "Bearer"
    invalid = c.get("/datasets", headers={"Authorization": "Bearer invalid-qa-token"})
    assert invalid.status_code == 401 and "invalid-qa-token" not in invalid.text
    assert c.get("/experiments").json() == []


def test_default_owner_token_persists_without_shared_read_access(tmp_path, monkeypatch, app_server):
    import stat

    from app.access import owner_token

    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("EVALFORGE_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("EVALFORGE_DATABASE_URL", raising=False)
    with ThreadPoolExecutor(max_workers=4) as pool:
        tokens = set(pool.map(lambda _: owner_token(), range(8)))
    assert len(tokens) == 1
    token = tokens.pop()
    token_path = tmp_path / "var/access-token"
    assert stat.S_IMODE(token_path.stat().st_mode) == 0o600
    assert stat.S_IMODE(token_path.parent.stat().st_mode) == 0o700
    with app_server(make_app(), token) as client:
        assert client.get("/datasets").is_success
    with app_server(make_app(), token) as restarted:
        assert restarted.get("/experiments").json() == []
    token_path.chmod(0o644)
    with pytest.raises(PermissionError):
        owner_token()
    token_path.chmod(0o600)
    token_path.parent.chmod(0o755)
    with pytest.raises(PermissionError):
        owner_token()
    monkeypatch.setenv("EVALFORGE_ACCESS_TOKEN", "short")
    with pytest.raises(ValueError):
        owner_token()
