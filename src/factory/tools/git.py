"""Minimal Git wrapper: local repository commits and structured unified diff parsing."""

from __future__ import annotations

import contextlib
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

_HUNK_HEADER_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)$")


class GitError(RuntimeError):
    """Raised when git is missing or a git command fails."""


@dataclass(frozen=True, slots=True)
class DiffLine:
    line_type: str  # "add" | "del" | "context"
    marker: str  # "+" | "-" | " "
    old_lineno: int | None
    new_lineno: int | None
    content: str


@dataclass(frozen=True, slots=True)
class DiffHunk:
    header: str
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: list[DiffLine] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class DiffFileEntry:
    path: str
    status: str  # "modified" | "added" | "deleted"
    additions: int
    deletions: int
    is_test: bool
    patch: str
    hunks: list[DiffHunk] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class GitPushResult:
    success: bool
    repo_url: str
    branch: str
    commit_hash: str
    message: str


@dataclass(frozen=True, slots=True)
class GitCommitEntry:
    hash: str
    short_hash: str
    subject: str
    timestamp: str | None = None



def sanitize_git_output(text: str) -> str:
    """Scrub embedded passwords or access tokens from git output/error strings."""
    return re.sub(r"(https?://)[^@/]+@", r"\1***@", text)


def is_test_file_path(path: str) -> bool:
    normalised = path.replace("\\", "/").lower()
    parts = normalised.split("/")
    filename = parts[-1] if parts else normalised
    test_suffixes = ("_test.py", ".test.ts", ".test.tsx", ".test.js", ".spec.ts", ".spec.js")
    return (
        "tests" in parts
        or "test" in parts
        or "__tests__" in parts
        or filename.startswith("test_")
        or filename.endswith(test_suffixes)
        or filename == "conftest.py"
    )


def parse_unified_file_patch(patch_text: str) -> tuple[list[DiffHunk], int, int]:
    """Parse a single-file unified git diff into structured hunks with old/new line numbers."""
    hunks: list[DiffHunk] = []
    current_lines: list[DiffLine] = []
    current_meta: tuple[str, int, int, int, int] | None = None
    old_ln = 0
    new_ln = 0
    additions = 0
    deletions = 0

    def _flush() -> None:
        nonlocal current_meta, current_lines
        if current_meta is not None:
            hdr, os_, oc, ns, nc = current_meta
            hunks.append(
                DiffHunk(
                    header=hdr,
                    old_start=os_,
                    old_count=oc,
                    new_start=ns,
                    new_count=nc,
                    lines=list(current_lines),
                )
            )
        current_meta = None
        current_lines = []

    skip_prefixes = (
        "diff --git ",
        "index ",
        "--- ",
        "+++ ",
        "new file mode",
        "deleted file mode",
    )
    for raw_line in patch_text.splitlines():
        if raw_line.startswith(skip_prefixes):
            continue
        m = _HUNK_HEADER_RE.match(raw_line)
        if m:
            _flush()
            old_start = int(m.group(1))
            old_count = int(m.group(2)) if m.group(2) is not None else 1
            new_start = int(m.group(3))
            new_count = int(m.group(4)) if m.group(4) is not None else 1
            current_meta = (raw_line, old_start, old_count, new_start, new_count)
            old_ln = old_start
            new_ln = new_start
            continue

        if current_meta is None:
            continue

        if raw_line.startswith("+"):
            additions += 1
            current_lines.append(
                DiffLine(
                    line_type="add",
                    marker="+",
                    old_lineno=None,
                    new_lineno=new_ln,
                    content=raw_line[1:],
                )
            )
            new_ln += 1
        elif raw_line.startswith("-"):
            deletions += 1
            current_lines.append(
                DiffLine(
                    line_type="del",
                    marker="-",
                    old_lineno=old_ln,
                    new_lineno=None,
                    content=raw_line[1:],
                )
            )
            old_ln += 1
        elif raw_line.startswith(" "):
            current_lines.append(
                DiffLine(
                    line_type="context",
                    marker=" ",
                    old_lineno=old_ln,
                    new_lineno=new_ln,
                    content=raw_line[1:],
                )
            )
            old_ln += 1
            new_ln += 1
        elif raw_line.startswith("\\ No newline at end of file"):
            continue

    _flush()
    return hunks, additions, deletions


