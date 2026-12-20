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
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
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


_ESM_RE = re.compile(r"^\s*(import\s[^;]*\sfrom\s|import\s*['\"]|export\s)", re.MULTILINE)


def _check_js_file(
    js_file: Path, env: dict[str, str], timeout: int
) -> tuple[int, str, str, bool]:
    """Run ``node --check``; ESM sources are checked via a temporary ``.mjs`` copy."""
    target = js_file
    tmp: Path | None = None
    source = js_file.read_text(encoding="utf-8", errors="replace")
    if _ESM_RE.search(source):
        tmp = js_file.with_name(js_file.stem + ".__check__.mjs")
        tmp.write_text(source, encoding="utf-8")
        target = tmp
    try:
        return _exec_sandboxed_cmd(
            ["node", "--check", str(target)], cwd=js_file.parent, env=env, timeout_seconds=timeout
        )
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def _iter_sandbox_files(root: Path, suffix: str) -> list[Path]:
    out: list[Path] = []
    for path in sorted(root.rglob(f"*{suffix}")):
        rel = path.relative_to(root)
        if any(part in _SKIP_DIRS for part in rel.parts):
            continue
        if path.name.endswith(".__check__.mjs"):
            continue
        if path.is_file() and not path.is_symlink():
            out.append(path)
    return out


@dataclass(slots=True)
class _ProfileOutcome:
    """Result of one language profile (TypeScript, Java, ...)."""

    checks: list[str] = field(default_factory=list)
    not_run: list[str] = field(default_factory=list)
    stdout: list[str] = field(default_factory=list)
    stderr: list[str] = field(default_factory=list)
    exit_code: int = 0
    timed_out: bool = False

    def record(self, label: str, code: int, out: str, err: str, timed_out: bool) -> None:
        if out.strip():
            self.stdout.append(f"[{label}]\n{out.strip()}")
        if err.strip():
            self.stderr.append(f"[{label}]\n{err.strip()}")
        if code != 0 and self.exit_code == 0:
            self.exit_code = code
        self.timed_out = self.timed_out or timed_out


# tsc errors that only mean "a dependency or its type declarations are not installed".
_TSC_MISSING_DEP_CODES = frozenset(
    {"TS2307", "TS2688", "TS7016", "TS2792", "TS7026", "TS2875", "TS2580", "TS2584"}
)
_TSC_ERROR_RE = re.compile(r"error (TS\d+):")
_MVN_OFFLINE_MARKERS = (
    "Cannot access",
    "Could not resolve dependencies",
    "Could not transfer artifact",
    "Plugin org.",
    "offline mode",
)


def classify_tsc_output(output: str) -> str:
    """Return ``clean``, ``missing_deps`` or ``errors`` for ``tsc --noEmit`` output."""
    codes = _TSC_ERROR_RE.findall(output)
    if not codes:
        return "clean"
    if all(code in _TSC_MISSING_DEP_CODES for code in codes):
        return "missing_deps"
    return "errors"


