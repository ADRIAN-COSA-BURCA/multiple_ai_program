"""Run all Alembic migrations against SQLite and check tables and columns."""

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


def _inspect(db_file: Path) -> tuple[set[str], set[str]]:
    engine = sa.create_engine(f"sqlite:///{db_file}")
    try:
        insp = sa.inspect(engine)
        tables = set(insp.get_table_names())
        run_cols = {c["name"] for c in insp.get_columns("runs")} if "runs" in tables else set()
        return tables, run_cols
    finally:
        engine.dispose()


def test_upgrade_and_downgrade(tmp_path):
    db_file = tmp_path / "mig.db"
    cfg = _config(db_file)

    command.upgrade(cfg, "head")
    tables, run_cols = _inspect(db_file)
    assert tables >= EXPECTED
    assert {"prompt_tokens", "completion_tokens", "estimated_cost_usd", "source_path"} <= run_cols

    command.downgrade(cfg, "base")
    tables_after, _ = _inspect(db_file)
    assert not (EXPECTED & tables_after)
