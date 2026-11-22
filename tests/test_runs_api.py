import uuid


async def test_create_list_get_run_and_submit_gate(client):
    create_resp = await client.post(
        "/runs",
        json={"project_name": "todo-api", "prompt": "Build a todo API"},
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    run_id = created["id"]
    assert created["status"] == "pending"
    assert created["prompt_tokens"] == 0

    list_resp = await client.get("/runs")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    gate_resp = await client.post(
        f"/runs/{run_id}/gates",
        json={"gate_name": "prd_review", "decision": "approved", "comment": "Ship it"},
    )
    assert gate_resp.status_code == 201
    assert gate_resp.json()["decision"] == "approved"

    detail_resp = await client.get(f"/runs/{run_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert len(detail["gate_decisions"]) == 1
    assert detail["gate_decisions"][0]["gate_name"] == "prd_review"


async def test_get_unknown_run_returns_404(client):
    resp = await client.get(f"/runs/{uuid.uuid4()}")
    assert resp.status_code == 404


async def test_gate_with_unknown_task_returns_404(client):
    run_id = (await client.post("/runs", json={"project_name": "todo-api", "prompt": "x"})).json()[
        "id"
    ]
    resp = await client.post(
        f"/runs/{run_id}/gates",
        json={"gate_name": "prd_review", "decision": "approved", "task_id": str(uuid.uuid4())},
    )
    assert resp.status_code == 404
    assert (await client.get(f"/runs/{run_id}")).json()["gate_decisions"] == []