def _run_typescript_profile(
    sandbox: Path, env: dict[str, str], timeout_seconds: int
) -> _ProfileOutcome:
    """`tsc --noEmit` per tsconfig (global tsc when node_modules is absent) + `npm test`."""
    outcome = _ProfileOutcome()
    tsconfigs = [
        p
        for p in sorted(sandbox.rglob("tsconfig.json"))
        if not any(part in _SKIP_DIRS for part in p.relative_to(sandbox).parts)
    ]
    for cfg in tsconfigs:
        pkg_dir = cfg.parent
        rel = cfg.relative_to(sandbox).as_posix()
        has_modules = (pkg_dir / "node_modules").is_dir()
        if has_modules and shutil.which("npx"):
            cmd = ["npx", "--no-install", "tsc", "--noEmit", "-p", "tsconfig.json"]
        elif shutil.which("tsc"):
            cmd = ["tsc", "--noEmit", "-p", "tsconfig.json"]
        else:
            outcome.not_run.append(f"{rel}: TypeScript compiler (tsc) not installed")
            continue
        code, out, err, to = _exec_sandboxed_cmd(
            cmd, cwd=pkg_dir, env=env, timeout_seconds=timeout_seconds
        )
        combined = f"{out}\n{err}"
        verdict = "clean" if code == 0 else classify_tsc_output(combined)
        if verdict == "missing_deps" and not to:
            outcome.not_run.append(
                f"{rel}: tsc could not resolve dependencies/types (node_modules absent; "
                "install is a separate controlled step) - type check not run"
            )
            continue
        outcome.checks.append("tsc --noEmit")
        outcome.record(f"tsc {rel}", code, out, err, to)

    pkg_files = [
        p
        for p in sorted(sandbox.rglob("package.json"))
        if not any(part in _SKIP_DIRS for part in p.relative_to(sandbox).parts)
    ]
    for pkg in pkg_files:
        pkg_dir = pkg.parent
        rel_pkg = pkg.relative_to(sandbox).as_posix()
        try:
            pkg_data = json.loads(pkg.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        test_script = str((pkg_data.get("scripts") or {}).get("test", ""))
        if not test_script or "no test specified" in test_script.lower():
            continue
        if not (pkg_dir / "node_modules").is_dir():
            outcome.not_run.append(
                f"{rel_pkg}: node_modules absent (npm test not run in offline sandbox)"
            )
            continue
        if not shutil.which("npm"):
            outcome.not_run.append("npm not installed")
            continue
        outcome.checks.append("npm test")
        code, out, err, to = _exec_sandboxed_cmd(
            ["npm", "test"], cwd=pkg_dir, env=env, timeout_seconds=timeout_seconds
        )
        outcome.record(f"npm test {rel_pkg}", code, out, err, to)
    return outcome


def _java_env(env: dict[str, str]) -> dict[str, str]:
    java_env = dict(env)
    java_env["JAVA_TOOL_OPTIONS"] = "-Xmx256m -Xss512k -XX:ReservedCodeCacheSize=64m"
    java_env["MAVEN_OPTS"] = "-Xmx256m"
    return java_env


def _run_java_profile(
    sandbox: Path, env: dict[str, str], timeout_seconds: int
) -> _ProfileOutcome:
    """Maven offline tests, Gradle NOT RUN, or a plain `javac` compile check."""
    outcome = _ProfileOutcome()
    java_files = _iter_sandbox_files(sandbox, ".java")
    poms = [
        p
        for p in sorted(sandbox.rglob("pom.xml"))
        if not any(part in _SKIP_DIRS for part in p.relative_to(sandbox).parts)
    ]
    gradles = [
        p
        for name in ("build.gradle", "build.gradle.kts")
        for p in sorted(sandbox.rglob(name))
        if not any(part in _SKIP_DIRS for part in p.relative_to(sandbox).parts)
    ]
    if not (java_files or poms or gradles):
        return outcome
    if not shutil.which("javac"):
        outcome.not_run.append("JDK (javac) not installed for Java checks")
        return outcome
    java_env = _java_env(env)

    for gradle in gradles:
        rel = gradle.relative_to(sandbox).as_posix()
        outcome.not_run.append(f"{rel}: Gradle build/test profile is not installed in the runner")

    if poms:
        repo = os.environ.get("MAVEN_OFFLINE_REPO", "/opt/m2-cache")
        for pom in poms:
            rel = pom.relative_to(sandbox).as_posix()
            if not shutil.which("mvn"):
                outcome.not_run.append(f"{rel}: Maven (mvn) not installed")
                continue
            cmd = ["mvn", "-o", "-B", "-q", f"-Dmaven.repo.local={repo}", "test"]
            code, out, err, to = _exec_sandboxed_cmd(
                cmd, cwd=pom.parent, env=java_env, timeout_seconds=timeout_seconds
            )
            combined = f"{out}\n{err}"
            if code != 0 and not to and any(m in combined for m in _MVN_OFFLINE_MARKERS):
                outcome.not_run.append(
                    f"{rel}: Maven dependencies/plugins are not in the offline cache "
                    "(only JUnit 5 projects are pre-cached) - tests not run"
                )
                continue
            outcome.checks.append("mvn test")
            outcome.record(f"mvn test {rel}", code, out, err, to)
    elif not gradles and java_files:
        out_dir = sandbox / ".javac_out"
        out_dir.mkdir(exist_ok=True)
        rels = [str(p.relative_to(sandbox)) for p in java_files]
        cmd = ["javac", "-proc:none", "-d", str(out_dir), *rels]
        code, out, err, to = _exec_sandboxed_cmd(
            cmd, cwd=sandbox, env=java_env, timeout_seconds=timeout_seconds
        )
        outcome.checks.append("javac")
        outcome.record("javac", code, out, err, to)
        if code == 0 and not to:
            outcome.stdout.append(f"[javac] {len(rels)} Java file(s) compiled OK")
    return outcome


_EXTERNAL_REF_PREFIXES = (
    "http://",
    "https://",
    "//",
    "data:",
    "mailto:",
    "tel:",
    "#",
    "javascript:",
)


class _HtmlAssetParser(HTMLParser):
    """Lightweight HTML5 parser collecting local stylesheet/script references."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[tuple[str, str]] = []
        self.open_raw_tags: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        low = tag.lower()
        attr_map = {k.lower(): (v or "").strip() for k, v in attrs}
        if low == "link" and attr_map.get("href"):
            rel = attr_map.get("rel", "").lower()
            if not rel or "stylesheet" in rel or "icon" in rel or "manifest" in rel:
                self.refs.append(("link", attr_map["href"]))
        elif low == "script" and attr_map.get("src"):
            self.refs.append(("script", attr_map["src"]))
        if low in {"script", "style"}:
            self.open_raw_tags.append(low)

    def handle_endtag(self, tag: str) -> None:
        low = tag.lower()
        if low in {"script", "style"} and self.open_raw_tags and self.open_raw_tags[-1] == low:
            self.open_raw_tags.pop()


def _check_css_braces(source: str) -> str | None:
    """Return an error string if CSS braces ``{`` / ``}`` are unbalanced."""
    cleaned = re.sub(r"/\*.*?\*/", "", source, flags=re.DOTALL)
    cleaned = re.sub(r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*" """, "", cleaned)
    depth = 0
    for ch in cleaned:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return "unexpected closing brace '}'"
    if depth != 0:
        return f"unclosed '{{' ({depth} unclosed block(s))"
    return None


