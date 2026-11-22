"""Isolated multi-language test and syntax runner for generated project workspaces."""

import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

_MAX_OUTPUT_CHARS = 12_000
_SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__", ".pytest_cache", "source"}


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


def _iter_workspace_files(root: Path, suffix: str) -> list[Path]:
    out: list[Path] = []
    for path in sorted(root.rglob(f"*{suffix}")):
        rel = path.relative_to(root)
        if any(part in _SKIP_DIRS for part in rel.parts):
            continue
        if path.is_file():
            out.append(path)
    return out


def _sanitized_env(workspace_root: Path) -> dict[str, str]:
    """Minimal subprocess environment stripped of all API keys and DB credentials."""
    py_paths = [str(workspace_root)]
    if (workspace_root / "backend").is_dir():
        py_paths.append(str(workspace_root / "backend"))
    env: dict[str, str] = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONPATH": os.pathsep.join(py_paths),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
        "HOME": str(workspace_root),
    }
    if "SYSTEMROOT" in os.environ:
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    return env


def _exec_cmd(
    cmd: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
    timeout_seconds: int,
) -> tuple[int, str, str, bool]:
    try:
        proc = subprocess.run(  # noqa: S603 - fixed tool executables, no shell
            cmd,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr, False
    except subprocess.TimeoutExpired as exc:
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
        return 124, out, err, True


def run_workspace_tests(
    workspace_root: Path,
    *,
    timeout_seconds: int = 60,
) -> TestRunResult:
    """Run applicable verifiers (Python pytest, JS/TS node/tsc/npm, PHP lint) in isolation."""
    root = workspace_root.resolve()
    env = _sanitized_env(root)
    start = time.monotonic()

    checks_run: list[str] = []
    stdout_parts: list[str] = []
    stderr_parts: list[str] = []
    overall_exit = 0
    timed_out = False

    # 1. Python pytest
    py_tests = [
        p
        for p in _iter_workspace_files(root, ".py")
        if p.name.startswith("test_") or p.name.endswith("_test.py")
    ]
    if py_tests:
        checks_run.append("pytest")
        test_args = [str(p.relative_to(root)) for p in py_tests]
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
            *test_args,
        ]
        code, out, err, to = _exec_cmd(cmd, cwd=root, env=env, timeout_seconds=timeout_seconds)
        stdout_parts.append(f"[pytest]\n{out.strip()}")
        if err.strip():
            stderr_parts.append(f"[pytest]\n{err.strip()}")
        if code != 0 and overall_exit == 0:
            overall_exit = code
        timed_out = timed_out or to

    # 2. Standalone JavaScript syntax check (`node --check`)
    js_files = _iter_workspace_files(root, ".js")
    if js_files and shutil.which("node"):
        checks_run.append("node --check")
        js_errors: list[str] = []
        for js_file in js_files:
            code, _out, err, to = _exec_cmd(
                ["node", "--check", str(js_file)],
                cwd=root,
                env=env,
                timeout_seconds=min(15, timeout_seconds),
            )
            if code != 0:
                js_errors.append(f"{js_file.relative_to(root)}: {err.strip()}")
                if overall_exit == 0:
                    overall_exit = code
            timed_out = timed_out or to
        if js_errors:
            stderr_parts.append("[node --check]\n" + "\n".join(js_errors))
        else:
            stdout_parts.append(f"[node --check] {len(js_files)} JS file(s) syntax OK")

    # 3. Node/TypeScript project checks (`tsc --noEmit` / `npm test` when node_modules exists)
    pkg_files = [
        p
        for p in sorted(root.rglob("package.json"))
        if not any(part in _SKIP_DIRS for part in p.relative_to(root).parts)
    ]
    if pkg_files and shutil.which("npm"):
        for pkg in pkg_files:
            pkg_dir = pkg.parent
            if not (pkg_dir / "node_modules").is_dir():
                continue
            try:
                pkg_data = json.loads(pkg.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            scripts = pkg_data.get("scripts") or {}
            if (pkg_dir / "tsconfig.json").is_file() and shutil.which("npx"):
                checks_run.append("tsc --noEmit")
                code, out, err, to = _exec_cmd(
                    ["npx", "tsc", "--noEmit"],
                    cwd=pkg_dir,
                    env=env,
                    timeout_seconds=timeout_seconds,
                )
                stdout_parts.append(f"[tsc {pkg_dir.name}] exit={code}\n{out.strip()}".strip())
                if err.strip():
                    stderr_parts.append(f"[tsc {pkg_dir.name}]\n{err.strip()}")
                if code != 0 and overall_exit == 0:
                    overall_exit = code
                timed_out = timed_out or to
            test_script = str(scripts.get("test", ""))
            if test_script and "no test specified" not in test_script.lower():
                checks_run.append("npm test")
                code, out, err, to = _exec_cmd(
                    ["npm", "test"],
                    cwd=pkg_dir,
                    env=env,
                    timeout_seconds=timeout_seconds,
                )
                stdout_parts.append(f"[npm test {pkg_dir.name}]\n{out.strip()}")
                if err.strip():
                    stderr_parts.append(f"[npm test {pkg_dir.name}]\n{err.strip()}")
                if code != 0 and overall_exit == 0:
                    overall_exit = code
                timed_out = timed_out or to

    # 4. PHP syntax lint (`php -l`)
    php_files = _iter_workspace_files(root, ".php")
    if php_files and shutil.which("php"):
        checks_run.append("php -l")
        php_errors: list[str] = []
        for php_file in php_files:
            code, out, err, to = _exec_cmd(
                ["php", "-l", str(php_file)],
                cwd=root,
                env=env,
                timeout_seconds=min(15, timeout_seconds),
            )
            if code != 0:
                php_errors.append(f"{php_file.relative_to(root)}: {(err or out).strip()}")
                if overall_exit == 0:
                    overall_exit = code
            timed_out = timed_out or to
        if php_errors:
            stderr_parts.append("[php -l]\n" + "\n".join(php_errors))
        else:
            stdout_parts.append(f"[php -l] {len(php_files)} PHP file(s) syntax OK")

    duration = round(time.monotonic() - start, 2)
    if not checks_run:
        return TestRunResult(
            passed=True,
            exit_code=0,
            command="(skipped)",
            stdout="",
            stderr="",
            duration_seconds=duration,
            skipped=True,
            summary="No runnable test suites or supported language checks found; skipped.",
        )

    cmd_str = " && ".join(checks_run)
    passed = overall_exit == 0 and not timed_out
    if timed_out:
        summary = f"Timed out after {timeout_seconds}s ({cmd_str})"
    elif passed:
        summary = f"All checks passed ({cmd_str})"
    else:
        summary = f"Checks failed with exit code {overall_exit} ({cmd_str})"

    return TestRunResult(
        passed=passed,
        exit_code=overall_exit,
        command=cmd_str,
        stdout="\n\n".join(p for p in stdout_parts if p),
        stderr="\n\n".join(p for p in stderr_parts if p),
        duration_seconds=duration,
        timed_out=timed_out,
        summary=summary,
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
