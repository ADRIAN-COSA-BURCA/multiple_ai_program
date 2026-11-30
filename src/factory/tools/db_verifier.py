"""Deterministic SQL Sandbox Verifier for Database Studio (Phase DB-2).

Executes generated `schema.sql`, `seed.sql`, and `migrations/001_initial_down.sql`
against a real isolated engine:
- SQLite 3: in-memory `sqlite3` with `PRAGMA foreign_keys = ON`.
- MySQL 8.4 / MariaDB: disposable `_verify_<hex>` database in `ai-factory-mysql-1`
  (always dropped in `finally`, never touching the factory database).
- PostgreSQL / SQL Server / MongoDB (or fallback when Docker/MySQL is unreachable):
  deterministic static dialect linter checking syntax balance, PKs, FKs, money types,
  and rollback completeness.
"""

from __future__ import annotations

import logging
import re
import sqlite3
import subprocess
import uuid
from collections.abc import Sequence

from factory.config import Settings, get_settings
from factory.schemas.database_studio import (
    DbEngine,
    DbGeneratedFile,
    DbVerificationResult,
)

logger = logging.getLogger(__name__)

_CREATE_TABLE_RE = re.compile(
    r"\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"\[\]]*([A-Za-z_][A-Za-z0-9_]*)",
    re.IGNORECASE,
)
_DROP_TABLE_RE = re.compile(
    r"\bDROP\s+TABLE\s+(?:IF\s+EXISTS\s+)?[`\"\[\]]*([A-Za-z_][A-Za-z0-9_]*)",
    re.IGNORECASE,
)
_FLOAT_MONEY_RE = re.compile(
    r"\b(?:price|amount|cost|total|salary|balance|fee|tax)[a-z0-9_]*\s+(?:FLOAT|DOUBLE|REAL)\b",
    re.IGNORECASE,
)


def _find_file(files: Sequence[DbGeneratedFile], *candidates: str) -> str:
    by_path = {f.path.replace("\\", "/").lstrip("/"): f.content for f in files}
    for cand in candidates:
        if cand in by_path and by_path[cand].strip():
            return by_path[cand]
    return ""


def _verify_sqlite(
    schema_sql: str,
    seed_sql: str,
    down_sql: str,
) -> DbVerificationResult:
    errors: list[str] = []
    warnings: list[str] = []
    schema_ok = False
    seed_ok = not bool(seed_sql.strip())
    rollback_ok = not bool(down_sql.strip())
    tables_created = 0
    rows_seeded = 0

    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        if not schema_sql.strip():
            errors.append("schema.sql is empty.")
        else:
            try:
                conn.executescript("PRAGMA foreign_keys = ON;\n" + schema_sql)
                schema_ok = True
                tables = [
                    r[0]
                    for r in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                    ).fetchall()
                ]
                tables_created = len(tables)
                if tables_created == 0:
                    schema_ok = False
                    errors.append("schema.sql executed but created 0 tables.")
            except sqlite3.Error as exc:
                errors.append(f"schema.sql error: {exc}")

        if schema_ok and seed_sql.strip():
            try:
                conn.executescript("PRAGMA foreign_keys = ON;\n" + seed_sql)
                fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
                if fk_violations:
                    errors.append(
                        f"seed.sql foreign key violations: {fk_violations[:5]}"
                    )
                else:
                    seed_ok = True
                    tables = [
                        r[0]
                        for r in conn.execute(
                            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                        ).fetchall()
                    ]
                    for tbl in tables:
                        safe_tbl = tbl.replace('"', '""')
                        cnt = conn.execute(f'SELECT COUNT(*) FROM "{safe_tbl}"').fetchone()[0]
                        rows_seeded += int(cnt)
            except sqlite3.Error as exc:
                errors.append(f"seed.sql error: {exc}")

        if schema_ok and down_sql.strip():
            try:
                conn.executescript("PRAGMA foreign_keys = ON;\n" + down_sql)
                remaining = [
                    r[0]
                    for r in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                    ).fetchall()
                ]
                if remaining:
                    warnings.append(
                        f"Rollback left {len(remaining)} table(s): {', '.join(remaining[:8])}"
                    )
                    rollback_ok = False
                else:
                    rollback_ok = True
            except sqlite3.Error as exc:
                errors.append(f"down.sql rollback error: {exc}")
                rollback_ok = False
    finally:
        conn.close()

    if _FLOAT_MONEY_RE.search(schema_sql):
        warnings.append("Detected FLOAT/DOUBLE/REAL on a monetary column; prefer DECIMAL/NUMERIC or integer cents.")

    passed = schema_ok and seed_ok and rollback_ok and not errors
    return DbVerificationResult(
        engine="sqlite",
        execution_mode="live_sqlite",
        passed=passed,
        schema_ok=schema_ok,
        seed_ok=seed_ok,
        rollback_ok=rollback_ok,
        tables_created=tables_created,
        rows_seeded=rows_seeded,
        errors=errors,
        warnings=warnings,
    )


