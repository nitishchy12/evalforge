def test_review_queue_excludes_candidate_metadata(api):
    client, _ = api
    run = client.post(
        "/experiments", json={"task_ids": ["math-crate"], "name": "canonical-model-secret"}
    ).json()["id"]
    assert client.get("/review-queue").json() == []
    client.post(f"/experiments/{run}/execute").raise_for_status()
    listed = client.get("/review-queue").json()
    assert set(listed[0]) == {"id", "created", "status"}
    path = f"/review-queue/{run}"
    result = client.post(path, json={"reviewer": "anon"}).json()
    assert result == {
        "tasks": [{"id": "math-crate", "submitted": False}],
        "completed": 0,
        "total": 1,
    }
    assert client.post(path, json={"reviewer": " "}).status_code == 422
    assert (
        client.post(path, json={"reviewer": "anon"}, headers={"authorization": ""}).status_code
        == 401
    )
    assert client.post("/review-queue/unknown", json={"reviewer": "anon"}).status_code == 404
    assignment = client.post(f"{path}/tasks/math-crate/blind", json={"reviewer": "anon"}).json()
    assert set(assignment) == {
        "A",
        "B",
        "task_id",
        "prompt",
        "token",
        "criteria",
        "submitted",
        "draft",
    }
    draft_url = f"/review-queue/draft/{assignment['token']}"
    draft = {"preference": "A", "fields": {"rationale": "Provisional assessment"}}
    client.post(draft_url, json=draft).raise_for_status()
    reopened = client.post(f"{path}/tasks/math-crate/blind", json={"reviewer": "anon"}).json()
    assert reopened["draft"] == draft and reopened["submitted"] is False
    assert client.post(draft_url, json={"fields": {"unexpected": "x"}}).status_code == 422
    assert all(set(c) == {"id", "description", "anchors"} for c in assignment["criteria"])
    review = {
        "preference": "insufficient",
        "uncertain": True,
        "rationale": "Synthetic check.",
        "improvement": "Collect supporting records.",
        "assessments": {"A": [], "B": []},
    }
    client.post(f"/reviews/{assignment['token']}", json=review).raise_for_status()
    assert client.post(path, json={"reviewer": "anon"}).json()["completed"] == 1
    assert client.post(path, json={"reviewer": "other"}).json()["completed"] == 0
    assert client.post(draft_url, json=draft).status_code == 409
