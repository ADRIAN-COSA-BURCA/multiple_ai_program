"""Minimal Git wrapper: one local repository per generated project workspace."""

import shutil
import subprocess
from pathlib import Path


class GitError(RuntimeError):
    """Raised when git is missing or a git command fails."""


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

    def _run(self, *args: str) -> str:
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
        return proc.stdout.strip()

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

    def log(self) -> list[str]:
        """Commit subjects, oldest first."""
        if not (self._root / ".git").exists():
            return []
        out = self._run("log", "--reverse", "--format=%s")
        return out.splitlines() if out else []