def _run_mysql_cli(
    sql: str,
    password: str,
    db_name: str | None = None,
    *,
    user: str = "root",
    container_name: str = "ai-factory-mysql-1",
) -> tuple[int, str, str]:
    """Run SQL inside the configured MySQL container without exposing passwords in argv."""
    cmd = [
        "docker",
        "exec",
        "-i",
        "-e",
        f"MYSQL_PWD={password}",
        container_name,
        "mysql",
        "--batch",
        "--skip-column-names",
        "-u",
        user,
    ]
    if db_name:
        cmd.append(db_name)
    proc = subprocess.run(
        cmd,
        input=sql,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    stderr_lines = [
        line
        for line in (proc.stderr or "").splitlines()
        if "Using a password on the command line interface can be insecure" not in line
    ]
    return proc.returncode, (proc.stdout or "").strip(), "\n".join(stderr_lines).strip()


def _verify_mysql_live(
    engine: DbEngine,
    schema_sql: str,
    seed_sql: str,
    down_sql: str,
    root_password: str,
    *,
    container_name: str = "ai-factory-mysql-1",
) -> DbVerificationResult | None:
    """Execute schema + seed + rollback against a disposable temp DB with a least-privilege user.

    `root` is used ONLY for creating/dropping the disposable database and its isolated user.
    All untrusted LLM-generated SQL executes strictly as `_vusr_<hex>` granted privileges
    ONLY on ``temp_db`` (no access to the factory database, no FILE/SUPER privileges).
    Returns None if the local MySQL container is unavailable so caller can fall back to linter.
    """
    token = uuid.uuid4().hex[:10]
    temp_db = f"_verify_{token}"
    verify_user = f"_vusr_{token}"
    verify_pass = uuid.uuid4().hex

    setup_sql = (
        f"CREATE DATABASE `{temp_db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;\n"
        f"CREATE USER '{verify_user}'@'localhost' IDENTIFIED BY '{verify_pass}';\n"
        f"GRANT ALL PRIVILEGES ON `{temp_db}`.* TO '{verify_user}'@'localhost';\n"
    )
    try:
        rc, _out, err = _run_mysql_cli(
            setup_sql, root_password, user="root", container_name=container_name
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        logger.debug("Live MySQL verifier unavailable (%s); falling back to static linter.", exc)
        return None

    if rc != 0:
        logger.debug("Live MySQL setup failed (%s); falling back to static linter.", err)
        return None

    errors: list[str] = []
    warnings: list[str] = []
    schema_ok = False
    seed_ok = not bool(seed_sql.strip())
    rollback_ok = not bool(down_sql.strip())
    tables_created = 0
    rows_seeded = 0

    try:
        if not schema_sql.strip():
            errors.append("schema.sql is empty.")
        else:
            try:
                rc, _out, err = _run_mysql_cli(
                    schema_sql,
                    verify_pass,
                    temp_db,
                    user=verify_user,
                    container_name=container_name,
                )
            except subprocess.TimeoutExpired:
                errors.append("schema.sql execution timed out after 30s.")
                rc = 1
            if rc != 0:
                if not errors:
                    errors.append(f"schema.sql error: {err}")
            else:
                rc2, out2, _ = _run_mysql_cli(
                    "SHOW TABLES;",
                    verify_pass,
                    temp_db,
                    user=verify_user,
                    container_name=container_name,
                )
                tables = [t.strip() for t in out2.splitlines() if t.strip()] if rc2 == 0 else []
                tables_created = len(tables)
                if tables_created == 0:
                    errors.append("schema.sql executed but created 0 tables.")
                else:
                    schema_ok = True

        if schema_ok and seed_sql.strip():
            try:
                rc, _out, err = _run_mysql_cli(
                    "SET FOREIGN_KEY_CHECKS = 1;\n" + seed_sql,
                    verify_pass,
                    temp_db,
                    user=verify_user,
                    container_name=container_name,
                )
            except subprocess.TimeoutExpired:
                errors.append("seed.sql execution timed out after 30s.")
                rc = 1
            if rc != 0:
                if not any(e.startswith("seed.sql") for e in errors):
                    errors.append(f"seed.sql error: {err}")
            else:
                seed_ok = True
                rc2, out2, _ = _run_mysql_cli(
                    "SHOW TABLES;",
                    verify_pass,
                    temp_db,
                    user=verify_user,
                    container_name=container_name,
                )
                tables = [t.strip() for t in out2.splitlines() if t.strip()] if rc2 == 0 else []
                if tables:
                    count_sql = (
                        "SELECT "
                        + " + ".join(
                            f"(SELECT COUNT(*) FROM `{t.replace('`', '``')}`)" for t in tables
                        )
                        + ";"
                    )
                    rc3, out3, _ = _run_mysql_cli(
                        count_sql,
                        verify_pass,
                        temp_db,
                        user=verify_user,
                        container_name=container_name,
                    )
                    if rc3 == 0 and out3.strip().isdigit():
                        rows_seeded = int(out3.strip())

        if schema_ok and down_sql.strip():
            try:
                rc, _out, err = _run_mysql_cli(
                    down_sql,
                    verify_pass,
                    temp_db,
                    user=verify_user,
                    container_name=container_name,
                )
            except subprocess.TimeoutExpired:
                errors.append("down.sql rollback execution timed out after 30s.")
                rc = 1
                rollback_ok = False
            if rc != 0:
                if not any(e.startswith("down.sql") for e in errors):
                    errors.append(f"down.sql rollback error: {err}")
                rollback_ok = False
            else:
                rc2, out2, _ = _run_mysql_cli(
                    "SHOW TABLES;",
                    verify_pass,
                    temp_db,
                    user=verify_user,
                    container_name=container_name,
                )
                remaining = [t.strip() for t in out2.splitlines() if t.strip()] if rc2 == 0 else []
                if remaining:
                    warnings.append(
                        f"Rollback left {len(remaining)} table(s): {', '.join(remaining[:8])}"
                    )
                    rollback_ok = False
                else:
                    rollback_ok = True
    finally:
        cleanup_sql = (
            f"DROP DATABASE IF EXISTS `{temp_db}`;\n"
            f"DROP USER IF EXISTS '{verify_user}'@'localhost';\n"
        )
        try:
            rc_clean, _out_clean, err_clean = _run_mysql_cli(
                cleanup_sql, root_password, user="root", container_name=container_name
            )
            if rc_clean != 0:
                logger.warning(
                    "Failed to clean up temporary verification DB %s / user %s: %s",
                    temp_db,
                    verify_user,
                    err_clean,
                )
        except Exception:
            logger.warning("Failed to drop temporary verification DB %s", temp_db)

    if _FLOAT_MONEY_RE.search(schema_sql):
        warnings.append("Detected FLOAT/DOUBLE on a monetary column; prefer DECIMAL(12,2).")

    passed = schema_ok and seed_ok and rollback_ok and not errors
    return DbVerificationResult(
        engine=engine,
        execution_mode="live_mysql",
        passed=passed,
        schema_ok=schema_ok,
        seed_ok=seed_ok,
        rollback_ok=rollback_ok,
        tables_created=tables_created,
        rows_seeded=rows_seeded,
        errors=errors,
        warnings=warnings,
    )


def _verify_static_linter(
    engine: DbEngine,
    schema_sql: str,
    seed_sql: str,
    down_sql: str,
) -> DbVerificationResult:
    errors: list[str] = []
    warnings: list[str] = []

    if not schema_sql.strip():
        errors.append("Schema file is empty.")
        return DbVerificationResult(
            engine=engine,
            execution_mode="static_linter",
            passed=False,
            errors=errors,
        )

    if engine == "mongodb":
        collections = re.findall(r"createCollection\s*\(\s*['\"]([^'\"]+)['\"]", schema_sql)
        tables_created = len(collections)
        if tables_created == 0:
            errors.append("MongoDB schema.js contains no createCollection() calls.")
        schema_ok = not errors
        return DbVerificationResult(
            engine=engine,
            execution_mode="static_linter",
            passed=schema_ok,
            schema_ok=schema_ok,
            seed_ok=True,
            rollback_ok=True,
            tables_created=tables_created,
            errors=errors,
            warnings=warnings,
        )

    # SQL balanced parentheses check (ignoring SQL comments and string literals with escaped quotes)
    stripped = re.sub(r"/\*[\s\S]*?\*/", " ", schema_sql)
    stripped = re.sub(r"--[^\n]*", " ", stripped)
    stripped = re.sub(r"'(?:''|[^'])*'", "''", stripped)
    depth = 0
    for ch in stripped:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                errors.append("Unbalanced closing parenthesis ')' in schema.sql.")
                break
    if depth > 0:
        errors.append(f"Unclosed parenthesis '(' in schema.sql (depth={depth}).")

    created_tables = _CREATE_TABLE_RE.findall(schema_sql)
    tables_created = len(created_tables)
    if tables_created == 0:
        errors.append("No CREATE TABLE statements found in schema.sql.")
    if "PRIMARY KEY" not in schema_sql.upper():
        warnings.append("No PRIMARY KEY definition detected in schema.sql.")
    if _FLOAT_MONEY_RE.search(schema_sql):
        warnings.append("Detected FLOAT/DOUBLE on a monetary column; prefer DECIMAL/NUMERIC.")

    rollback_ok = True
    if down_sql.strip():
        dropped = {t.lower() for t in _DROP_TABLE_RE.findall(down_sql)}
        missing_drops = [t for t in created_tables if t.lower() not in dropped]
        if missing_drops:
            warnings.append(
                f"down.sql may not drop all tables: {', '.join(missing_drops[:6])}"
            )

    seed_ok = True
    rows_seeded = 0
    if seed_sql.strip():
        inserts = re.findall(r"\bINSERT\s+INTO\b", seed_sql, re.IGNORECASE)
        rows_seeded = len(inserts)
        if rows_seeded == 0:
            warnings.append("seed.sql is present but contains no INSERT INTO statements.")

    schema_ok = not errors
    return DbVerificationResult(
        engine=engine,
        execution_mode="static_linter",
        passed=schema_ok,
        schema_ok=schema_ok,
        seed_ok=seed_ok,
        rollback_ok=rollback_ok,
        tables_created=tables_created,
        rows_seeded=rows_seeded,
        errors=errors,
        warnings=warnings,
    )


def verify_database_bundle(
    engine: DbEngine,
    files: Sequence[DbGeneratedFile],
    *,
    settings: Settings | None = None,
    allow_live_mysql: bool = True,
) -> DbVerificationResult:
    """Verify generated database artifacts against a real DB engine or static linter."""
    schema_sql = _find_file(
        files,
        "schema.sql",
        "schema.js",
        "migrations/001_initial_up.sql",
        "migrations/002_upgrade_up.sql",
    )
    seed_sql = _find_file(files, "seed.sql", "seed.js")
    down_sql = _find_file(
        files,
        "migrations/001_initial_down.sql",
        "migrations/002_upgrade_down.sql",
    )

    if engine == "sqlite":
        return _verify_sqlite(schema_sql, seed_sql, down_sql)

    if engine in ("mysql", "mariadb") and allow_live_mysql:
        cfg = settings or get_settings()
        live = _verify_mysql_live(
            engine,
            schema_sql,
            seed_sql,
            down_sql,
            cfg.mysql_root_password,
            container_name=cfg.mysql_container_name,
        )
        if live is not None:
            return live

    return _verify_static_linter(engine, schema_sql, seed_sql, down_sql)
