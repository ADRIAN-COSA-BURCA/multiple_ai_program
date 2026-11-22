"""Repository intake: copy a local folder or shallow-clone a Git URL into the run workspace."""

import shutil
import subprocess
from pathlib import Path

IGNORED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        "env",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        ".next",
        ".nuxt",
        "dist",
        "build",
        "target",
        "vendor",
        ".idea",
        ".vscode",
    }
)

GIT_URL_PREFIXES = ("https://", "http://", "git@", "ssh://")


class IntakeError(RuntimeError):
    """Raised when a source repository cannot be copied or cloned."""


def is_git_url(source: str) -> bool:
    s = source.strip()
    return s.startswith(GIT_URL_PREFIXES)


def intake_repository(source: str, workspace_root: Path, *, max_files: int = 500) -> Path:
    """Populate `<workspace_root>/source` from a local directory or Git URL.

    Idempotent: if `<workspace_root>/source` already exists and is non-empty, it is reused.
    """
    dest = (workspace_root / "source").resolve()
    if dest.exists() and any(dest.iterdir()):
        return dest

    source_str = source.strip()
    if not source_str:
        raise IntakeError("Source repository path or URL must not be empty")

    if is_git_url(source_str):
        _clone_repo(source_str, dest)
        return dest

    src_path = Path(source_str).expanduser().resolve()
    if not src_path.exists():
        raise IntakeError(f"Source directory does not exist: {source_str}")
    if not src_path.is_dir():
        raise IntakeError(f"Source path is not a directory: {source_str}")

    # Guard against copying a directory into itself.
    try:
        dest.relative_to(src_path)
    except ValueError:
        pass
    else:
        raise IntakeError("Destination workspace cannot be inside the source directory")

    _copy_local(src_path, dest, max_files=max_files)
    return dest


def _copy_local(src: Path, dest: Path, *, max_files: int) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    copied = 0
    for item in sorted(src.rglob("*")):
        rel = item.relative_to(src)
        if any(part in IGNORED_DIRS for part in rel.parts):
            continue
        if item.is_symlink():
            continue
        if item.is_file():
            copied += 1
            if copied > max_files:
                break
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)


def _clone_repo(url: str, dest: Path) -> None:
    if shutil.which("git") is None:
        raise IntakeError("git is required to clone remote repositories")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        shutil.rmtree(dest)
    try:
        proc = subprocess.run(  # noqa: S603 - fixed executable, no shell
            ["git", "clone", "--depth", "1", url, str(dest)],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise IntakeError(f"git clone failed: {exc}") from exc
    if proc.returncode != 0:
        raise IntakeError(f"git clone failed: {proc.stderr.strip() or proc.stdout.strip()}")

    # Remove the nested .git folder so the run workspace's own Git repo tracks files cleanly.
    nested_git = dest / ".git"
    if nested_git.exists():
        shutil.rmtree(nested_git, ignore_errors=True)
