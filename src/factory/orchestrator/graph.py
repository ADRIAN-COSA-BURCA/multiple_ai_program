"""Minimal LangGraph Hub-and-Spoke orchestrator wired to SQLAlchemy persistence."""

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.adaptive.runtime import (
    record_failure_diagnosis,
    record_task_metric,
    resolve_adaptive_context,
)
from factory.agents.base import AgentContext
from factory.agents.registry import AgentRegistry
from factory.config import get_settings
from factory.db.base import utcnow
from factory.db.models import AdaptiveDecision, Artifact, GateDecision, Run, Task
from factory.orchestrator.state import OrchestratorState, TaskStep
from factory.orchestrator.task_executor import (
    execute_role_subtasks,
    parse_tasks_markdown,
    partition_tasks_for_role,
)
from factory.schemas.common import AgentRole, ArtifactType, GateDecisionType, RunStatus, TaskStatus
from factory.tools.approvals import evaluate_gate_policy, load_approval_policy
from factory.tools.artifacts import ArtifactStore
from factory.tools.contract_sync import sync_backend_contracts
from factory.tools.git import GitError, GitTool
from factory.tools.workspace import WorkspaceTool, resolve_run_workspace_path

logger = logging.getLogger(__name__)


class OwnershipError(ValueError):
    """An agent tried to overwrite a file owned by another agent role."""


# QA and Security adversarial auto-fix may patch files produced by earlier agents.
_FOREIGN_OVERWRITE_ALLOWED = {AgentRole.QA.value, AgentRole.SECURITY.value}


def _norm_path(p: str) -> str:
    p = p.replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p.lower()