def parse_unified_diff(
    full_patch: str,
    status_map: dict[str, str] | None = None,
) -> list[DiffFileEntry]:
    """Split a full multi-file `git diff` into structured DiffFileEntry objects."""
    if not full_patch.strip():
        return []

    status_lookup = status_map or {}
    chunks: list[tuple[str, list[str]]] = []
    current_path: str | None = None
    current_buf: list[str] = []

    for line in full_patch.splitlines():
        if line.startswith("diff --git "):
            if current_path is not None:
                chunks.append((current_path, current_buf))
            # Extract b/<path>
            parts = line.split(" b/", 1)
            current_path = parts[1].strip() if len(parts) == 2 else line
            current_buf = [line]
        else:
            if current_path is not None:
                current_buf.append(line)

    if current_path is not None:
        chunks.append((current_path, current_buf))

    entries: list[DiffFileEntry] = []
    for path, buf in chunks:
        file_patch = "\n".join(buf) + "\n"
        hunks, adds, dels = parse_unified_file_patch(file_patch)
        raw_status = status_lookup.get(path, "")
        if raw_status.startswith("A") or "new file mode" in file_patch:
            st = "added"
        elif raw_status.startswith("D") or "deleted file mode" in file_patch:
            st = "deleted"
        else:
            st = "modified"
        entries.append(
            DiffFileEntry(
                path=path,
                status=st,
                additions=adds,
                deletions=dels,
                is_test=is_test_file_path(path),
                patch=file_patch,
                hunks=hunks,
            )
        )
    return entries


