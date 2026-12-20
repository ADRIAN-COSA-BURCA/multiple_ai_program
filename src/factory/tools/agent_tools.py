"""Bounded, workspace-jailed AgentToolGateway for multi-turn tool loops (Stage E1).

Security invariants (OWASP LLM06 — Excessive Agency mitigation):
- Every file operation passes through `WorkspaceTool` (blocks `..`, drive paths, `.git`, symlinks).
- Secret files (`.env`, `.env.*`, `*.pem`, `*.key`, `id_rsa`) are strictly blocked for read/write.
- Optional `allowed_write_prefixes` enforces least-privilege write boundaries per agent role.
- Zero shell execution, zero network access, zero Docker socket access.
- Every invocation is recorded in `audit_log` with latency, status, and byte counts.
"""

from __future__ import annotations

import re
import time
from decimal import Decimal
from pathlib import PurePosixPath
from typing import Literal

from pydantic import BaseModel

from factory.tools.workspace import WorkspaceBoundaryError, WorkspaceTool

ToolName = Literal["list_files", "read_file", "grep_files", "patch_file", "write_file"]

MAX_READ_LINES = 300
MAX_READ_CHARS = 24_000
MAX_WRITE_BYTES = 128_000
MAX_GREP_MATCHES = 40
MAX_LIST_RESULTS = 200

_SECRET_FILE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(^|/)\.env(\.|$)", re.IGNORECASE),
    re.compile(r"\.(pem|key|p12|pfx|jks)$", re.IGNORECASE),
    re.compile(r"(^|/)id_(rsa|ed25519|ecdsa)(\.pub)?$", re.IGNORECASE),
    re.compile(r"(^|/)credentials\.json$", re.IGNORECASE),
)

_BINARY_EXTS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".pdf",
        ".zip",
        ".tar",
        ".gz",
        ".db",
        ".sqlite",
        ".sqlite3",
        ".pyc",
        ".exe",
        ".dll",
        ".so",
        ".woff",
        ".woff2",
    }
)


class ToolLoopTurn(BaseModel):
    """Flat, provider-safe structured schema for one turn of a bounded agentic tool loop."""

    action: Literal["tool_call", "final_answer"]
    tool_name: ToolName | None = None
    path: str | None = None
    prefix: str | None = None
    pattern: str | None = None
    start_line: int | None = None
    end_line: int | None = None
    target: str | None = None
    replacement: str | None = None
    content: str | None = None
    summary: str = ""


class ToolCallResult(BaseModel):
    tool_name: str
    ok: bool
    output: str = ""
    error: str | None = None
    bytes_processed: int = 0
    duration_ms: int = 0


class ToolAuditEntry(BaseModel):
    turn: int
    tool_name: str
    path: str | None = None
    ok: bool
    error: str | None = None
    bytes_processed: int = 0
    duration_ms: int = 0


def _normalize_rel(raw: str) -> str:
    p = raw.replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p


def _is_secret_path(rel_path: str) -> bool:
    norm = _normalize_rel(rel_path)
    return any(pat.search(norm) for pat in _SECRET_FILE_PATTERNS)


