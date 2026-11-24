import pytest

from factory.db.models import Run
from factory.schemas import ArtifactType
from factory.tools import ArtifactStore, WorkspaceBoundaryError, WorkspaceTool


def test_workspace_read_write_list(tmp_path):
    ws = WorkspaceTool(tmp_path / "run-1")
    written = ws.write_text("docs/prd.md", "# PRD\nHello")
    assert written.relative_path == "docs/prd.md"
    assert written.size_bytes == len(b"# PRD\nHello")
    assert len(written.sha256) == 64
    assert ws.exists("docs/prd.md")
    assert ws.read_text("docs/prd.md") == "# PRD\nHello"
    assert ws.list_files() == ["docs/prd.md"]


@pytest.mark.parametrize(
    "bad_path",
    [
        "../escape.txt",
        "a/../../escape.txt",
        "/etc/passwd",
        "C:\\Windows\\win.ini",
        "",
        ".",
        "./",
        ".git/config",
        "sub/.GIT/hooks/pre-commit",
    ],
)
def test_workspace_rejects_traversal(tmp_path, bad_path):
    ws = WorkspaceTool(tmp_path / "run-1")
    with pytest.raises(WorkspaceBoundaryError):
        ws.write_text(bad_path, "nope")


def test_workspace_rejects_writing_over_a_directory(tmp_path):
    ws = WorkspaceTool(tmp_path / "run-1")
    ws.write_text("docs/prd.md", "x")
    with pytest.raises(WorkspaceBoundaryError):
        ws.write_text("docs", "nope")


def test_workspace_rejects_symlink_escape(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    ws = WorkspaceTool(tmp_path / "run-1")
    link = ws.root / "sneaky"
    link.symlink_to(outside, target_is_directory=True)
    with pytest.raises(WorkspaceBoundaryError):
        ws.write_text("sneaky/pwn.txt", "nope")


async def test_artifact_store_auto_versions(tmp_path, db_session):
    run = Run(project_name="demo-app", prompt="build demo")
    db_session.add(run)
    await db_session.flush()

    store = ArtifactStore(db_session, WorkspaceTool(tmp_path / run.id))
    a1 = await store.save(
        run_id=run.id,
        task_id=None,
        name="prd",
        artifact_type=ArtifactType.MARKDOWN,
        path="docs/prd.md",
        content="v1",
    )
    a2 = await store.save(
        run_id=run.id,
        task_id=None,
        name="prd",
        artifact_type=ArtifactType.MARKDOWN,
        path="docs/prd.md",
        content="v2 updated",
    )
    assert a1.version == 1
    assert a2.version == 2
    assert a1.content_sha256 != a2.content_sha256
    assert a2.size_bytes == len(b"v2 updated")


def test_resolve_run_workspace_path_default(tmp_path):
    from factory.tools.workspace import resolve_run_workspace_path

    base = tmp_path / "workspaces"
    p = resolve_run_workspace_path(base, "run-123", target_dir=None)
    assert p == base / "run-123"


def test_resolve_run_workspace_path_custom_slug(tmp_path):
    from factory.tools.workspace import resolve_run_workspace_path

    base = tmp_path / "workspaces"
    p = resolve_run_workspace_path(base, "run-123", target_dir="my-custom-notes")
    assert p == base / "my-custom-notes"

    # Strips leading workspaces/ prefix if user types workspaces/my-app
    p2 = resolve_run_workspace_path(base, "run-123", target_dir="workspaces/my-app")
    assert p2 == base / "my-app"


def test_resolve_run_workspace_path_rejects_escape(tmp_path):
    from factory.tools.workspace import WorkspaceBoundaryError, resolve_run_workspace_path

    base = tmp_path / "workspaces"
    with pytest.raises(WorkspaceBoundaryError):
        resolve_run_workspace_path(base, "run-123", target_dir="../outside")
