"""Stage E4 tests: Contract-First OpenAPI -> TypeScript Sync & orchestrator propagation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.registry import AgentRegistry
from factory.db.models import Run
from factory.llm.base import LLMClient, LLMMessage, LLMResponse, LLMUsage
from factory.orchestrator.graph import FactoryOrchestrator
from factory.orchestrator.state import TaskStep
from factory.schemas.common import AgentRole, ArtifactType, RunStatus
from factory.tools.contract_sync import (
    extract_from_openapi_json,
    sync_backend_contracts,
    verify_typescript_contract,
)
from factory.tools.workspace import WorkspaceTool

SAMPLE_FASTAPI_CODE = '''from typing import Literal
from pydantic import BaseModel
from fastapi import APIRouter

router = APIRouter(prefix="/api/documents")

class DocumentCreate(BaseModel):
    title: str
    tags: list[str]
    visibility: Literal["private", "team"] = "private"
    metadata: dict[str, str] | None = None

class DocumentRead(DocumentCreate):
    id: str
    chunk_count: int

@router.get("", response_model=list[DocumentRead])
async def list_documents():
    return []

@router.post("", response_model=DocumentRead)
async def create_document(payload: DocumentCreate):
    return payload
'''


def test_python_ast_contract_sync_generates_strict_ts_and_openapi(tmp_path: Path):
    ws = WorkspaceTool(tmp_path / "ws")
    ws.write_text("backend/app/routers/documents.py", SAMPLE_FASTAPI_CODE)

    res = sync_backend_contracts(ws)
    assert res is not None
    assert res.source == "python_ast"
    assert [s.name for s in res.schemas] == ["DocumentCreate", "DocumentRead"]
    assert len(res.endpoints) == 2

    ts = res.typescript_code
    assert "export interface DocumentCreate {" in ts
    assert "title: string;" in ts
    assert "tags: string[];" in ts
    assert 'visibility?: "private" | "team";' in ts
    assert "metadata?: Record<string, string> | null;" in ts
    assert "export interface DocumentRead {" in ts
    assert 'path: "/api/documents"' in ts
    assert 'requestModel: "DocumentCreate"' in ts
    assert 'responseModel: "DocumentRead"' in ts

    openapi = json.loads(res.openapi_json)
    assert "/api/documents" in openapi["paths"]
    assert "DocumentRead" in openapi["components"]["schemas"]


def test_openapi_json_contract_sync_handles_refs_and_enums():
    spec = {
        "openapi": "3.1.0",
        "paths": {
            "/api/search": {
                "post": {
                    "operationId": "semanticSearch",
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/SearchQuery"}
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/SearchHit"}
                                }
                            }
                        }
                    },
                }
            }
        },
        "components": {
            "schemas": {
                "SearchQuery": {
                    "type": "object",
                    "required": ["query"],
                    "properties": {
                        "query": {"type": "string"},
                        "mode": {"enum": ["hybrid", "vector"]},
                        "top_k": {"type": "integer"},
                    },
                },
                "SearchHit": {
                    "type": "object",
                    "required": ["score", "snippet"],
                    "properties": {
                        "score": {"type": "number"},
                        "snippet": {"type": "string"},
                    },
                },
            }
        },
    }
    res = extract_from_openapi_json(spec)
    assert res.source == "openapi_json"
    assert "export interface SearchQuery {" in res.typescript_code
    assert 'mode?: "hybrid" | "vector";' in res.typescript_code
    assert "semanticSearch:" in res.typescript_code


def test_static_site_workspace_returns_none_and_ts_verifier_checks_syntax(tmp_path: Path):
    ws = WorkspaceTool(tmp_path / "static_ws")
    ws.write_text("frontend/index.html", "<h1>Hello</h1>")
    assert sync_backend_contracts(ws) is None

    ok_empty, _ = verify_typescript_contract(ws.root)
    assert ok_empty is True

    ws.write_text("frontend/src/api/generated-types.ts", "export interface Broken { id: string;\n")
    ok_bad, msg_bad = verify_typescript_contract(ws.root)
    assert ok_bad is False
    assert "Unbalanced braces" in msg_bad


class _NoopLLM(LLMClient):
    async def generate(
        self,
        messages: list[LLMMessage],
        *,
        response_schema: type[BaseModel] | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> LLMResponse[Any]:
        raise NotImplementedError


class _DummyOut(BaseModel):
    ok: bool = True


class _FakeBackendAgent(BaseAgent[_DummyOut]):
    role = AgentRole.BACKEND
    system_prompt = "Backend"
    output_schema = _DummyOut

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.prompt

    def to_result(self, parsed: _DummyOut, usage: LLMUsage) -> AgentResult:
        return AgentResult(summary="ok", usage=usage)

    async def run(self, ctx: AgentContext) -> AgentResult:
        return AgentResult(
            summary="Created FastAPI documents router",
            artifacts=[
                ArtifactSpec(
                    name="backend/app/routers/documents.py",
                    path="backend/app/routers/documents.py",
                    artifact_type=ArtifactType.CODE,
                    content=SAMPLE_FASTAPI_CODE,
                )
            ],
            usage=LLMUsage(prompt_tokens=10, completion_tokens=10),
        )


class _SpyFrontendAgent(BaseAgent[_DummyOut]):
    role = AgentRole.FRONTEND
    system_prompt = "Frontend"
    output_schema = _DummyOut

    def __init__(self, llm: LLMClient) -> None:
        super().__init__(llm)
        self.received_api_contract_ts: str = ""

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.prompt

    def to_result(self, parsed: _DummyOut, usage: LLMUsage) -> AgentResult:
        return AgentResult(summary="ok", usage=usage)

    async def run(self, ctx: AgentContext) -> AgentResult:
        self.received_api_contract_ts = str(ctx.prior_artifacts.get("api_contract_ts") or "")
        return AgentResult(
            summary="Built typed React client",
            artifacts=[
                ArtifactSpec(
                    name="frontend/src/App.tsx",
                    path="frontend/src/App.tsx",
                    artifact_type=ArtifactType.CODE,
                    content="import type { DocumentRead } from './api/generated-types';\n",
                )
            ],
            usage=LLMUsage(prompt_tokens=10, completion_tokens=10),
        )


async def test_orchestrator_auto_syncs_contracts_between_backend_and_frontend(
    db_session: AsyncSession,
    workspaces_dir: Path,
):
    run = Run(project_name="nexus-e4", prompt="Build Nexus RAG API + UI")
    db_session.add(run)
    await db_session.commit()

    registry = AgentRegistry()
    registry.register(_FakeBackendAgent(_NoopLLM()))
    fe_spy = _SpyFrontendAgent(_NoopLLM())
    registry.register(fe_spy)

    orch = FactoryOrchestrator(db_session, registry, workspaces_dir)
    state = await orch.start_run(
        run.id,
        [
            TaskStep(agent_role=AgentRole.BACKEND, title="Build backend"),
            TaskStep(agent_role=AgentRole.FRONTEND, title="Build frontend"),
        ],
    )

    assert state["status"] == RunStatus.COMPLETED.value
    assert "export interface DocumentRead {" in fe_spy.received_api_contract_ts
    assert 'path: "/api/documents"' in fe_spy.received_api_contract_ts

    ws_root = workspaces_dir / run.id
    assert (ws_root / "docs" / "openapi_contract.json").is_file()
    assert (ws_root / "frontend" / "src" / "api" / "generated-types.ts").is_file()
    assert (ws_root / ".factory" / "telemetry.json").is_file()
    ok, _ = verify_typescript_contract(ws_root)
    assert ok is True


async def test_k2_run_telemetry_endpoint_returns_waves_tools_and_contract(
    client,
    db_session: AsyncSession,
    workspaces_dir: Path,
):
    run = Run(project_name="nexus-k2", prompt="Build Nexus telemetry demo")
    db_session.add(run)
    await db_session.commit()

    tel_dir = workspaces_dir / run.id / ".factory"
    tel_dir.mkdir(parents=True, exist_ok=True)
    (tel_dir / "telemetry.json").write_text(
        json.dumps(
            {
                "subtask_waves": [
                    {
                        "task_id": "t1",
                        "agent_role": "backend",
                        "subtasks": [
                            {
                                "id": "T1",
                                "title": "Models",
                                "mode": "tool_loop",
                                "files_written": ["backend/models.py"],
                                "prompt_tokens": 120,
                                "completion_tokens": 45,
                                "estimated_cost_usd": "0.000400",
                                "duration_ms": 320,
                                "summary": "Wrote models",
                            }
                        ],
                    }
                ],
                "tool_audit": [
                    {
                        "task_id": "t1",
                        "agent_role": "backend",
                        "subtask_id": "T1",
                        "turn": 1,
                        "tool_name": "write_file",
                        "path": "backend/models.py",
                        "ok": True,
                        "error": None,
                        "bytes_processed": 512,
                        "duration_ms": 4,
                    }
                ],
                "contract_sync": {
                    "source": "python_ast",
                    "schemas_count": 2,
                    "endpoints_count": 2,
                    "schema_names": ["DocumentCreate", "DocumentRead"],
                    "endpoints": ["GET /api/documents", "POST /api/documents"],
                },
            }
        ),
        encoding="utf-8",
    )

    resp = await client.get(f"/runs/{run.id}/telemetry")
    assert resp.status_code == 200
    body = resp.json()
    assert body["run_id"] == run.id
    assert len(body["subtask_waves"]) == 1
    assert body["tool_audit"][0]["tool_name"] == "write_file"
    assert body["contract_sync"]["schemas_count"] == 2
