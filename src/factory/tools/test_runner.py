"""Isolated pytest runner for generated project workspaces."""

import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

_MAX_OUTPUT_CHARS = 12_000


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
    summary: str = ""

    @property
    def combined_output(self) -> str:
        parts = []
        if self.stdout.strip():
            parts.append(self.stdout.strip())
        if self.stderr.strip():
            parts.append(self.stderr.strip())
        text = "\n\n".join(parts)
        if len(text) > _MAX_OUTPUT_CHARS:
            return text[:_MAX_OUTPUT_CHARS] + "\n... (output truncated)"
        return text


def _has_python_tests(root: Path) -> bool:
    for path in root.rglob("*.py"):
        rel = path.relative_to(root)
        if ".git" in rel.parts or "source" in rel.parts:
            continue
        if path.name.startswith("test_") or path.name.endswith("_test.py"):
            return True
    return False


def _sanitized_env(workspace_root: Path) -> dict[str, str]:
    """Minimal subprocess environment stripped of all API keys and DB credentials."""
    env: dict[str, str] = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONPATH": str(workspace_root),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
        "HOME": str(workspace_root),
    }
    if "SYSTEMROOT" in os.environ:
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    return env


def run_workspace_tests(
    workspace_root: Path,
    *,
    timeout_seconds: int = 60,
) -> TestRunResult:
    """Run pytest inside `workspace_root` with strict timeout and stripped env vars."""
    root = workspace_root.resolve()
    if not _has_python_tests(root):
        return TestRunResult(
            passed=True,
            exit_code=0,
            command="(skipped)",
            stdout="",
            stderr="",
            duration_seconds=0.0,
            skipped=True,
            summary="No Python test files found; test execution skipped.",
        )

    # Use --rootdir=. and -o addopts="" so pytest never inherits the parent factory config.
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "--tb=short",
        "-p",
        "no:cacheprovider",
        f"--rootdir={root}",
        "-o",
        "addopts=",
        "-o",
        "testpaths=tests",
    ]
    cmd_str = "pytest -q --tb=short"
    start = time.monotonic()
    try:
        proc = subprocess.run(  # noqa: S603 - fixed python/pytest command, no shell
            cmd,
            cwd=root,
            env=_sanitized_env(root),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        duration = round(time.monotonic() - start, 2)
        passed = proc.returncode == 0
        last_line = (
            proc.stdout.strip().splitlines()[-1]
            if proc.stdout.strip()
            else f"exit code {proc.returncode}"
        )
        return TestRunResult(
            passed=passed,
            exit_code=proc.returncode,
            command=cmd_str,
            stdout=proc.stdout,
            stderr=proc.stderr,
            duration_seconds=duration,
            summary=last_line,
        )
    except subprocess.TimeoutExpired as exc:
        duration = round(time.monotonic() - start, 2)
        out = (
            exc.stdout.decode("utf-8", errors="replace")
            if isinstance(exc.stdout, bytes)
            else (exc.stdout or "")
        )
        err = (
            exc.stderr.decode("utf-8", errors="replace")
            if isinstance(exc.stderr, bytes)
            else (exc.stderr or "")
        )
        return TestRunResult(
            passed=False,
            exit_code=124,
            command=cmd_str,
            stdout=out,
            stderr=err,
            duration_seconds=duration,
            timed_out=True,
            summary=f"Timed out after {timeout_seconds}s",
        )


def render_test_report(attempts: list[TestRunResult], repaired_files: list[str]) -> str:
    """Render all verification/self-healing attempts into docs/test_report.md."""
    final = attempts[-1]
    if final.skipped:
        verdict = "SKIPPED"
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
    if repaired_files:
        files_str = ", ".join(f"`{p}`" for p in sorted(set(repaired_files)))
        lines.append(f"- **Files Patched During Self-Healing:** {files_str}")

    for idx, res in enumerate(attempts, start=1):
        status = "SKIPPED" if res.skipped else ("PASSED" if res.passed else "FAILED")
        lines.extend(
            [
                "",
                f"## Attempt {idx} — {status}",
                f"- **Command:** `{res.command}`",
                f"- **Exit Code:** {res.exit_code} ({res.duration_seconds:.2f}s)",
                f"- **Summary:** {res.summary}",
            ]
        )
        if res.combined_output:
            lines.extend(["", "```", res.combined_output, "```"])

    return "\n".join(lines) + "\n"
