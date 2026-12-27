"""Analysis history storage (SQLite local default, PostgreSQL-ready)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "analyst_mj.db"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                sheet_name TEXT,
                domain TEXT NOT NULL,
                confidence REAL NOT NULL,
                row_count INTEGER NOT NULL,
                col_count INTEGER NOT NULL,
                summary TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_history(
    analysis_id: str,
    filename: str,
    sheet_name: str,
    domain: str,
    confidence: float,
    row_count: int,
    col_count: int,
    kpis: list[dict[str, Any]],
) -> None:
    init_db()
    summary = json.dumps(kpis[:4])
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO analyses
            (id, filename, sheet_name, domain, confidence, row_count, col_count, summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (analysis_id, filename, sheet_name, domain, confidence, row_count, col_count, summary, created_at),
        )
        conn.commit()


def list_history(limit: int = 12) -> list[dict[str, Any]]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, filename, sheet_name, domain, confidence, row_count, col_count, summary, created_at
            FROM analyses
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            item["summary"] = json.loads(item["summary"]) if item["summary"] else []
        except Exception:
            item["summary"] = []
        result.append(item)
    return result


def delete_history(analysis_id: str) -> None:
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
        conn.commit()