def _run_web_frontend_profile(sandbox: Path) -> _ProfileOutcome:
    """Validate HTML structure, local CSS/JS asset references, and CSS brace balance."""
    outcome = _ProfileOutcome()
    html_files = _iter_sandbox_files(sandbox, ".html") + _iter_sandbox_files(sandbox, ".htm")
    css_files = _iter_sandbox_files(sandbox, ".css")
    if not html_files and not css_files:
        return outcome

    errors: list[str] = []
    for html_file in html_files:
        rel_html = html_file.relative_to(sandbox).as_posix()
        text = html_file.read_text(encoding="utf-8", errors="replace")
        parser = _HtmlAssetParser()
        try:
            parser.feed(text)
            parser.close()
        except Exception as exc:
            errors.append(f"{rel_html}: HTML parse error: {exc}")
            continue
        if parser.open_raw_tags:
            errors.append(f"{rel_html}: unclosed <{parser.open_raw_tags[-1]}> tag")

        for tag_kind, raw_ref in parser.refs:
            ref = raw_ref.split("?", 1)[0].split("#", 1)[0].strip()
            if (
                not ref
                or ref.lower().startswith(_EXTERNAL_REF_PREFIXES)
                or "{{" in ref
                or "${" in ref
                or ref.startswith("/api/")
            ):
                continue
            rel_ref = ref.lstrip("/")
            cand_local = (html_file.parent / rel_ref).resolve()
            cand_root = (sandbox / rel_ref).resolve()
            cand_fe = (sandbox / "frontend" / rel_ref).resolve()
            exists = any(
                c.is_file() and str(c).startswith(str(sandbox))
                for c in (cand_local, cand_root, cand_fe)
            )
            if not exists:
                errors.append(f"{rel_html}: broken local <{tag_kind}> reference '{raw_ref}'")

    for css_file in css_files:
        rel_css = css_file.relative_to(sandbox).as_posix()
        err = _check_css_braces(css_file.read_text(encoding="utf-8", errors="replace"))
        if err:
            errors.append(f"{rel_css}: CSS syntax error ({err})")

    outcome.checks.append("html/css check")
    if errors:
        outcome.record("html/css check", 1, "", "\n".join(errors), False)
    else:
        outcome.stdout.append(
            f"[html/css check] {len(html_files)} HTML and {len(css_files)} CSS file(s) OK"
        )
    return outcome