class GitTool:
    """Runs a small, fixed set of git commands inside one workspace folder."""

    def __init__(
        self,
        root: Path,
        *,
        author_name: str = "AI Software Factory",
        author_email: str = "factory@localhost",
    ) -> None:
        self._root = root.resolve()
        self._author_name = author_name
        self._author_email = author_email

    @staticmethod
    def is_available() -> bool:
        return shutil.which("git") is not None

    def _run(self, *args: str, strip: bool = True) -> str:
        if not self.is_available():
            raise GitError("git executable not found")
        cmd = [
            "git",
            # Bind-mounted Windows folders can look "owned by someone else" in Docker.
            "-c",
            "safe.directory=*",
            "-c",
            f"user.name={self._author_name}",
            "-c",
            f"user.email={self._author_email}",
            "-c",
            "core.autocrlf=false",
            "-c",
            "core.fileMode=false",
            *args,
        ]
        try:
            proc = subprocess.run(  # noqa: S603 - fixed executable, no shell
                cmd, cwd=self._root, capture_output=True, text=True, timeout=60, check=False
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise GitError(f"git {args[0]} could not run: {exc}") from exc
        if proc.returncode != 0:
            raise GitError(f"git {args[0]} failed: {proc.stderr.strip() or proc.stdout.strip()}")
        return proc.stdout.strip() if strip else proc.stdout

    def ensure_repo(self) -> None:
        self._root.mkdir(parents=True, exist_ok=True)
        if not (self._root / ".git").exists():
            self._run("init", "-b", "main")

    def commit_all(self, message: str) -> str | None:
        """Stage and commit everything. Returns the short hash, or None if nothing changed."""
        self.ensure_repo()
        self._run("add", "-A")
        if not self._run("status", "--porcelain"):
            return None
        self._run("commit", "-m", message)
        return self._run("rev-parse", "--short", "HEAD")

    def head_sha(self, *, short: bool = False) -> str | None:
        if not (self._root / ".git").exists():
            return None
        args = ["rev-parse", "--short", "HEAD"] if short else ["rev-parse", "HEAD"]
        try:
            return self._run(*args)
        except GitError:
            return None

    def diff_from(self, base_ref: str, target_ref: str = "HEAD") -> tuple[str, list[DiffFileEntry]]:
        """Return (raw_unified_patch, structured_files) comparing `base_ref` to `target_ref`."""
        if not (self._root / ".git").exists():
            return "", []
        name_status_out = self._run("diff", "--name-status", base_ref, target_ref)
        status_map: dict[str, str] = {}
        for line in name_status_out.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                status_map[parts[-1].strip()] = parts[0].strip()

        raw_patch = self._run(
            "diff",
            "--no-color",
            "--unified=3",
            base_ref,
            target_ref,
            strip=False,
        )
        entries = parse_unified_diff(raw_patch, status_map)
        return raw_patch, entries

    def log(self) -> list[str]:
        """Commit subjects, oldest first."""
        if not (self._root / ".git").exists():
            return []
        out = self._run("log", "--reverse", "--format=%s")
        return out.splitlines() if out else []

    def log_entries(self) -> list[GitCommitEntry]:
        """Return structured commit entries from oldest to newest."""
        if not (self._root / ".git").exists():
            return []
        out = self._run("log", "--reverse", "--format=%H|%h|%s|%cI")
        entries: list[GitCommitEntry] = []
        for line in out.splitlines():
            parts = line.split("|", 3)
            if len(parts) >= 3:
                entries.append(
                    GitCommitEntry(
                        hash=parts[0],
                        short_hash=parts[1],
                        subject=parts[2],
                        timestamp=parts[3] if len(parts) > 3 else None,
                    )
                )
        return entries

    def find_commit_for_task(self, sequence: int, role: str | None = None) -> str | None:
        """Find the commit hash created for a specific task sequence (0-indexed)."""
        prefix = f"{sequence + 1:02d} "
        entries = self.log_entries()
        for e in entries:
            if e.subject.startswith(prefix):
                return e.hash
        # Fallback if commit subject did not use 0-padded prefix:
        if 0 <= sequence < len(entries):
            return entries[sequence].hash
        return None

    def rollback_to(self, commit_hash: str) -> str:
        """Reset working tree and index to `commit_hash` and clean untracked files."""
        if not (self._root / ".git").exists():
            raise GitError("Workspace has no git repository.")
        target = commit_hash.strip()
        if not target:
            raise GitError("Commit hash is required for rollback.")

        try:
            self._run("cat-file", "-e", target)
        except GitError as exc:
            raise GitError(f"Commit '{target}' does not exist in workspace repository.") from exc

        # Optional backup branch before reset so history is preserved
        with contextlib.suppress(GitError):
            self._run("branch", "-f", "backup-before-rollback", "HEAD")

        self._run("reset", "--hard", target)
        self._run("clean", "-fd")
        return self.head_sha(short=True) or target

    def create_tag(self, tag_name: str, message: str = "") -> str | None:
        """Create or move a Git tag at HEAD (committing pending changes first if needed)."""
        clean_tag = tag_name.strip()
        if not clean_tag or not re.match(r"^[A-Za-z0-9._/-]+$", clean_tag):
            raise GitError(f"Invalid git tag name: {tag_name!r}")
        self.ensure_repo()
        self.commit_all(message or f"checkpoint: {clean_tag}")
        head = self.head_sha(short=True)
        if not head:
            return None
        if message.strip():
            self._run("tag", "-f", "-a", clean_tag, "-m", message.strip())
        else:
            self._run("tag", "-f", clean_tag)
        return head

    def list_tags(self) -> list[str]:
        """Return all Git tags present in the workspace repository."""
        if not (self._root / ".git").exists():
            return []
        try:
            out = self._run("tag", "--list")
            return [t.strip() for t in out.splitlines() if t.strip()]
        except GitError:
            return []

    def rollback_to_tag(self, tag_name: str) -> str:
        """Reset workspace to an existing Git tag (creating a backup branch first)."""
        clean_tag = tag_name.strip()
        if clean_tag not in self.list_tags():
            raise GitError(f"Git tag '{clean_tag}' does not exist in workspace repository.")
        return self.rollback_to(clean_tag)


    def push_to_remote(
        self,
        repo_url: str,
        *,
        branch: str = "main",
        token: str | None = None,
        force: bool = False,
        remote_name: str = "origin",
    ) -> GitPushResult:
        """Push workspace commits to a remote Git repository (e.g. GitHub).

        Uses an ephemeral in-memory authenticated URL if `token` is given, and
        ensures tokens are never written into `.git/config` or leaked in error strings.
        """
        clean_url = repo_url.strip()
        if not clean_url:
            raise GitError("Remote repository URL is required.")
        clean_url = sanitize_git_output(clean_url).replace("***@", "")

        if not (self._root / ".git").exists():
            raise GitError("Workspace has no git repository.")
        head = self.head_sha(short=True)
        if not head:
            raise GitError("Workspace has no git commits to push.")

        target_push_url = clean_url
        if token and token.strip():
            tok = token.strip()
            if clean_url.startswith("https://"):
                target_push_url = f"https://x-access-token:{tok}@{clean_url[8:]}"
            elif clean_url.startswith("http://"):
                target_push_url = f"http://x-access-token:{tok}@{clean_url[7:]}"

        cmd = ["push", target_push_url, f"HEAD:{branch}"]
        if force:
            cmd.insert(1, "--force")

        try:
            self._run(*cmd, strip=True)
        except GitError as exc:
            sanitized = sanitize_git_output(str(exc))
            raise GitError(sanitized) from None

        with contextlib.suppress(GitError):
            remotes = self._run("remote").splitlines()
            if remote_name in remotes:
                self._run("remote", "set-url", remote_name, clean_url)
            else:
                self._run("remote", "add", remote_name, clean_url)

        return GitPushResult(
            success=True,
            repo_url=clean_url,
            branch=branch,
            commit_hash=head,
            message=f"Pushed HEAD ({head}) to {clean_url} on branch {branch} successfully.",
        )

