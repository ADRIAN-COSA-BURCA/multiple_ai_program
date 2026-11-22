import pytest

from factory.tools import GitTool, WorkspaceTool

pytestmark = pytest.mark.skipif(not GitTool.is_available(), reason="git is not installed")


def test_git_tool_commits_only_when_something_changed(tmp_path):
    ws = WorkspaceTool(tmp_path / "run-1")
    git = GitTool(ws.root)
    assert git.log() == []

    ws.write_text("docs/prd.md", "# PRD")
    first = git.commit_all("01 product_manager: Write PRD")
    assert first and len(first) >= 7
    assert git.commit_all("nothing new") is None

    ws.write_text("app/main.py", "print('hi')\n")
    assert git.commit_all("02 backend: Implement") != first
    assert git.log() == ["01 product_manager: Write PRD", "02 backend: Implement"]

    # Git internals never show up as project files.
    assert ws.list_files() == ["app/main.py", "docs/prd.md"]