def _run_config_syntax_check(sandbox: Path) -> _ProfileOutcome:
    """Validate JSON (and YAML when PyYAML is available) files; report errors if malformed."""
    outcome = _ProfileOutcome()
    json_files = _iter_sandbox_files(sandbox, ".json")
    yaml_files = _iter_sandbox_files(sandbox, ".yml") + _iter_sandbox_files(sandbox, ".yaml")
    errors: list[str] = []

    for jf in json_files:
        rel = jf.relative_to(sandbox).as_posix()
        try:
            json.loads(jf.read_text(encoding="utf-8", errors="replace"))
        except json.JSONDecodeError as exc:
            errors.append(f"{rel}: invalid JSON at line {exc.lineno}, col {exc.colno}: {exc.msg}")

    if yaml_files:
        try:
            import yaml
        except ImportError:
            yaml = None
        if yaml is not None:
            for yf in yaml_files:
                rel = yf.relative_to(sandbox).as_posix()
                try:
                    list(yaml.safe_load_all(yf.read_text(encoding="utf-8", errors="replace")))
                except yaml.YAMLError as exc:
                    errors.append(f"{rel}: invalid YAML: {exc}")

    if errors:
        outcome.checks.append("config syntax")
        outcome.record("config syntax", 1, "", "\n".join(errors), False)
    return outcome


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
                    code, _out, err, to = _check_js_file(
                        js_file, env, min(15, timeout_seconds)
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

        # 3. Node/TypeScript, Java, HTML/CSS/Asset, and Config syntax checks
        for profile in (
            _run_typescript_profile(sandbox, env, timeout_seconds),
            _run_java_profile(sandbox, env, timeout_seconds),
            _run_web_frontend_profile(sandbox),
            _run_config_syntax_check(sandbox),
        ):
            checks_run.extend(dict.fromkeys(profile.checks))
            not_run_notes.extend(profile.not_run)
            stdout_parts.extend(profile.stdout)
            stderr_parts.extend(profile.stderr)
            if profile.exit_code != 0 and overall_exit == 0:
                overall_exit = profile.exit_code
            timed_out = timed_out or profile.timed_out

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

        # 5. Offline TypeScript contract verification (`tsc --noEmit` on generated-types.ts)
        gen_types = sandbox / "frontend" / "src" / "api" / "generated-types.ts"
        if gen_types.is_file():
            if shutil.which("tsc"):
                checks_run.append("tsc --noEmit")
                code, out, err, to = _exec_sandboxed_cmd(
                    [
                        "tsc",
                        "--noEmit",
                        "--strict",
                        "--target",
                        "ES2022",
                        "--module",
                        "ESNext",
                        str(gen_types),
                    ],
                    cwd=sandbox,
                    env=env,
                    timeout_seconds=min(30, timeout_seconds),
                )
                timed_out = timed_out or to
                if code != 0:
                    if overall_exit == 0:
                        overall_exit = code
                    stderr_parts.append(f"[tsc --noEmit]\n{(out + '\n' + err).strip()}")
                else:
                    stdout_parts.append("[tsc --noEmit] generated-types.ts type-check OK")
            else:
                not_run_notes.append("tsc not installed for TypeScript contract check")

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
            "tsc_available": shutil.which("tsc") is not None,
            "java_available": shutil.which("javac") is not None,
            "maven_available": shutil.which("mvn") is not None,
        }

    @app.get("/capabilities")
    def capabilities() -> dict[str, Any]:
        """Stage E5 Runner v2 offline stack & cache inventory."""
        m2_cache = Path(os.environ.get("MAVEN_OFFLINE_REPO", "/opt/m2-cache"))
        return {
            "runner_version": "2.0",
            "python": {
                "version": sys.version.split()[0],
                "pytest": True,
                "numpy": importlib.util.find_spec("numpy") is not None,
                "pandas": importlib.util.find_spec("pandas") is not None,
            },
            "javascript_typescript": {
                "node": shutil.which("node") is not None,
                "tsc": shutil.which("tsc") is not None,
            },
            "php": {"cli": shutil.which("php") is not None},
            "java": {
                "javac": shutil.which("javac") is not None,
                "mvn": shutil.which("mvn") is not None,
                "maven_offline_cache": m2_cache.is_dir(),
            },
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
