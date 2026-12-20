"""SQLite connection helpers — parameterized only (Pl-DB-Sec)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.fs.paths import ensure_data_layout, get_db_path


def connect() -> sqlite3.Connection:
    ensure_data_layout()
    path = get_db_path()
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def execute(conn: sqlite3.Connection, sql: str, params: tuple | list = ()) -> sqlite3.Cursor:
    """Run parameterized SQL only — never f-string table/column names from user input."""
    return conn.execute(sql, params)