class AgentToolGateway:
    """Deterministic policy-enforcing tool gateway confined to one WorkspaceTool."""

    def __init__(
        self,
        workspace: WorkspaceTool,
        *,
        allowed_write_prefixes: list[str] | None = None,
        read_only: bool = False,
    ) -> None:
        self._workspace = workspace
        self._read_only = read_only
        self._allowed_write_prefixes = (
            [_normalize_rel(p).rstrip("/") + "/" for p in allowed_write_prefixes if p.strip()]
            if allowed_write_prefixes
            else None
        )
        self.audit_log: list[ToolAuditEntry] = []
        self.modified_files: dict[str, str] = {}

    def _check_secret(self, rel_path: str) -> None:
        if _is_secret_path(rel_path):
            raise WorkspaceBoundaryError(
                f"Access to secret/credential file is forbidden: '{rel_path}'"
            )

    def _check_write_permission(self, rel_path: str) -> None:
        if self._read_only:
            raise WorkspaceBoundaryError("Tool gateway is in read-only mode; writes are forbidden.")
        self._check_secret(rel_path)
        if self._allowed_write_prefixes is None:
            return
        norm = _normalize_rel(rel_path)
        if not any(
            norm.startswith(pref) or norm == pref.rstrip("/")
            for pref in self._allowed_write_prefixes
        ):
            raise WorkspaceBoundaryError(
                f"Write denied for '{norm}'. Allowed prefixes: {self._allowed_write_prefixes}"
            )

    def list_files(self, prefix: str = "", max_results: int = 100) -> ToolCallResult:
        t0 = time.monotonic()
        cap = max(1, min(max_results, MAX_LIST_RESULTS))
        norm_prefix = _normalize_rel(prefix)
        all_files = self._workspace.list_files()
        filtered = [
            f
            for f in all_files
            if not _is_secret_path(f) and (not norm_prefix or f.startswith(norm_prefix))
        ]
        truncated = len(filtered) > cap
        shown = filtered[:cap]
        body = "\n".join(shown) if shown else "(no matching files)"
        if truncated:
            body += f"\n... ({len(filtered) - cap} more file(s) omitted)"
        return ToolCallResult(
            tool_name="list_files",
            ok=True,
            output=body,
            bytes_processed=len(body.encode("utf-8")),
            duration_ms=int((time.monotonic() - t0) * 1000),
        )

    def read_file(
        self, path: str, start_line: int = 1, end_line: int = 200
    ) -> ToolCallResult:
        t0 = time.monotonic()
        self._check_secret(path)
        text = self._workspace.read_text(path)
        lines = text.splitlines()
        s = max(1, start_line)
        e = min(len(lines), max(s, min(end_line, s + MAX_READ_LINES - 1)))
        sliced = [f"{idx}: {lines[idx - 1]}" for idx in range(s, e + 1)]
        out = "\n".join(sliced)
        if len(out) > MAX_READ_CHARS:
            out = out[:MAX_READ_CHARS] + "\n... (truncated at 24KB limit)"
        header = f"File: {_normalize_rel(path)} (lines {s}-{e} of {len(lines)})\n"
        full = header + out
        return ToolCallResult(
            tool_name="read_file",
            ok=True,
            output=full,
            bytes_processed=len(full.encode("utf-8")),
            duration_ms=int((time.monotonic() - t0) * 1000),
        )

    def grep_files(
        self, pattern: str, prefix: str = "", max_matches: int = MAX_GREP_MATCHES
    ) -> ToolCallResult:
        t0 = time.monotonic()
        if not pattern.strip():
            return ToolCallResult(
                tool_name="grep_files",
                ok=False,
                error="Search pattern must not be empty.",
            )
        try:
            regex = re.compile(pattern, re.IGNORECASE)
        except re.error as exc:
            return ToolCallResult(
                tool_name="grep_files",
                ok=False,
                error=f"Invalid regex pattern: {exc}",
            )

        cap = max(1, min(max_matches, MAX_GREP_MATCHES))
        norm_prefix = _normalize_rel(prefix)
        matches: list[str] = []
        for rel in self._workspace.list_files():
            if _is_secret_path(rel):
                continue
            if norm_prefix and not rel.startswith(norm_prefix):
                continue
            if PurePosixPath(rel).suffix.lower() in _BINARY_EXTS:
                continue
            try:
                content = self._workspace.read_text(rel)
            except (UnicodeDecodeError, OSError, WorkspaceBoundaryError):
                continue
            for lineno, line in enumerate(content.splitlines(), start=1):
                if regex.search(line):
                    matches.append(f"{rel}:{lineno}: {line.strip()[:200]}")
                    if len(matches) >= cap:
                        break
            if len(matches) >= cap:
                break

        out = "\n".join(matches) if matches else "(no matches found)"
        return ToolCallResult(
            tool_name="grep_files",
            ok=True,
            output=out,
            bytes_processed=len(out.encode("utf-8")),
            duration_ms=int((time.monotonic() - t0) * 1000),
        )

    def patch_file(self, path: str, target: str, replacement: str) -> ToolCallResult:
        t0 = time.monotonic()
        self._check_write_permission(path)
        if not target:
            return ToolCallResult(
                tool_name="patch_file", ok=False, error="Target snippet must not be empty."
            )
        existing = self._workspace.read_text(path)
        count = existing.count(target)
        if count == 0:
            return ToolCallResult(
                tool_name="patch_file",
                ok=False,
                error=(
                    f"Target snippet not found in '{path}'. "
                    "Read the file first to match exact text."
                ),
            )
        if count > 1:
            return ToolCallResult(
                tool_name="patch_file",
                ok=False,
                error=(
                    f"Target snippet matched {count} times in '{path}'. "
                    "Provide more surrounding context so the patch is unambiguous."
                ),
            )
        updated = existing.replace(target, replacement, 1)
        if len(updated.encode("utf-8")) > MAX_WRITE_BYTES:
            return ToolCallResult(
                tool_name="patch_file",
                ok=False,
                error=f"Resulting file exceeds {MAX_WRITE_BYTES} byte limit.",
            )
        written = self._workspace.write_text(path, updated)
        self.modified_files[written.relative_path] = updated
        return ToolCallResult(
            tool_name="patch_file",
            ok=True,
            output=f"Patched '{written.relative_path}' ({written.size_bytes} bytes).",
            bytes_processed=written.size_bytes,
            duration_ms=int((time.monotonic() - t0) * 1000),
        )

    def write_file(self, path: str, content: str) -> ToolCallResult:
        t0 = time.monotonic()
        self._check_write_permission(path)
        raw_len = len(content.encode("utf-8"))
        if raw_len > MAX_WRITE_BYTES:
            return ToolCallResult(
                tool_name="write_file",
                ok=False,
                error=f"File content ({raw_len} bytes) exceeds {MAX_WRITE_BYTES} byte limit.",
            )
        written = self._workspace.write_text(path, content)
        self.modified_files[written.relative_path] = content
        return ToolCallResult(
            tool_name="write_file",
            ok=True,
            output=f"Wrote '{written.relative_path}' ({written.size_bytes} bytes).",
            bytes_processed=written.size_bytes,
            duration_ms=int((time.monotonic() - t0) * 1000),
        )

    def execute_turn(self, turn_number: int, turn: ToolLoopTurn) -> ToolCallResult:
        """Validate and execute one `ToolLoopTurn` tool request, always logging to `audit_log`."""
        name = turn.tool_name or ""
        t0 = time.monotonic()
        try:
            if name == "list_files":
                res = self.list_files(prefix=turn.prefix or "")
            elif name == "read_file":
                if not turn.path:
                    raise ValueError("read_file requires 'path'")
                res = self.read_file(
                    turn.path,
                    start_line=turn.start_line or 1,
                    end_line=turn.end_line or 200,
                )
            elif name == "grep_files":
                if not turn.pattern:
                    raise ValueError("grep_files requires 'pattern'")
                res = self.grep_files(turn.pattern, prefix=turn.prefix or "")
            elif name == "patch_file":
                if not turn.path or turn.target is None or turn.replacement is None:
                    raise ValueError("patch_file requires 'path', 'target', and 'replacement'")
                res = self.patch_file(turn.path, turn.target, turn.replacement)
            elif name == "write_file":
                if not turn.path or turn.content is None:
                    raise ValueError("write_file requires 'path' and 'content'")
                res = self.write_file(turn.path, turn.content)
            else:
                res = ToolCallResult(
                    tool_name=name or "unknown",
                    ok=False,
                    error=f"Unknown or disallowed tool '{name}'.",
                    duration_ms=int((time.monotonic() - t0) * 1000),
                )
        except (WorkspaceBoundaryError, FileNotFoundError, ValueError, OSError) as exc:
            res = ToolCallResult(
                tool_name=name or "unknown",
                ok=False,
                error=f"{type(exc).__name__}: {exc}",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )

        self.audit_log.append(
            ToolAuditEntry(
                turn=turn_number,
                tool_name=res.tool_name,
                path=turn.path,
                ok=res.ok,
                error=res.error,
                bytes_processed=res.bytes_processed,
                duration_ms=res.duration_ms,
            )
        )
        return res


TOOL_LOOP_SYSTEM_INSTRUCTIONS = """
BOUNDED WORKSPACE TOOL PROTOCOL:
You have access to 5 sandboxed workspace tools via structured JSON turns:
1. list_files(prefix?) — list relative paths in the workspace.
2. read_file(path, start_line?, end_line?) — read bounded line ranges before editing.
3. grep_files(pattern, prefix?) — search text files by regex.
4. patch_file(path, target, replacement) — surgical exact search-and-replace in an existing file.
5. write_file(path, content) — create or replace a file within your allowed write scope.

RULES:
- Always read existing files before patching them so `target` matches verbatim.
- Never attempt to access `.env`, credentials, `.git`, or paths outside the workspace.
- Return `action: "tool_call"` for each tool step, and `action: "final_answer"` with a
  concise `summary` once all edits are complete.
""".strip()


def merge_usage(total_prompt: int, total_comp: int, total_cost: Decimal) -> dict[str, object]:
    return {
        "prompt_tokens": total_prompt,
        "completion_tokens": total_comp,
        "estimated_cost_usd": str(total_cost),
    }
