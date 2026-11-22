"""Isolated multi-language test and syntax runner for generated and ingested workspaces."""

from __future__ import annotations

import contextlib
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import httpx

from factory.config import get_settings
from factory.runner_service import (
    MAX_OUTPUT_CHARS,
    SnapshotExecutionResult,
    collect_project_snapshot,
    execute_snapshot_tests,
)


@dataclass(frozen=True, slots=True)
class TestRunResult:
    passed: bool
    exit_code: int
    command: str
    stdout: str
    stderr: str
    duration_seconds: float
    timed_out: bool = False
    skipped: bool = False
    verdict: Literal["passed", "failed", "not_run"] = "not_run"
    not_run_reason: str | None = None
    summary: str = ""
    passed_count: int = 0
    failed_count: int = 0
    error_count: int = 0
    skipped_count: int = 0
    isolated: bool = True

    @property
    def combined_output(self) -> str:
        parts = []
        if self.stdout.strip():
            parts.append(self.stdout.strip())
        if self.stderr.strip():
            parts.append(self.stderr.strip())
        text = "\n\n".join(parts)
        if len(text) > MAX_OUTPUT_CHARS:
            return text[:MAX_OUTPUT_CHARS] + "\n... (output truncated)"
        return text


def _from_snapshot_result(res: SnapshotExecutionResult) -> TestRunResult:
    verdict: Literal["passed", "failed", "not_run"] = (
        res.verdict if res.verdict in {"passed", "failed", "not_run"} else "not_run"
    )  # type: ignore[assignment]
    return TestRunResult(
        passed=res.passed,
        exit_code=res.exit_code,
        command=res.command,
        stdout=res.stdout,
        stderr=res.stderr,
        duration_seconds=res.duration_seconds,
        timed_out=res.timed_out,
        skipped=res.skipped,
        verdict=verdict,
        not_run_reason=res.not_run_reason,
        summary=res.summary,
        passed_count=res.passed_count,
        failed_count=res.failed_count,
        error_count=res.error_count,
        skipped_count=res.skipped_count,
        isolated=res.isolated,
    )


def _execute_via_remote_runner(
    files: dict[str, str],
    *,
    runner_url: str,
    timeout_seconds: int,
) -> TestRunResult:
    """Send project snapshot to the isolated runner container over HTTP. Never falls back."""
    start = time.monotonic()
    url = f"{runner_url.rstrip('/')}/execute"
    try:
        with httpx.Client(timeout=timeout_seconds + 15.0) as client:
            resp = client.post(
                url,
                json={"files": files, "timeout_seconds": timeout_seconds},
            )
    except httpx.HTTPError as exc:
        duration = round(time.monotonic() - start, 2)
        reason = f"Isolated runner unavailable at {runner_url} ({type(exc).__name__}: {exc})"
        return TestRunResult(
            passed=False,
            exit_code=-1,
            command="(not run)",
            stdout="",
            stderr="",
            duration_seconds=duration,
            skipped=True,
            verdict="not_run",
            not_run_reason=reason,
            summary=f"NOT RUN: {reason}",
            isolated=False,
        )

    if resp.status_code != 200:
        duration = round(time.monotonic() - start, 2)
        detail = resp.text[:300]
        with contextlib.suppress(Exception):
            detail = resp.json().get("detail", detail)
        reason = f"Isolated runner returned HTTP {resp.status_code}: {detail}"
        return TestRunResult(
            passed=False,
            exit_code=-1,
            command="(not run)",
            stdout="",
            stderr="",
            duration_seconds=duration,
            skipped=True,
            verdict="not_run",
            not_run_reason=reason,
            summary=f"NOT RUN: {reason}",
            isolated=False,
        )

    data = resp.json()
    return _from_snapshot_result(SnapshotExecutionResult(**data))


