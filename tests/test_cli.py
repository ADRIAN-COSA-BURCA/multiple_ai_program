"""`factory run` end to end, offline, against a throwaway SQLite database."""

import pytest
import sqlalchemy as sa

from factory.cli import main
from factory.config import get_settings
from factory.db import models  # noqa: F401
from factory.db.base import Base
from factory.db.session import get_engine, get_sessionmaker


def _clear_caches() -> None:
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_sessionmaker.cache_clear()


@pytest.fixture
def cli_env(tmp_path, monkeypatch):
    db_file = tmp_path / "cli.db"
    engine = sa.create_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(engine)
    engine.dispose()

    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file}")
    monkeypatch.setenv("WORKSPACES_DIR", str(tmp_path / "ws"))
    _clear_caches()
    yield tmp_path
    _clear_caches()


def test_cli_run_offline_auto_approve(cli_env, capsys):
    code = main(
        [
            "run",
            "--project",
            "todo-api",
            "--prompt",
            "Build a todo API",
            "--provider",
            "fake",
            "--yes",
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "LLM provider: fake" in out
    assert "Paused at gate 'design_review'" in out
    assert "status: completed" in out
    assert "3. [completed] auth: Design authentication and security controls" in out
    assert "5. [completed] backend: Implement the backend" in out
    assert "app/main.py (v1," in out
    assert len(list((cli_env / "ws").glob("*/app/main.py"))) == 1


def test_cli_without_terminal_leaves_run_paused(cli_env, capsys):
    code = main(
        ["run", "--project", "todo-api", "--prompt", "Build a todo API", "--provider", "fake"]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "status: awaiting_approval" in out
    assert "/resume" in out


def test_cli_reports_bad_input_and_missing_key(cli_env, capsys, monkeypatch):
    assert main(["run", "--project", "Bad Name", "--prompt", "x", "--provider", "fake"]) == 2

    monkeypatch.setenv("GEMINI_API_KEY", "")
    _clear_caches()
    assert main(["run", "--project", "todo-api", "--prompt", "x", "--provider", "gemini"]) == 2
    assert "GEMINI_API_KEY" in capsys.readouterr().err
