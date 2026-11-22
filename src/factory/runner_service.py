"""Isolated disposable test runner engine and HTTP microservice.

Runs in a dedicated unprivileged container (`runner` in docker-compose.yml) on an
internal-only network (`internal: true`) with no factory checkout mount, no .env,
no database access, and no Docker socket. Accepts a snapshot of only the project
files under test, writes them into a fresh disposable temporary directory with
strict path/size limits, executes checks under process/memory/file/timeout caps,
and immediately wipes the temporary directory.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

MAX_SNAPSHOT_FILES = 300
MAX_FILE_BYTES = 250_000
MAX_TOTAL_BYTES = 8_000_000
MAX_OUTPUT_CHARS = 12_000

_SKIP_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "source",
    "work",
}

_PYTEST_COUNT_RE = re.compile(r"(\d+)\s+(passed|failed|error|errors|skipped|xfailed|xpassed)")


@dataclass(frozen=True, slots=True)
class SnapshotExecutionResult:
    verdict: str  # "passed" | "failed" | "not_run"
    passed: bool
    exit_code: int
    command: str
    stdout: str
    stderr: str
    duration_seconds: float
    timed_out: bool = False
    skipped: bool = False
    not_run_reason: str | None = None
    summary: str = ""
    passed_count: int = 0
    failed_count: int = 0
    error_count: int = 0
    skipped_count: int = 0
    isolated: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def parse_pytest_counts(output: str) -> tuple[int, int, int, int]:
    """Extract (passed, failed, errors, skipped) counts from pytest terminal summary lines."""
    passed = failed = errors = skipped = 0
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    # 1. Scan from the bottom for an explicit summary line ("3 failed, 11 passed in 1.24s")
    for line in reversed(lines):
        if " in " in line and line.endswith("s"):
            matches = _PYTEST_COUNT_RE.findall(line)
            if matches:
                for num_str, label in matches:
                    n = int(num_str)
                    if label == "passed":
                        passed = n
                    elif label == "failed":
                        failed = n
                    elif label in {"error", "errors"}:
                        errors = n
                    elif label == "skipped":
                        skipped = n
                return passed, failed, errors, skipped

    # 2. Fallback: scan any summary line containing counts
    for line in reversed(lines):
        matches = _PYTEST_COUNT_RE.findall(line)
        has_marker = (
            " in " in line or line.startswith("=") or "passed" in line or "failed" in line
        )
        if matches and has_marker:
            for num_str, label in matches:
                n = int(num_str)
                if label == "passed":
                    passed = n
                elif label == "failed":
                    failed = n
                elif label in {"error", "errors"}:
                    errors = n
                elif label == "skipped":
                    skipped = n
            break
    return passed, failed, errors, skipped


def validate_relative_snapshot_path(rel_path: str) -> str:
    normalised = rel_path.replace("\\", "/").strip().removeprefix("./")
    if not normalised:
        raise ValueError("Snapshot file path must not be empty")
    if len(normalised) > 1 and normalised[1] == ":":
        raise ValueError(f"Drive-letter path forbidden in snapshot: {rel_path}")
    posix = PurePosixPath(normalised)
    if posix.is_absolute() or ".." in posix.parts:
        raise ValueError(f"Path traversal forbidden in snapshot: {rel_path}")
    if any(part.lower() == ".git" for part in posix.parts):
        raise ValueError(f".git internals forbidden in snapshot: {rel_path}")
    return posix.as_posix()


def collect_project_snapshot(
    root: Path,
    *,
    include_docs: bool = False,
) -> dict[str, str]:
    """Read eligible text project files from `root` into an in-memory snapshot map."""
    resolved_root = root.resolve()
    files: dict[str, str] = {}
    total_bytes = 0

    for path in sorted(resolved_root.rglob("*")):
        rel = path.relative_to(resolved_root)
        if any(part in _SKIP_DIRS for part in rel.parts):
            continue
        if not include_docs and rel.parts and rel.parts[0] == "docs":
            continue
        if path.is_symlink() or not path.is_file():
            continue
        if path.suffix.lower() in {".db", ".sqlite3", ".pyc", ".png", ".jpg", ".zip", ".exe"}:
            continue
        if path.name.lower() == ".env":
            continue

        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if len(raw) > MAX_FILE_BYTES or b"\x00" in raw[:4096]:
            continue
        if len(files) >= MAX_SNAPSHOT_FILES or total_bytes + len(raw) > MAX_TOTAL_BYTES:
            break

        rel_posix = validate_relative_snapshot_path(rel.as_posix())
        files[rel_posix] = raw.decode("utf-8", errors="replace")
        total_bytes += len(raw)

    return files


def _isolated_env(sandbox_dir: Path) -> dict[str, str]:
    """Minimal environment inside the disposable sandbox directory."""
    py_paths = [str(sandbox_dir)]
    if (sandbox_dir / "backend").is_dir():
        py_paths.append(str(sandbox_dir / "backend"))
    env: dict[str, str] = {
        "PATH": os.environ.get("PATH", "/opt/venv/bin:/usr/local/bin:/usr/bin:/bin"),
        "PYTHONPATH": os.pathsep.join(py_paths),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
        "PYTHONNOUSERSITE": "1",
        "PIP_NO_INDEX": "1",
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        "NO_PROXY": "*",
        "HTTP_PROXY": "http://127.0.0.1:9",
        "HTTPS_PROXY": "http://127.0.0.1:9",
        "HOME": str(sandbox_dir),
        "TMPDIR": str(sandbox_dir),
        "TEMP": str(sandbox_dir),
        "TMP": str(sandbox_dir),
    }
    if "SYSTEMROOT" in os.environ:
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    return env


def _build_preexec_fn(cpu_seconds: int):
    """Apply POSIX resource limits (memory, processes, file size, CPU) inside child process."""
    if sys.platform == "win32":
        return None
    try:
        import resource
    except ImportError:
        return None

    def _apply_limits() -> None:
        # 512 MB resident/data cap; do NOT cap RLIMIT_AS because Node V8 reserves a 4GB virtual cage
        mem_bytes = 512 * 1024 * 1024
        for lim, val in (
            (getattr(resource, "RLIMIT_DATA", None), mem_bytes),
            (getattr(resource, "RLIMIT_FSIZE", None), 32 * 1024 * 1024),
            (getattr(resource, "RLIMIT_CPU", None), max(5, cpu_seconds)),
            (getattr(resource, "RLIMIT_NPROC", None), 64),
        ):
            if lim is not None:
                with contextlib.suppress(ValueError, OSError):
                    resource.setrlimit(lim, (val, val))

    return _apply_limits


def _bound_output(raw: str) -> str:
    if len(raw) <= MAX_OUTPUT_CHARS:
        return raw
    half = MAX_OUTPUT_CHARS // 2
    return raw[:half] + "\n... (middle truncated) ...\n" + raw[-half:]


def _exec_sandboxed_cmd(
    cmd: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
    timeout_seconds: int,
) -> tuple[int, str, str, bool]:
    preexec = _build_preexec_fn(timeout_seconds + 5)
    try:
        proc = subprocess.run(  # noqa: S603 - fixed tool executables, no shell
            cmd,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
            preexec_fn=preexec,
        )
        return (
            proc.returncode,
            _bound_output(proc.stdout),
            _bound_output(proc.stderr),
            False,
        )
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
        return 124, _bound_output(out), _bound_output(err), True


def _iter_sandbox_files(root: Path, suffix: str) -> list[Path]:
    out: list[Path] = []
    for path in sorted(root.rglob(f"*{suffix}")):
        rel = path.relative_to(root)
        if any(part in _SKIP_DIRS for part in rel.parts):
            continue
        if path.is_file() and not path.is_symlink():
            out.append(path)
    return out


def execute_snapshot_tests(
    files: dict[str, str],
    *,
    timeout_seconds: int = 60,
    isolated_flag: bool = True,
) -> SnapshotExecutionResult:
    """Materialize `files` into a disposable temp directory, run checks, and wipe it."""
    if len(files) > MAX_SNAPSHOT_FILES:
        raise ValueError(f"Snapshot exceeds max file count ({MAX_SNAPSHOT_FILES})")

    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="factory_runner_") as tmp_str:
        sandbox = Path(tmp_str).resolve()
        total_bytes = 0
        for raw_path, content in files.items():
            rel = validate_relative_snapshot_path(raw_path)
            encoded = content.encode("utf-8")
            if len(encoded) > MAX_FILE_BYTES:
                raise ValueError(f"File '{rel}' exceeds max size ({MAX_FILE_BYTES} bytes)")
            total_bytes += len(encoded)
            if total_bytes > MAX_TOTAL_BYTES:
                raise ValueError(f"Snapshot exceeds max total bytes ({MAX_TOTAL_BYTES})")
            target = (sandbox / Path(*PurePosixPath(rel).parts)).resolve()
            target.relative_to(sandbox)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(encoded)

        env = _isolated_env(sandbox)
        checks_run: list[str] = []
        not_run_notes: list[str] = []
        stdout_parts: list[str] = []
        stderr_parts: list[str] = []
        overall_exit = 0
        timed_out = False
        passed_count = failed_count = error_count = skipped_count = 0

        # 1. Python pytest
        py_tests = [
            p
            for p in _iter_sandbox_files(sandbox, ".py")
            if p.name.startswith("test_") or p.name.endswith("_test.py")
        ]
        if py_tests:
            checks_run.append("pytest")
            test_args = [str(p.relative_to(sandbox)) for p in py_tests]
            cmd = [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "--tb=short",
                "-p",
                "no:cacheprovider",
                f"--rootdir={sandbox}",
                "-o",
                "addopts=",
                *test_args,
            ]
            code, out, err, to = _exec_sandboxed_cmd(
                cmd, cwd=sandbox, env=env, timeout_seconds=timeout_seconds
            )
            p_cnt, f_cnt, e_cnt, s_cnt = parse_pytest_counts(f"{out}\n{err}")
            passed_count += p_cnt
            failed_count += f_cnt
            error_count += e_cnt
            skipped_count += s_cnt

            stdout_parts.append(f"[pytest]\n{out.strip()}")
            if err.strip():
                stderr_parts.append(f"[pytest]\n{err.strip()}")
            if code != 0 and overall_exit == 0:
                overall_exit = code
            timed_out = timed_out or to

        # 2. Standalone JavaScript syntax check (`node --check`)
        js_files = _iter_sandbox_files(sandbox, ".js")
        if js_files:
            if shutil.which("node"):
                checks_run.append("node --check")
                js_errors: list[str] = []
                for js_file in js_files:
                    code, _out, err, to = _exec_sandboxed_cmd(
                        ["node", "--check", str(js_file)],
                        cwd=sandbox,
                        env=env,
                        timeout_seconds=min(15, timeout_seconds),
                    )
                    if code != 0:
                        js_errors.append(f"{js_file.relative_to(sandbox)}: {err.strip()}")
                        if overall_exit == 0:
                            overall_exit = code
                    timed_out = timed_out or to
                if js_errors:
                    stderr_parts.append("[node --check]\n" + "\n".join(js_errors))
                else:
                    stdout_parts.append(f"[node --check] {len(js_files)} JS file(s) syntax OK")
            else:
                not_run_notes.append("node runtime not installed for JS check")

        # 3. Node/TypeScript project checks (`tsc --noEmit` / `npm test`)
        pkg_files = [
            p
            for p in sorted(sandbox.rglob("package.json"))
            if not any(part in _SKIP_DIRS for part in p.relative_to(sandbox).parts)
        ]
        for pkg in pkg_files:
            pkg_dir = pkg.parent
            if not (pkg_dir / "node_modules").is_dir():
                rel_pkg = pkg.relative_to(sandbox)
                not_run_notes.append(
                    f"{rel_pkg}: node_modules absent (npm checks not run in offline sandbox)"
                )
                continue
            if not shutil.which("npm"):
                not_run_notes.append("npm not installed")
                continue
            try:
                pkg_data = json.loads(pkg.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            scripts = pkg_data.get("scripts") or {}
            if (pkg_dir / "tsconfig.json").is_file() and shutil.which("npx"):
                checks_run.append("tsc --noEmit")
                code, out, err, to = _exec_sandboxed_cmd(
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
                code, out, err, to = _exec_sandboxed_cmd(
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
        php_files = _iter_sandbox_files(sandbox, ".php")
        if php_files:
            if shutil.which("php"):
                checks_run.append("php -l")
                php_errors: list[str] = []
                for php_file in php_files:
                    code, out, err, to = _exec_sandboxed_cmd(
                        ["php", "-l", str(php_file)],
                        cwd=sandbox,
                        env=env,
                        timeout_seconds=min(15, timeout_seconds),
                    )
                    if code != 0:
                        rel_php = php_file.relative_to(sandbox)
                        php_errors.append(f"{rel_php}: {(err or out).strip()}")
                        if overall_exit == 0:
                            overall_exit = code
                    timed_out = timed_out or to
                if php_errors:
                    stderr_parts.append("[php -l]\n" + "\n".join(php_errors))
                else:
                    stdout_parts.append(f"[php -l] {len(php_files)} PHP file(s) syntax OK")
            else:
                not_run_notes.append("php-cli not installed for PHP lint")

        duration = round(time.monotonic() - start, 2)
        if not checks_run:
            reason = (
                "; ".join(not_run_notes)
                if not_run_notes
                else "No runnable test suites or supported language checks found."
            )
            return SnapshotExecutionResult(
                verdict="not_run",
                passed=False,
                exit_code=0,
                command="(not run)",
                stdout="",
                stderr="",
                duration_seconds=duration,
                skipped=True,
                not_run_reason=reason,
                summary=f"NOT RUN: {reason}",
                isolated=isolated_flag,
            )

        # If pytest ran but exited 5 (no tests collected) and no other test suite ran:
        if checks_run == ["pytest"] and overall_exit == 5:
            reason = "pytest collected 0 tests (exit code 5)."
            return SnapshotExecutionResult(
                verdict="not_run",
                passed=False,
                exit_code=5,
                command="pytest",
                stdout="\n\n".join(p for p in stdout_parts if p),
                stderr="\n\n".join(p for p in stderr_parts if p),
                duration_seconds=duration,
                skipped=True,
                not_run_reason=reason,
                summary=f"NOT RUN: {reason}",
                isolated=isolated_flag,
            )

        cmd_str = " && ".join(checks_run)
        passed = overall_exit == 0 and not timed_out
        verdict = "passed" if passed else "failed"
        counts_note = ""
        if "pytest" in checks_run and (passed_count or failed_count or error_count):
            counts_note = f" — {passed_count} passed, {failed_count + error_count} failed"
        if timed_out:
            summary = f"Timed out after {timeout_seconds}s ({cmd_str})"
        elif passed:
            summary = f"All checks passed ({cmd_str}){counts_note}"
        else:
            summary = f"Checks failed with exit code {overall_exit} ({cmd_str}){counts_note}"

        return SnapshotExecutionResult(
            verdict=verdict,
            passed=passed,
            exit_code=overall_exit,
            command=cmd_str,
            stdout="\n\n".join(p for p in stdout_parts if p),
            stderr="\n\n".join(p for p in stderr_parts if p),
            duration_seconds=duration,
            timed_out=timed_out,
            not_run_reason="; ".join(not_run_notes) if not_run_notes else None,
            summary=summary,
            passed_count=passed_count,
            failed_count=failed_count,
            error_count=error_count,
            skipped_count=skipped_count,
            isolated=isolated_flag,
        )


class RunnerExecuteRequest(BaseModel):
    files: dict[str, str] = Field(default_factory=dict)
    timeout_seconds: int = Field(default=60, ge=1, le=180)


def create_runner_app() -> FastAPI:
    app = FastAPI(title="AI Software Factory Isolated Test Runner", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "runner": "isolated",
            "pytest_available": True,
            "node_available": shutil.which("node") is not None,
            "php_available": shutil.which("php") is not None,
        }

    @app.post("/execute")
    def execute(payload: RunnerExecuteRequest) -> dict[str, Any]:
        try:
            res = execute_snapshot_tests(
                payload.files,
                timeout_seconds=payload.timeout_seconds,
                isolated_flag=True,
            )
            return res.to_dict()
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

    return app


runner_app = create_runner_app()
