"""Command-line entry point: `factory run` and `factory ingest`."""

import argparse
import asyncio
import sys
from pathlib import Path

from sqlalchemy import select

from factory.config import Settings, get_settings
from factory.db.models import Artifact, GateDecision, Run, Task
from factory.db.session import get_engine, get_sessionmaker
from factory.llm import create_llm_client
from factory.pipelines import execute_apply_fixes, execute_run
from factory.schemas.common import GateDecisionType, RunMode, RunStatus
from factory.schemas.run import RunCreate


def _ask_decision(gate_name: str) -> tuple[GateDecisionType, str | None]:
    while True:
        answer = (
            input(f"Gate '{gate_name}': approve, request changes, or reject? [a/c/r] ")
            .strip()
            .lower()
        )
        if answer in {"a", "approve", "y", "yes"}:
            return GateDecisionType.APPROVED, None
        if answer in {"c", "changes", "rework"}:
            feedback = input("Requested changes: ").strip()
            if feedback:
                return GateDecisionType.CHANGES_REQUESTED, feedback
            print("Please enter feedback describing the requested changes.")
        if answer in {"r", "reject", "n", "no"}:
            return GateDecisionType.REJECTED, input("Reason (optional): ").strip() or None


async def _print_summary(session, run: Run, workspace: Path) -> None:
    tasks = (
        await session.execute(select(Task).where(Task.run_id == run.id).order_by(Task.sequence))
    ).scalars()
    artifacts = (
        await session.execute(
            select(Artifact).where(Artifact.run_id == run.id).order_by(Artifact.created_at)
        )
    ).scalars()

    print(f"\nRun {run.id}  status: {run.status}")
    print("Tasks:")
    for task in tasks:
        print(f"  {task.sequence + 1}. [{task.status}] {task.agent_role}: {task.title}")
        if task.status == "failed" and task.result_summary:
            print(f"     error: {task.result_summary}")
    print("Artifacts:")
    for art in artifacts:
        print(f"  {art.path} (v{art.version}, {art.size_bytes} bytes)")
    print(
        f"Tokens: {run.prompt_tokens} in / {run.completion_tokens} out   "
        f"Estimated cost: ${run.estimated_cost_usd}"
    )
    print(f"Workspace: {workspace}")


async def _run(args: argparse.Namespace, settings: Settings) -> int:
    mode = RunMode.INGEST_EXISTING if args.command == "ingest" else RunMode.BUILD_NEW
    source_path = getattr(args, "source", None)
    payload = RunCreate(
        project_name=args.project,
        prompt=args.prompt,
        mode=mode,
        source_path=source_path,
    )
    llm = create_llm_client(settings)
    print(f"LLM provider: {llm.provider} ({llm.model})")

    try:
        async with get_sessionmaker()() as session:
            run = Run(
                project_name=payload.project_name,
                prompt=payload.prompt,
                mode=payload.mode.value,
                source_path=payload.source_path,
            )
            session.add(run)
            await session.commit()
            workspace = (settings.workspaces_dir / run.id).resolve()
            print(f"Created run {run.id} ({payload.mode.value})")

            while True:
                state = await execute_run(session, run.id, llm, settings.workspaces_dir)
                await session.refresh(run)
                if run.status != RunStatus.AWAITING_APPROVAL.value:
                    break

                gate_name = state.get("pending_gate_name") or "gate"
                print(f"\nPaused at gate '{gate_name}'. Review the documents in:")
                print(f"  {workspace / 'docs'}")
                if args.yes:
                    decision, comment = GateDecisionType.APPROVED, "Auto-approved (--yes)"
                    print("Auto-approving (--yes).")
                elif sys.stdin.isatty():
                    decision, comment = _ask_decision(gate_name)
                else:
                    print("No terminal available for approval; the run stays paused.")
                    print(f"Approve with POST /runs/{run.id}/gates then POST /runs/{run.id}/resume")
                    break
                session.add(
                    GateDecision(
                        run_id=run.id,
                        gate_name=gate_name,
                        decision=decision.value,
                        comment=comment,
                        decided_by="cli",
                    )
                )
                await session.commit()

            await _print_summary(session, run, workspace)
            if (
                args.command == "ingest"
                and getattr(args, "apply", False)
                and run.status == RunStatus.COMPLETED.value
            ):
                print("\nApplying approved fix plan to disposable working copy...")
                ver = await execute_apply_fixes(session, run.id, llm, settings.workspaces_dir)
                await session.refresh(run)
                print(
                    f"Verification verdict: {ver['status']} "
                    f"(baseline: {ver['baseline']['passed_count']} passed / "
                    f"{ver['baseline']['failed_count']} failed -> "
                    f"final: {ver['final']['passed_count']} passed / "
                    f"{ver['final']['failed_count']} failed)"
                )
            ok = {RunStatus.COMPLETED.value, RunStatus.AWAITING_APPROVAL.value}
            return 0 if run.status in ok else 1
    finally:
        await get_engine().dispose()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="factory", description="Personal AI Software Factory")
    sub = parser.add_subparsers(dest="command", required=True)

    run_cmd = sub.add_parser("run", help="Build a new project from a prompt")
    run_cmd.add_argument("--project", required=True, help="Project slug, e.g. todo-api")
    run_cmd.add_argument("--prompt", required=True, help="What to build")
    run_cmd.add_argument(
        "--provider",
        choices=["gemini", "openai", "anthropic", "ollama", "fake"],
        help="Override LLM_PROVIDER (fake = offline demo, no API key needed)",
    )
    run_cmd.add_argument("--yes", action="store_true", help="Auto-approve human gates")

    ingest_cmd = sub.add_parser("ingest", help="Scan an existing repo and run gap analysis")
    ingest_cmd.add_argument("--project", required=True, help="Project slug, e.g. legacy-api")
    ingest_cmd.add_argument("--source", required=True, help="Local directory path or Git URL")
    ingest_cmd.add_argument("--prompt", required=True, help="Improvement or refactoring goal")
    ingest_cmd.add_argument(
        "--provider",
        choices=["gemini", "openai", "anthropic", "ollama", "fake"],
        help="Override LLM_PROVIDER (fake = offline demo, no API key needed)",
    )
    ingest_cmd.add_argument("--yes", action="store_true", help="Auto-approve human gates")
    ingest_cmd.add_argument(
        "--apply",
        action="store_true",
        help="Explicitly apply the approved fix plan to a disposable working copy and verify",
    )

    args = parser.parse_args(argv)
    settings = get_settings()
    if args.provider:
        settings = settings.model_copy(update={"llm_provider": args.provider})

    try:
        return asyncio.run(_run(args, settings))
    except ValueError as exc:  # bad arguments or missing LLM configuration
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
