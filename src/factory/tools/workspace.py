"""Sandboxed file tool confined strictly to a single run's workspace folder."""

import hashlib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


class WorkspaceBoundaryError(ValueError):
    """Raised when a path attempts to read or write outside the run workspace."""


@dataclass(frozen=True, slots=True)
class WrittenFile:
    relative_path: str
    absolute_path: Path
    sha256: str
    size_bytes: int


class WorkspaceTool:
    """Confines all file operations to `<root>/<run_id>`."""

    def __init__(self, root: Path) -> None:
        self._root = root.resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    @property
    def root(self) -> Path:
        return self._root

    def _resolve(self, relative_path: str) -> tuple[str, Path]:
        normalised = relative_path.replace("\\", "/").strip()
        if not normalised:
            raise WorkspaceBoundaryError("Path must not be empty")
        if len(normalised) > 1 and normalised[1] == ":":
            raise WorkspaceBoundaryError(f"Drive-letter paths are forbidden: {relative_path}")

        posix = PurePosixPath(normalised)
        if posix.is_absolute() or ".." in posix.parts:
            raise WorkspaceBoundaryError(f"Path escapes workspace boundary: {relative_path}")

        if any(part.lower() == ".git" for part in posix.parts):
            raise WorkspaceBoundaryError(f"The .git folder is off limits: {relative_path}")

        # Reject any symlink component along the path inside the workspace.
        cursor = self._root
        for part in posix.parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise WorkspaceBoundaryError(
                    f"Symlink paths are forbidden inside the workspace: {relative_path}"
                )

        target = (self._root / Path(*posix.parts)).resolve()
        try:
            rel_resolved = target.relative_to(self._root)
        except ValueError as exc:
            raise WorkspaceBoundaryError(
                f"Resolved path escapes workspace boundary: {relative_path}"
            ) from exc

        if target == self._root:
            raise WorkspaceBoundaryError(
                f"Path must point to a file, not the workspace root: {relative_path}"
            )

        return rel_resolved.as_posix(), target

    def write_text(self, relative_path: str, content: str) -> WrittenFile:
        rel, target = self._resolve(relative_path)
        if target.is_dir():
            raise WorkspaceBoundaryError(f"Path is an existing directory: {relative_path}")
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = content.encode("utf-8")
        target.write_bytes(raw)
        return WrittenFile(
            relative_path=rel,
            absolute_path=target,
            sha256=hashlib.sha256(raw).hexdigest(),
            size_bytes=len(raw),
        )

    def read_text(self, relative_path: str) -> str:
        _, target = self._resolve(relative_path)
        return target.read_text(encoding="utf-8")

    def exists(self, relative_path: str) -> bool:
        _, target = self._resolve(relative_path)
        return target.exists()

    def list_files(self) -> list[str]:
        """All files in the workspace (relative POSIX paths), excluding Git internals and symlinks."""
        files = []
        for p in self._root.rglob("*"):
            if p.is_symlink():
                continue
            rel = p.relative_to(self._root)
            if p.is_file() and all(part.lower() != ".git" for part in rel.parts):
                files.append(rel.as_posix())
        return sorted(files)


def resolve_run_workspace_path(
    workspaces_dir: Path,
    run_id: str,
    target_dir: str | None = None,
) -> Path:
    """Resolve the filesystem directory for a run workspace.

    If ``target_dir`` is specified:
      - Normalizes path and ensures it stays strictly contained inside ``workspaces_dir``.
      - Strips leading "workspaces/" if provided by user/UI.
    Otherwise defaults to ``workspaces_dir / run_id``.
    """
    base = workspaces_dir.resolve()
    if not target_dir or not target_dir.strip():
        resolved = (base / run_id).resolve()
    else:
        cleaned = target_dir.strip().replace("\\", "/").strip("/")
        if cleaned.startswith("workspaces/"):
            cleaned = cleaned[len("workspaces/") :].strip("/")
        if not cleaned:
            resolved = (base / run_id).resolve()
        else:
            resolved = (base / cleaned).resolve()

    try:
        rel = resolved.relative_to(base)
    except ValueError as exc:
        raise WorkspaceBoundaryError(
            f"Target directory escapes workspaces boundary: {target_dir}"
        ) from exc

    if rel == Path(".") or resolved == base:
        raise WorkspaceBoundaryError(
            f"Target directory must be a subdirectory inside workspaces: {target_dir or run_id}"
        )

    return resolved