def _append_run_telemetry(
    workspace_root: Path,
    *,
    task_id: str,
    agent_role: str,
    raw_output: dict[str, Any] | None = None,
    contract_summary: dict[str, Any] | None = None,
) -> None:
    """Persist Stage E1/E2/E4 execution telemetry to `.factory/telemetry.json`."""
    subtasks = (
        list(raw_output.get("subtask_execution") or [])
        if isinstance(raw_output, dict)
        else []
    )
    direct_tools = (
        list(raw_output.get("tool_audit") or [])
        if isinstance(raw_output, dict)
        else []
    )
    if not subtasks and not direct_tools and not contract_summary:
        return

    tel_path = workspace_root / ".factory" / "telemetry.json"
    data: dict[str, Any] = {"subtask_waves": [], "tool_audit": [], "contract_sync": None}
    if tel_path.is_file():
        try:
            loaded = json.loads(tel_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data.update(loaded)
        except (OSError, json.JSONDecodeError):
            pass

    if subtasks:
        data.setdefault("subtask_waves", []).append(
            {"task_id": task_id, "agent_role": agent_role, "subtasks": subtasks}
        )
        for st in subtasks:
            for entry in st.get("tool_audit") or []:
                if isinstance(entry, dict):
                    data.setdefault("tool_audit", []).append(
                        {
                            "task_id": task_id,
                            "agent_role": agent_role,
                            "subtask_id": st.get("id"),
                            **entry,
                        }
                    )

    for entry in direct_tools:
        if isinstance(entry, dict):
            data.setdefault("tool_audit", []).append(
                {"task_id": task_id, "agent_role": agent_role, **entry}
            )

    if contract_summary is not None:
        data["contract_sync"] = contract_summary

    tel_path.parent.mkdir(parents=True, exist_ok=True)
    tel_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


class FactoryOrchestrator:
    """Hub-and-Spoke LangGraph orchestrator for sequential agent execution and human gates.

    The hub decides what happens next from the database state, the spoke runs one agent
    task, and gate_check pauses the run until a human decision is recorded. Because every
    decision is derived from the database, a run can be resumed by simply invoking the
    graph again.
    """

    def __init__(
        self,
        session: AsyncSession,
        registry: AgentRegistry,
        workspaces_dir: Path,
        *,
        git_commits: bool = False,
    ) -> None:
        self._session = session
        self._registry = registry
        self._workspaces_dir = workspaces_dir
        self._git_commits = git_commits

    async def start_run(self, run_id: str, steps: list[TaskStep]) -> OrchestratorState:
        """Seed tasks for a run (if not yet created) and execute until completion or a gate."""
        run = await self._get_run(run_id)
        existing_tasks = await self._get_tasks(run_id)
        if not existing_tasks:
            prev_id: str | None = None
            for idx, step in enumerate(steps):
                task = Task(
                    run_id=run.id,
                    agent_role=step.agent_role.value,
                    title=step.title,
                    description=step.description,
                    sequence=idx,
                    status=TaskStatus.PENDING.value,
                    depends_on=[prev_id] if prev_id else [],
                )
                self._session.add(task)
                await self._session.flush()
                prev_id = task.id

        run.status = RunStatus.RUNNING.value
        await self._session.commit()
        return await self._execute_graph(run_id, steps)

    async def resume_run(
        self, run_id: str, steps: list[TaskStep], *, retry_failed: bool = False
    ) -> OrchestratorState:
        """Resume a paused run (after a gate decision) or, optionally, retry failed tasks."""
        run = await self._get_run(run_id)
        if retry_failed:
            for task in await self._get_tasks(run_id):
                if task.status == TaskStatus.FAILED.value:
                    task.status = TaskStatus.PENDING.value
                    task.result_summary = None
                    task.started_at = None
                    task.finished_at = None
            run.status = RunStatus.RUNNING.value
            await self._session.commit()
        return await self._execute_graph(run_id, steps)

    async def _execute_graph(self, run_id: str, steps: list[TaskStep]) -> OrchestratorState:
        gate_by_seq = {idx: step.gate_after for idx, step in enumerate(steps) if step.gate_after}
        run_obj = await self._get_run(run_id)
        ws_path = resolve_run_workspace_path(
            self._workspaces_dir,
            run_id,
            target_dir=run_obj.target_dir,
        )
        workspace = WorkspaceTool(ws_path)
        artifact_store = ArtifactStore(self._session, workspace)

        async def hub_node(state: OrchestratorState) -> dict[str, Any]:
            run = await self._get_run(run_id)
            tasks = await self._get_tasks(run_id)
            completed_ids = [t.id for t in tasks if t.status == TaskStatus.COMPLETED.value]

            # 0. Never run past a failed task; it must be retried explicitly.
            failed = next((t for t in tasks if t.status == TaskStatus.FAILED.value), None)
            if failed is not None:
                run.status = RunStatus.FAILED.value
                await self._session.commit()
                return {
                    "next_action": "end",
                    "current_task_id": failed.id,
                    "pending_gate_name": None,
                    "completed_task_ids": completed_ids,
                    "status": run.status,
                    "error": failed.result_summary or "A task failed",
                }

            # 1. Check if any completed task has an unapproved gate_after.
            for task in tasks:
                if task.status != TaskStatus.COMPLETED.value:
                    continue
                gate_name = gate_by_seq.get(task.sequence)
                if not gate_name:
                    continue
                latest = await self._latest_gate_decision(run_id, gate_name)
                if latest is None or latest.decision != GateDecisionType.APPROVED.value:
                    return {
                        "next_action": "gate_check",
                        "pending_gate_name": gate_name,
                        "current_task_id": task.id,
                        "completed_task_ids": completed_ids,
                        "status": run.status,
                    }

            # 2. Pick the next pending task (or safe Backend || Frontend parallel pair if enabled).
            pending_tasks = [t for t in tasks if t.status == TaskStatus.PENDING.value]
            if pending_tasks:
                settings = get_settings()
                if (
                    settings.adaptive_parallel_execution_enabled
                    and settings.adaptive_max_workers_per_run >= 2
                    and len(pending_tasks) >= 2
                    and pending_tasks[0].agent_role == AgentRole.BACKEND.value
                    and pending_tasks[1].agent_role == AgentRole.FRONTEND.value
                    and pending_tasks[0].sequence not in gate_by_seq
                ):
                    return {
                        "next_action": "parallel_spoke",
                        "current_task_id": pending_tasks[0].id,
                        "parallel_task_ids": [pending_tasks[0].id, pending_tasks[1].id],
                        "pending_gate_name": None,
                        "completed_task_ids": completed_ids,
                        "status": RunStatus.RUNNING.value,
                    }
                next_task = pending_tasks[0]
                return {
                    "next_action": "spoke",
                    "current_task_id": next_task.id,
                    "parallel_task_ids": [],
                    "pending_gate_name": None,
                    "completed_task_ids": completed_ids,
                    "status": RunStatus.RUNNING.value,
                }

            # 3. All tasks finished and all gates approved.
            run.status = RunStatus.COMPLETED.value
            await self._session.commit()
            return {
                "next_action": "end",
                "current_task_id": None,
                "pending_gate_name": None,
                "completed_task_ids": completed_ids,
                "status": run.status,
            }

        async def spoke_node(state: OrchestratorState) -> dict[str, Any]:
            task_id = state["current_task_id"]
            if not task_id:
                return {"next_action": "end", "error": "No task selected by hub"}

            run = await self._get_run(run_id)
            task = await self._session.get(Task, task_id)
            if task is None:
                return {"next_action": "end", "error": f"Task not found: {task_id}"}

            task.status = TaskStatus.RUNNING.value
            task.started_at = utcnow()
            await self._session.commit()

            t0 = time.monotonic()
            selected_profile_id: str | None = None
            selected_profile_key: str | None = None
            settings = get_settings()
            ws_files: list[str] = []

            try:
                role = AgentRole(task.agent_role)
                agent = self._registry.get(role)
                prior = await self._load_prior_artifacts(run_id, workspace)
                gate_name = gate_by_seq.get(task.sequence)
                feedback: str | None = None
                if gate_name:
                    latest_gd = await self._latest_gate_decision(run_id, gate_name)
                    if (
                        latest_gd is not None
                        and latest_gd.decision == GateDecisionType.CHANGES_REQUESTED.value
                    ):
                        feedback = latest_gd.comment or "Please revise and improve the output."

                extra_specialist_instructions: str | None = None
                if settings.adaptive_agents_enabled and settings.adaptive_agents_mode != "off":
                    ws_files = workspace.list_files()
                    (
                        extra_specialist_instructions,
                        selected_profile_id,
                        selected_profile_key,
                    ) = await resolve_adaptive_context(
                        self._session, settings, run, task, role, ws_files
                    )

                ctx = AgentContext(
                    run_id=run.id,
                    task_id=task.id,
                    project_name=run.project_name,
                    prompt=run.prompt,
                    task_title=task.title,
                    task_description=task.description,
                    prior_artifacts=prior,
                    workspace_root=str(workspace.root),
                    reviewer_feedback=feedback,
                    extra_specialist_instructions=extra_specialist_instructions,
                )
                role_subtasks = (
                    partition_tasks_for_role(
                        parse_tasks_markdown(str(prior.get("tasks") or "")),
                        role,
                    )
                    if settings.per_task_execution_enabled
                    and role in (AgentRole.BACKEND, AgentRole.FRONTEND)
                    and prior.get("tasks")
                    else []
                )
                if len(role_subtasks) >= 2:
                    result = await execute_role_subtasks(
                        agent=agent,
                        base_ctx=ctx,
                        role=role,
                        subtasks=role_subtasks,
                        workspace=workspace,
                        max_subtasks=settings.per_task_max_subtasks,
                        use_tool_loop=settings.agent_tool_loop_enabled,
                        tool_loop_max_turns=settings.agent_tool_loop_max_turns,
                    )
                else:
                    result = await agent.run(ctx)

                await self._assert_no_foreign_overwrite(run.id, role, result.artifacts)
                for spec in result.artifacts:
                    await artifact_store.save(
                        run_id=run.id,
                        task_id=task.id,
                        name=spec.name,
                        artifact_type=spec.artifact_type,
                        path=spec.path,
                        content=spec.content,
                    )

                # Stage E4: Contract-First OpenAPI -> TypeScript Sync after Backend completes
                contract_summary: dict[str, Any] | None = None
                if role == AgentRole.BACKEND and settings.contract_sync_enabled:
                    contract = sync_backend_contracts(workspace)
                    if contract is not None:
                        await artifact_store.save(
                            run_id=run.id,
                            task_id=None,
                            name="api_contract_json",
                            artifact_type=ArtifactType.JSON,
                            path="docs/openapi_contract.json",
                            content=contract.openapi_json,
                        )
                        await artifact_store.save(
                            run_id=run.id,
                            task_id=None,
                            name="api_contract_ts",
                            artifact_type=ArtifactType.CODE,
                            path="frontend/src/api/generated-types.ts",
                            content=contract.typescript_code,
                        )
                        contract_summary = {
                            "source": contract.source,
                            "schemas_count": len(contract.schemas),
                            "endpoints_count": len(contract.endpoints),
                            "schema_names": [s.name for s in contract.schemas[:30]],
                            "endpoints": [
                                f"{e.method} {e.path}" for e in contract.endpoints[:40]
                            ],
                        }

                # Upgrade K2: Persist E1 Tool Audit + E2 Sub-Task Waves + E4 Contract Sync
                _append_run_telemetry(
                    workspace.root,
                    task_id=task.id,
                    agent_role=role.value,
                    raw_output=result.raw_output if isinstance(result.raw_output, dict) else None,
                    contract_summary=contract_summary,
                )

                task.status = TaskStatus.COMPLETED.value
                task.result_summary = result.summary
                task.prompt_tokens += result.usage.prompt_tokens
                task.completion_tokens += result.usage.completion_tokens
                task.estimated_cost_usd += result.usage.estimated_cost_usd
                task.finished_at = utcnow()

                run.prompt_tokens += result.usage.prompt_tokens
                run.completion_tokens += result.usage.completion_tokens
                run.estimated_cost_usd += result.usage.estimated_cost_usd
                if settings.adaptive_agents_enabled and settings.adaptive_agents_mode != "off":
                    await record_task_metric(
                        self._session,
                        run_id=run.id,
                        task_id=task.id,
                        profile_id=selected_profile_id,
                        profile_key=selected_profile_key or f"role:{role.value}",
                        verified_passed=True,
                        prompt_tokens=result.usage.prompt_tokens,
                        completion_tokens=result.usage.completion_tokens,
                        estimated_cost_usd=result.usage.estimated_cost_usd,
                        duration_ms=int((time.monotonic() - t0) * 1000),
                    )
                commit_message = f"{task.sequence + 1:02d} {role.value}: {task.title}"
                await self._session.commit()
            except Exception as exc:
                # Discard any half-finished work (e.g. flushed artifact rows) so the
                # session is usable again, then record the failure on fresh objects.
                logger.exception("Task %s failed", task_id)
                await self._session.rollback()
                failed_run = await self._get_run(run_id)
                failed_task = await self._session.get(Task, task_id)
                if failed_task is not None:
                    failed_task.status = TaskStatus.FAILED.value
                    failed_task.result_summary = f"{type(exc).__name__}: {exc}"
                    failed_task.finished_at = utcnow()
                failed_run.status = RunStatus.FAILED.value
                if settings.adaptive_agents_enabled and settings.adaptive_agents_mode != "off":
                    await record_failure_diagnosis(
                        self._session,
                        run=failed_run,
                        task_id=task_id,
                        error_message=f"{type(exc).__name__}: {exc}",
                        workspace_files=ws_files,
                    )
                await self._session.commit()
                return {
                    "next_action": "end",
                    "status": RunStatus.FAILED.value,
                    "error": str(exc),
                }

            await self._commit_workspace(workspace.root, commit_message)
            return {"status": RunStatus.RUNNING.value, "error": None}

        async def parallel_spoke_node(state: OrchestratorState) -> dict[str, Any]:
            """Execute disjoint Backend || Frontend tasks concurrently with ownership checks."""
            pair_ids = list(state.get("parallel_task_ids") or [])
            if len(pair_ids) != 2:
                return {"next_action": "end", "error": "Invalid parallel task pair"}

            run = await self._get_run(run_id)
            pair_tasks: list[Task] = []
            for tid in pair_ids:
                t = await self._session.get(Task, tid)
                if t is None:
                    return {"next_action": "end", "error": f"Task not found: {tid}"}
                t.status = TaskStatus.RUNNING.value
                t.started_at = utcnow()
                pair_tasks.append(t)
            await self._session.commit()

            t0 = time.monotonic()
            settings = get_settings()
            ws_files = workspace.list_files()
            try:
                prior = await self._load_prior_artifacts(run_id, workspace)
                agents_and_ctxs: list[
                    tuple[Task, AgentRole, Any, AgentContext, str | None, str | None]
                ] = []
                for t in pair_tasks:
                    role = AgentRole(t.agent_role)
                    agent = self._registry.get(role)
                    extra_instr: str | None = None
                    prof_id: str | None = None
                    prof_key: str | None = None
                    if settings.adaptive_agents_enabled and settings.adaptive_agents_mode != "off":
                        extra_instr, prof_id, prof_key = await resolve_adaptive_context(
                            self._session, settings, run, t, role, ws_files
                        )
                    ctx = AgentContext(
                        run_id=run.id,
                        task_id=t.id,
                        project_name=run.project_name,
                        prompt=run.prompt,
                        task_title=t.title,
                        task_description=t.description,
                        prior_artifacts=prior,
                        workspace_root=str(workspace.root),
                        extra_specialist_instructions=extra_instr,
                    )
                    agents_and_ctxs.append((t, role, agent, ctx, prof_id, prof_key))

                # Run pure async LLM calls concurrently (zero concurrent DB session access!)
                results = await asyncio.gather(
                    *(agent.run(ctx) for _, _, agent, ctx, _, _ in agents_and_ctxs),
                    return_exceptions=True,
                )
                for res in results:
                    if isinstance(res, BaseException):
                        raise res

                # Enforce strict disjoint file ownership between parallel workers before writing
                seen_paths: dict[str, str] = {}
                for (_, role, _, _, _, _), res in zip(agents_and_ctxs, results, strict=True):
                    for spec in res.artifacts:
                        norm = _norm_path(spec.path)
                        if norm in seen_paths and seen_paths[norm] != role.value:
                            raise OwnershipError(
                                f"Parallel collision: '{role.value}' and '{seen_paths[norm]}' "
                                f"both attempted to write '{spec.path}'"
                            )
                        seen_paths[norm] = role.value

                elapsed_ms = int((time.monotonic() - t0) * 1000)
                for (t, role, _, _, prof_id, prof_key), res in zip(
                    agents_and_ctxs, results, strict=True
                ):
                    await self._assert_no_foreign_overwrite(run.id, role, res.artifacts)
                    for spec in res.artifacts:
                        await artifact_store.save(
                            run_id=run.id,
                            task_id=t.id,
                            name=spec.name,
                            artifact_type=spec.artifact_type,
                            path=spec.path,
                            content=spec.content,
                        )
                    t.status = TaskStatus.COMPLETED.value
                    t.result_summary = res.summary
                    t.prompt_tokens += res.usage.prompt_tokens
                    t.completion_tokens += res.usage.completion_tokens
                    t.estimated_cost_usd += res.usage.estimated_cost_usd
                    t.finished_at = utcnow()
                    run.prompt_tokens += res.usage.prompt_tokens
                    run.completion_tokens += res.usage.completion_tokens
                    run.estimated_cost_usd += res.usage.estimated_cost_usd
                    if settings.adaptive_agents_enabled and settings.adaptive_agents_mode != "off":
                        await record_task_metric(
                            self._session,
                            run_id=run.id,
                            task_id=t.id,
                            profile_id=prof_id,
                            profile_key=prof_key or f"role:{role.value}",
                            verified_passed=True,
                            prompt_tokens=res.usage.prompt_tokens,
                            completion_tokens=res.usage.completion_tokens,
                            estimated_cost_usd=res.usage.estimated_cost_usd,
                            duration_ms=elapsed_ms,
                        )

                self._session.add(
                    AdaptiveDecision(
                        run_id=run.id,
                        task_id=pair_tasks[0].id,
                        decision_type="parallel_execution",
                        diagnosis_category="covered",
                        matched_candidates_json=[],
                        selected_profile_key="backend+frontend",
                        reason=(
                            f"Executed Backend || Frontend concurrently in {elapsed_ms}ms "
                            f"with verified disjoint file ownership ({len(seen_paths)} files)."
                        ),
                    )
                )
                await self._session.commit()
            except Exception as exc:
                logger.exception("Parallel tasks %s failed", pair_ids)
                await self._session.rollback()
                failed_run = await self._get_run(run_id)
                for tid in pair_ids:
                    ft = await self._session.get(Task, tid)
                    if ft is not None and ft.status != TaskStatus.COMPLETED.value:
                        ft.status = TaskStatus.FAILED.value
                        ft.result_summary = f"{type(exc).__name__}: {exc}"
                        ft.finished_at = utcnow()
                failed_run.status = RunStatus.FAILED.value
                if settings.adaptive_agents_enabled and settings.adaptive_agents_mode != "off":
                    await record_failure_diagnosis(
                        self._session,
                        run=failed_run,
                        task_id=pair_ids[0],
                        error_message=f"{type(exc).__name__}: {exc}",
                        workspace_files=ws_files,
                    )
                await self._session.commit()
                return {
                    "next_action": "end",
                    "status": RunStatus.FAILED.value,
                    "error": str(exc),
                }

            await self._commit_workspace(
                workspace.root,
                (
                    f"{pair_tasks[0].sequence + 1:02d}-{pair_tasks[1].sequence + 1:02d} "
                    "parallel: backend + frontend"
                ),
            )
            return {"status": RunStatus.RUNNING.value, "error": None}

        async def gate_check_node(state: OrchestratorState) -> dict[str, Any]:
            run = await self._get_run(run_id)
            gate_name = state.get("pending_gate_name") or ""
            latest = await self._latest_gate_decision(run_id, gate_name)
            handled = list(state.get("handled_feedback_ids") or [])

            if latest is None:
                settings = get_settings()
                if settings.smart_approvals_enabled:
                    policy, policy_source = load_approval_policy(
                        workspace.root,
                        allow_default_fallback=not settings.smart_approvals_require_policy_file,
                    )
                    if policy is not None:
                        prior = await self._load_prior_artifacts(run_id, workspace)
                        design_text = "\n".join(
                            str(prior.get(k) or "")
                            for k in ("architecture", "auth_spec", "gap_analysis")
                        )
                        evaluation = evaluate_gate_policy(
                            policy,
                            policy_source=policy_source,
                            gate_name=gate_name,
                            prompt=run.prompt,
                            changed_paths=workspace.list_files(),
                            design_text=design_text,
                            security_review_text=str(prior.get("security_review") or ""),
                        )
                        if evaluation.auto_approved:
                            self._session.add(
                                GateDecision(
                                    run_id=run_id,
                                    task_id=state.get("current_task_id"),
                                    gate_name=gate_name,
                                    decision=GateDecisionType.APPROVED.value,
                                    decided_by=f"policy:{evaluation.policy_source}",
                                    comment="; ".join(evaluation.reasons),
                                )
                            )
                            run.status = RunStatus.RUNNING.value
                            await self._session.commit()
                            logger.info(
                                "Run %s: Gate '%s' auto-approved by %s (%s)",
                                run_id,
                                gate_name,
                                evaluation.policy_source,
                                "; ".join(evaluation.reasons),
                            )
                            return {"next_action": "spoke", "status": run.status}
                        logger.info(
                            "Run %s: Gate '%s' requires human approval (%s)",
                            run_id,
                            gate_name,
                            "; ".join(evaluation.reasons),
                        )

                run.status = RunStatus.AWAITING_APPROVAL.value
                await self._session.commit()
                return {"next_action": "end", "status": run.status}

            if latest.decision == GateDecisionType.CHANGES_REQUESTED.value:
                gated_task_id = state.get("current_task_id")
                gated_task = (
                    await self._session.get(Task, gated_task_id) if gated_task_id else None
                )
                already_reworked_after_decision = (
                    gated_task is not None
                    and gated_task.status == TaskStatus.COMPLETED.value
                    and gated_task.finished_at is not None
                    and latest.created_at is not None
                    and gated_task.finished_at > latest.created_at
                )
                if (
                    latest.id not in handled
                    and gated_task is not None
                    and not already_reworked_after_decision
                ):
                    # Re-run the gated task once with the reviewer's feedback, producing v2+.
                    gated_task.status = TaskStatus.PENDING.value
                    gated_task.result_summary = None
                    gated_task.started_at = None
                    gated_task.finished_at = None
                    run.status = RunStatus.RUNNING.value
                    await self._session.commit()
                    handled.append(latest.id)
                    return {
                        "next_action": "spoke",
                        "status": run.status,
                        "handled_feedback_ids": handled,
                    }

                run.status = RunStatus.AWAITING_APPROVAL.value
                await self._session.commit()
                return {"next_action": "end", "status": run.status}

            if latest.decision == GateDecisionType.REJECTED.value:
                run.status = RunStatus.CANCELLED.value
                await self._session.commit()
                return {"next_action": "end", "status": run.status}

            run.status = RunStatus.RUNNING.value
            await self._session.commit()
            return {"next_action": "spoke", "status": run.status}

        def route_from_hub(state: OrchestratorState) -> str:
            action = state.get("next_action", "end")
            if action == "spoke":
                return "spoke"
            if action == "parallel_spoke":
                return "parallel_spoke"
            if action == "gate_check":
                return "gate_check"
            return END

        def route_from_spoke(state: OrchestratorState) -> str:
            if state.get("error"):
                return END
            return "hub"

        def route_from_gate(state: OrchestratorState) -> str:
            if state.get("next_action") == "end":
                return END
            return "hub"

        builder = StateGraph(OrchestratorState)
        builder.add_node("hub", hub_node)
        builder.add_node("spoke", spoke_node)
        builder.add_node("parallel_spoke", parallel_spoke_node)
        builder.add_node("gate_check", gate_check_node)

        builder.add_edge(START, "hub")
        builder.add_conditional_edges(
            "hub",
            route_from_hub,
            {
                "spoke": "spoke",
                "parallel_spoke": "parallel_spoke",
                "gate_check": "gate_check",
                END: END,
            },
        )
        builder.add_conditional_edges("spoke", route_from_spoke, {"hub": "hub", END: END})
        builder.add_conditional_edges("parallel_spoke", route_from_spoke, {"hub": "hub", END: END})
        builder.add_conditional_edges("gate_check", route_from_gate, {"hub": "hub", END: END})

        graph = builder.compile()
        initial_state: OrchestratorState = {
            "run_id": run_id,
            "completed_task_ids": [],
            "handled_feedback_ids": [],
            "error": None,
        }
        # Each task takes up to 3 graph steps (hub -> spoke -> hub), plus gate checks.
        config = {"recursion_limit": max(50, len(steps) * 6 + 10)}
        return await graph.ainvoke(initial_state, config=config)

    async def _commit_workspace(self, root: Path, message: str) -> None:
        """Commit the workspace to its own Git repo. Never fails the run."""
        if not self._git_commits:
            return
        try:
            await asyncio.to_thread(GitTool(root).commit_all, message)
        except GitError as exc:
            logger.warning("Workspace git commit skipped: %s", exc)

    async def _assert_no_foreign_overwrite(
        self, run_id: str, role: AgentRole, specs: list[Any]
    ) -> None:
        """Reject writes to a path first created by a different agent role."""
        if not specs or role.value in _FOREIGN_OVERWRITE_ALLOWED:
            return
        stmt = (
            select(Artifact.path, Task.agent_role)
            .outerjoin(Task, Artifact.task_id == Task.id)
            .where(Artifact.run_id == run_id)
            .order_by(Artifact.created_at.asc(), Artifact.version.asc())
        )
        owners: dict[str, str] = {}
        for path, owner in (await self._session.execute(stmt)).all():
            owners.setdefault(_norm_path(path), owner or "system")  # first writer owns the path
        for spec in specs:
            owner = owners.get(_norm_path(spec.path))
            if owner is not None and owner != role.value:
                raise OwnershipError(
                    f"{role.value} may not overwrite '{spec.path}' (owned by {owner})"
                )

    async def _get_run(self, run_id: str) -> Run:
        run = await self._session.get(Run, run_id)
        if run is None:
            raise LookupError(f"Run not found: {run_id}")
        return run

    async def _get_tasks(self, run_id: str) -> list[Task]:
        stmt = select(Task).where(Task.run_id == run_id).order_by(Task.sequence.asc())
        return list((await self._session.execute(stmt)).scalars().all())

    async def _latest_gate_decision(self, run_id: str, gate_name: str) -> GateDecision | None:
        stmt = (
            select(GateDecision)
            .where(GateDecision.run_id == run_id, GateDecision.gate_name == gate_name)
            .order_by(GateDecision.created_at.desc())
            .limit(1)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def _load_prior_artifacts(self, run_id: str, workspace: WorkspaceTool) -> dict[str, str]:
        stmt = (
            select(Artifact)
            .where(Artifact.run_id == run_id)
            .order_by(Artifact.name.asc(), Artifact.version.asc())
        )
        artifacts = list((await self._session.execute(stmt)).scalars().all())
        latest_by_name: dict[str, Artifact] = {}
        for art in artifacts:
            latest_by_name[art.name] = art
        out: dict[str, str] = {}
        for name, art in latest_by_name.items():
            if workspace.exists(art.path):
                out[name] = workspace.read_text(art.path)
        return out
