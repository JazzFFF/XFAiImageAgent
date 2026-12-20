"""Monotonic schema migration."""

from __future__ import annotations

from pathlib import Path

from app.db.connection import connect, execute

SCHEMA_FILE = Path(__file__).with_name("schema.sql")
TARGET_VERSION = 1


def migrate() -> int:
    conn = connect()
    try:
        execute(
            conn,
            "CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL PRIMARY KEY)",
        )
        row = execute(conn, "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1").fetchone()
        current = int(row["version"]) if row else 0
        if current < TARGET_VERSION:
            sql = SCHEMA_FILE.read_text(encoding="utf-8")
            conn.executescript(sql)
            if current == 0:
                execute(conn, "INSERT INTO schema_version (version) VALUES (?)", (TARGET_VERSION,))
            else:
                execute(conn, "UPDATE schema_version SET version = ?", (TARGET_VERSION,))
            conn.commit()
            return TARGET_VERSION
        conn.commit()
        return current
    finally:
        conn.close()
