"""Run the Alembic migration against SQLite and check the tables exist."""

from pathlib import Path

import sqlalchemy as sa
from alembic import command
from alembic.config import Config

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {"runs", "tasks", "artifacts", "gate_decisions"}


def _config(db_file: Path) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "src/factory/db/migrations"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite+aiosqlite:///{db_file}")
    cfg.attributes["configure_logger"] = False
    return cfg


def _tables(db_file: Path) -> set[str]:
    engine = sa.create_engine(f"sqlite:///{db_file}")
    try:
        return set(sa.inspect(engine).get_table_names())
    finally:
        engine.dispose()


def test_upgrade_and_downgrade(tmp_path):
    db_file = tmp_path / "mig.db"
    cfg = _config(db_file)

    command.upgrade(cfg, "head")
    assert _tables(db_file) >= EXPECTED

    command.downgrade(cfg, "base")
    assert not (EXPECTED & _tables(db_file))
