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
        json={"gate_name": "design_review", "decision": "approved", "comment": "Ship it"},
    )
    assert gate_resp.status_code == 201
    assert gate_resp.json()["decision"] == "approved"

    detail_resp = await client.get(f"/runs/{run_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert len(detail["gate_decisions"]) == 1
    assert detail["gate_decisions"][0]["gate_name"] == "design_review"


async def test_get_unknown_run_returns_404(client):
    resp = await client.get(f"/runs/{uuid.uuid4()}")
    assert resp.status_code == 404


async def test_gate_with_unknown_task_returns_404(client):
    run_id = (await client.post("/runs", json={"project_name": "todo-api", "prompt": "x"})).json()[
        "id"
    ]
    resp = await client.post(
        f"/runs/{run_id}/gates",
        json={"gate_name": "design_review", "decision": "approved", "task_id": str(uuid.uuid4())},
    )
    assert resp.status_code == 404
    assert (await client.get(f"/runs/{run_id}")).json()["gate_decisions"] == []


async def _create(client) -> str:
    resp = await client.post(
        "/runs", json={"project_name": "todo-api", "prompt": "Build a todo API"}
    )
    return resp.json()["id"]


async def test_pipeline_over_http_pauses_at_gate_then_completes(client, workspaces_dir):
    run_id = await _create(client)

    started = await client.post(f"/runs/{run_id}/start")
    assert started.status_code == 202
    assert started.json()["status"] == "running"

    # The offline pipeline finishes its background work before the response returns.
    paused = (await client.get(f"/runs/{run_id}")).json()
    assert paused["status"] == "awaiting_approval"
    assert [t["status"] for t in paused["tasks"]] == [
        "completed",
        "completed",
        "pending",
        "pending",
        "pending",
        "pending",
        "pending",
        "pending",
    ]
    assert {"prd", "architecture"} <= {a["name"] for a in paused["artifacts"]}

    # Starting again, or resuming a run that is not paused/failed, is refused.
    assert (await client.post(f"/runs/{run_id}/start")).status_code == 409

    # Resuming without a decision just pauses again.
    assert (await client.post(f"/runs/{run_id}/resume")).status_code == 202
    assert (await client.get(f"/runs/{run_id}")).json()["status"] == "awaiting_approval"

    gate = await client.post(
        f"/runs/{run_id}/gates", json={"gate_name": "design_review", "decision": "approved"}
    )
    assert gate.status_code == 201
    assert (await client.post(f"/runs/{run_id}/resume")).status_code == 202

    done = (await client.get(f"/runs/{run_id}")).json()
    assert done["status"] == "completed"
    assert all(t["status"] == "completed" for t in done["tasks"])
    paths = {a["path"] for a in done["artifacts"]}
    assert {
        "docs/prd.md",
        "docs/architecture.md",
        "docs/auth_spec.md",
        "docs/tasks.md",
        "docs/backend.md",
        "docs/test_report.md",
        "docs/frontend.md",
        "docs/security_review.md",
    } <= paths
    assert {"app/main.py", "tests/test_todos.py", "requirements.txt", "README.md"} <= paths
    assert (workspaces_dir / run_id / "app" / "main.py").read_text().startswith('"""Demo Todo API')

    assert (await client.post(f"/runs/{run_id}/resume")).status_code == 409


async def test_rejecting_the_gate_cancels_the_run(client):
    run_id = await _create(client)
    await client.post(f"/runs/{run_id}/start")
    await client.post(
        f"/runs/{run_id}/gates",
        json={"gate_name": "design_review", "decision": "rejected", "comment": "Wrong scope"},
    )
    await client.post(f"/runs/{run_id}/resume")

    detail = (await client.get(f"/runs/{run_id}")).json()
    assert detail["status"] == "cancelled"
    assert [t["status"] for t in detail["tasks"]][2:] == [
        "pending",
        "pending",
        "pending",
        "pending",
        "pending",
        "pending",
    ]


async def test_start_guards(client):
    assert (await client.post(f"/runs/{uuid.uuid4()}/start")).status_code == 404

    run_id = await _create(client)
    assert (await client.post(f"/runs/{run_id}/resume")).status_code == 409  # still pending

    bad_gate = await client.post(
        f"/runs/{run_id}/gates", json={"gate_name": "typo_gate", "decision": "approved"}
    )
    assert bad_gate.status_code == 400
    assert "design_review" in bad_gate.json()["detail"]

    # ingest_existing without source_path is rejected at validation time (422).
    bad_ingest = await client.post(
        "/runs", json={"project_name": "old-app", "prompt": "x", "mode": "ingest_existing"}
    )
    assert bad_ingest.status_code == 422


async def test_start_returns_503_when_llm_is_not_configured(client, workspaces_dir):
    from factory.config import Settings, get_settings

    app = client._transport.app
    app.dependency_overrides[get_settings] = lambda: Settings(
        llm_provider="gemini", gemini_api_key="", workspaces_dir=workspaces_dir
    )
    run_id = await _create(client)
    resp = await client.post(f"/runs/{run_id}/start")
    assert resp.status_code == 503
    assert "GEMINI_API_KEY" in resp.json()["detail"]
    assert (await client.get(f"/runs/{run_id}")).json()["status"] == "pending"


async def test_get_artifact_content_and_cors(client):
    run_id = await _create(client)
    await client.post(f"/runs/{run_id}/start")
    detail = (await client.get(f"/runs/{run_id}")).json()
    prd = next(a for a in detail["artifacts"] if a["name"] == "prd")

    resp = await client.get(
        f"/runs/{run_id}/artifacts/{prd['id']}/content",
        headers={"Origin": "http://localhost:3000"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["path"] == "docs/prd.md"
    assert "# Product Requirements" in body["content"]
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"

    missing = await client.get(f"/runs/{run_id}/artifacts/{uuid.uuid4()}/content")
    assert missing.status_code == 404


async def test_download_workspace_zip_and_delete_run(client, workspaces_dir):
    import io
    import zipfile

    run_id = await _create(client)
    assert (await client.post(f"/runs/{run_id}/start?provider=fake")).status_code == 202

    dl = await client.get(f"/runs/{run_id}/download")
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(dl.content)) as zf:
        names = set(zf.namelist())
        assert "docs/prd.md" in names
        assert not any(n.startswith(".git/") for n in names)

    deleted = await client.delete(f"/runs/{run_id}")
    assert deleted.status_code == 204
    assert not (workspaces_dir / run_id).exists()
    assert (await client.get(f"/runs/{run_id}")).status_code == 404


async def test_llm_api_key_and_model_headers_override_empty_env(
    client, workspaces_dir, monkeypatch
):
    from factory.config import Settings, get_settings
    from factory.llm import FakeLLMClient
    from factory.llm.demo import demo_responder

    app = client._transport.app
    app.dependency_overrides[get_settings] = lambda: Settings(
        llm_provider="gemini",
        gemini_api_key="",
        openai_api_key="",
        anthropic_api_key="",
        workspaces_dir=workspaces_dir,
        runner_mode="local_disposable",
    )

    run_id = await _create(client)

    # Without header or .env key -> 503
    missing = await client.post(f"/runs/{run_id}/start?provider=openai")
    assert missing.status_code == 503

    # Verify dependency builds OpenAI/Anthropic/Ollama clients from headers without persisting keys
    captured: list[tuple[str, str]] = []

    def fake_create(effective: Settings):
        if effective.llm_provider == "openai":
            assert effective.openai_api_key == "sk-ephemeral-123"
            assert effective.openai_model == "gpt-4.1-mini"
            captured.append(("openai", effective.openai_model))
        elif effective.llm_provider == "ollama":
            assert effective.ollama_base_url == "http://127.0.0.1:11434"
            assert effective.ollama_model == "llama3.2"
            captured.append(("ollama", effective.ollama_model))
        return FakeLLMClient(fallback=demo_responder)

    monkeypatch.setattr("factory.api.deps.create_llm_client", fake_create)

    ok_openai = await client.post(
        f"/runs/{run_id}/start?provider=openai",
        headers={"X-LLM-API-Key": "sk-ephemeral-123", "X-LLM-Model": "gpt-4.1-mini"},
    )
    assert ok_openai.status_code == 202
    assert captured[0] == ("openai", "gpt-4.1-mini")

    # Key must never appear in persisted run details
    detail_text = (await client.get(f"/runs/{run_id}")).text
    assert "sk-ephemeral-123" not in detail_text

    run2_id = await _create(client)
    ok_ollama = await client.post(
        f"/runs/{run2_id}/start?provider=ollama",
        headers={"X-LLM-Base-URL": "http://127.0.0.1:11434", "X-LLM-Model": "llama3.2"},
    )
    assert ok_ollama.status_code == 202
    assert captured[1] == ("ollama", "llama3.2")