def run_workspace_tests(
    workspace_root: Path,
    *,
    timeout_seconds: int = 60,
    runner_mode: Literal["remote", "local_disposable"] | None = None,
    runner_url: str | None = None,
    require_remote: bool = False,
) -> TestRunResult:
    """Run applicable verifiers in an isolated disposable snapshot environment.

    - In `remote` mode (or when `require_remote=True`), sends only the project file snapshot
      to the isolated `runner` container (`http://runner:8090`). If unreachable, fails closed
      with `verdict='not_run'` and never executes untrusted code inside the API process/container.
    - In `local_disposable` mode (for unit tests without the runner container), copies only
      the project snapshot into a fresh temporary directory outside the workspace, enforces
      process/memory/time limits and secret stripping, and wipes the directory immediately.
    """
    settings = get_settings()
    effective_mode = "remote" if require_remote else (runner_mode or settings.runner_mode)
    effective_url = runner_url if runner_url is not None else settings.runner_url

    root = workspace_root.resolve()
    try:
        files = collect_project_snapshot(root)
    except ValueError as exc:
        reason = f"Invalid project snapshot: {exc}"
        return TestRunResult(
            passed=False,
            exit_code=-1,
            command="(not run)",
            stdout="",
            stderr="",
            duration_seconds=0.0,
            skipped=True,
            verdict="not_run",
            not_run_reason=reason,
            summary=f"NOT RUN: {reason}",
            isolated=False,
        )

    if effective_mode == "remote":
        return _execute_via_remote_runner(
            files,
            runner_url=effective_url,
            timeout_seconds=timeout_seconds,
        )

    snap_res = execute_snapshot_tests(
        files,
        timeout_seconds=timeout_seconds,
        isolated_flag=True,
    )
    return _from_snapshot_result(snap_res)


def render_test_report(
    attempts: list[TestRunResult],
    repaired_files: list[str],
    *,
    baseline: TestRunResult | None = None,
) -> str:
    """Render verification attempts (and optional baseline) into docs/test_report.md."""
    final = attempts[-1]
    if final.verdict == "not_run" or final.skipped:
        verdict = "NOT RUN"
    elif final.passed:
        verdict = "PASSED (SELF-HEALED)" if len(attempts) > 1 else "PASSED"
    else:
        verdict = "FAILED"

    lines = [
        "# Test & Self-Healing Report",
        "",
        f"- **Final Verdict:** {verdict}",
        f"- **Attempts:** {len(attempts)}",
    ]
    if final.not_run_reason:
        lines.append(f"- **Not Run / Note:** {final.not_run_reason}")
    if repaired_files:
        files_str = ", ".join(f"`{p}`" for p in sorted(set(repaired_files)))
        lines.append(f"- **Files Patched:** {files_str}")

    if baseline is not None:
        base_status = (
            "NOT RUN"
            if (baseline.verdict == "not_run" or baseline.skipped)
            else ("PASSED" if baseline.passed else "FAILED")
        )
        lines.extend(
            [
                "",
                f"## Baseline Suite — {base_status}",
                f"- **Command:** `{baseline.command}`",
                f"- **Exit Code:** {baseline.exit_code} ({baseline.duration_seconds:.2f}s)",
                f"- **Counts:** {baseline.passed_count} passed, "
                f"{baseline.failed_count + baseline.error_count} failed, "
                f"{baseline.skipped_count} skipped",
                f"- **Summary:** {baseline.summary}",
            ]
        )
        if baseline.combined_output:
            lines.extend(["", "```", baseline.combined_output, "```"])

    for idx, res in enumerate(attempts, start=1):
        status = (
            "NOT RUN"
            if (res.verdict == "not_run" or res.skipped)
            else ("PASSED" if res.passed else "FAILED")
        )
        lines.extend(
            [
                "",
                f"## Attempt {idx} — {status}",
                f"- **Command:** `{res.command}`",
                f"- **Exit Code:** {res.exit_code} ({res.duration_seconds:.2f}s)",
                f"- **Counts:** {res.passed_count} passed, "
                f"{res.failed_count + res.error_count} failed, "
                f"{res.skipped_count} skipped",
                f"- **Summary:** {res.summary}",
            ]
        )
        if res.combined_output:
            lines.extend(["", "```", res.combined_output, "```"])

    return "\n".join(lines) + "\n"
