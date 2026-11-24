import pytest

from factory.agents.base import ArtifactSpec
from factory.orchestrator.graph import OwnershipError, _norm_path
from factory.schemas.common import AgentRole, ArtifactType


def assert_no_foreign_overwrite(
    role: AgentRole,
    specs: list[ArtifactSpec],
    owners: dict[str, str],
) -> None:
    if not specs or role.value in {"qa"}:
        return
    for spec in specs:
        owner = owners.get(_norm_path(spec.path))
        if owner is not None and owner != role.value:
            raise OwnershipError(
                f"{role.value} may not overwrite '{spec.path}' (owned by {owner})"
            )


def test_ownership_guard_rejects_foreign_overwrites():
    owners = {
        _norm_path("docs/auth_spec.md"): AgentRole.AUTH.value,
        _norm_path("app/auth/models.py"): AgentRole.AUTH.value,
        _norm_path("app/database.py"): AgentRole.BACKEND.value,
    }

    # Backend attempts to overwrite app/auth/models.py owned by auth
    with pytest.raises(OwnershipError, match="backend may not overwrite 'app/auth/models.py'"):
        assert_no_foreign_overwrite(
            role=AgentRole.BACKEND,
            specs=[
                ArtifactSpec(
                    name="main",
                    path="app/main.py",
                    content="",
                    artifact_type=ArtifactType.CODE,
                ),
                ArtifactSpec(
                    name="models",
                    path="app/auth/models.py",
                    content="",
                    artifact_type=ArtifactType.CODE,
                ),
            ],
            owners=owners,
        )


def test_ownership_guard_allows_qa_overwrite():
    owners = {
        _norm_path("app/main.py"): AgentRole.BACKEND.value,
        _norm_path("app/auth/models.py"): AgentRole.AUTH.value,
    }
    # QA is allowed to overwrite files for repair
    assert_no_foreign_overwrite(
        role=AgentRole.QA,
        specs=[
            ArtifactSpec(
                name="main",
                path="app/main.py",
                content="",
                artifact_type=ArtifactType.CODE,
            ),
            ArtifactSpec(
                name="models",
                path="app/auth/models.py",
                content="",
                artifact_type=ArtifactType.CODE,
            ),
        ],
        owners=owners,
    )
