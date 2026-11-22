"""Versioned artifact persistence: writes to WorkspaceTool and records in MySQL/SQLite."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.db.models import Artifact
from factory.schemas.common import ArtifactType
from factory.tools.workspace import WorkspaceTool


class ArtifactStore:
    """Saves agent outputs to disk and maintains versioned rows in `artifacts`."""

    def __init__(self, session: AsyncSession, workspace: WorkspaceTool) -> None:
        self._session = session
        self._workspace = workspace

    async def save(
        self,
        *,
        run_id: str,
        task_id: str | None,
        name: str,
        artifact_type: ArtifactType,
        path: str,
        content: str,
    ) -> Artifact:
        written = self._workspace.write_text(path, content)

        stmt = select(func.coalesce(func.max(Artifact.version), 0)).where(
            Artifact.run_id == run_id,
            Artifact.name == name,
        )
        current_max = int((await self._session.execute(stmt)).scalar_one())
        next_version = current_max + 1

        artifact = Artifact(
            run_id=run_id,
            task_id=task_id,
            name=name,
            artifact_type=artifact_type.value,
            version=next_version,
            path=written.relative_path,
            content_sha256=written.sha256,
            size_bytes=written.size_bytes,
        )
        self._session.add(artifact)
        await self._session.flush()
        return artifact
