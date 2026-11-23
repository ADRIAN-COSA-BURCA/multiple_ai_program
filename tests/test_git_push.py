from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

import pytest

from factory.tools.git import GitError, GitTool, sanitize_git_output


def test_sanitize_git_output():
    text = (
        "fatal: unable to access "
        "'https://x-access-token:ghp_secret123456789@github.com/org/repo.git/': 403"
    )
    sanitized = sanitize_git_output(text)
    assert "ghp_secret123456789" not in sanitized
    assert "https://***@github.com/org/repo.git/" in sanitized

    text2 = "Pushing to http://oauth2:token999@gitlab.example.com/project.git"
    sanitized2 = sanitize_git_output(text2)
    assert "token999" not in sanitized2
    assert "http://***@gitlab.example.com/project.git" in sanitized2


def test_git_push_to_bare_repo(tmp_path: Path):
    # Set up a local bare repository representing a remote GitHub repository
    remote_bare = tmp_path / "remote.git"
    remote_bare.mkdir()
    subprocess.run(["git", "init", "--bare", "-b", "main"], cwd=remote_bare, check=True)

    # Set up local workspace
    ws_dir = tmp_path / "workspace"
    ws_dir.mkdir()
    (ws_dir / "README.md").write_text("# Test Project\n")

    tool = GitTool(ws_dir)
    tool.ensure_repo()
    commit_sha = tool.commit_all("Initial commit")
    assert commit_sha is not None

    # Push to bare repo
    result = tool.push_to_remote(str(remote_bare.resolve()), branch="main")
    assert result.success is True
    assert result.commit_hash == commit_sha
    assert result.branch == "main"

    # Verify the bare repo received the commit
    out = subprocess.run(
        ["git", "log", "-1", "--format=%s", "main"],
        cwd=remote_bare,
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.strip() == "Initial commit"


def test_git_push_requires_commits(tmp_path: Path):
    ws_dir = tmp_path / "empty_workspace"
    ws_dir.mkdir()
    tool = GitTool(ws_dir)
    tool.ensure_repo()

    with pytest.raises(GitError, match="has no git commits"):
        tool.push_to_remote("https://github.com/owner/repo.git")


def test_git_push_token_scrubbed_on_network_failure(tmp_path: Path):
    ws_dir = tmp_path / "failing_ws"
    ws_dir.mkdir()
    (ws_dir / "app.py").write_text("print('hi')\n")
    tool = GitTool(ws_dir)
    tool.commit_all("First commit")

    secret_token = "ghp_SUPER_SECRET_TOKEN_DO_NOT_LEAK"
    fake_url = "https://127.0.0.1:9999/does-not-exist/repo.git"

    with pytest.raises(GitError) as exc_info:
        tool.push_to_remote(fake_url, token=secret_token)

    err_msg = str(exc_info.value)
    assert secret_token not in err_msg
    assert "***@" in err_msg or "failed" in err_msg


async def test_api_push_github_endpoint(client, workspaces_dir, tmp_path: Path):
    # Set up a bare remote
    remote_bare = tmp_path / "api_remote.git"
    remote_bare.mkdir()
    await asyncio.to_thread(
        subprocess.run,
        ["git", "init", "--bare", "-b", "main"],
        cwd=remote_bare,
        check=True,
    )

    # Create a run
    resp = await client.post(
        "/runs",
        json={"project_name": "push-test", "prompt": "Build a test app"},
    )
    assert resp.status_code == 201
    run_id = resp.json()["id"]

    # Use the test workspaces_dir fixture
    ws_dir = workspaces_dir / run_id
    ws_dir.mkdir(parents=True, exist_ok=True)
    (ws_dir / "index.html").write_text("<h1>Hello World</h1>\n")

    tool = GitTool(ws_dir)
    tool.commit_all("Add index.html")

    # Call the push endpoint
    push_resp = await client.post(
        f"/runs/{run_id}/push-github",
        json={
            "repo_url": str(remote_bare.resolve()),
            "branch": "main",
            "token": "ghp_mock_token_123",
            "force": False,
        },
    )
    assert push_resp.status_code == 200, push_resp.text
    data = push_resp.json()
    assert data["success"] is True
    assert data["branch"] == "main"
    assert "Successfully" in data["message"] or "Pushed" in data["message"]

