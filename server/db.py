"""SQLite persistence layer for tasks and login sessions."""

import json
import sqlite3
import threading
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent.parent / "data" / "yuketang.db"

_lock = threading.Lock()


def _get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Create tables if they don't exist."""
    conn = _get_conn()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                course_url TEXT NOT NULL,
                cookie TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued',
                progress_json TEXT DEFAULT '{}',
                error_message TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );

            CREATE TABLE IF NOT EXISTS login_sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                domain TEXT NOT NULL,
                cookie TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );
        """)
        conn.commit()
    finally:
        conn.close()


# ── Users ──

def ensure_user(user_id: str):
    with _lock:
        conn = _get_conn()
        try:
            conn.execute(
                "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
                (user_id,),
            )
            conn.commit()
        finally:
            conn.close()


# ── Tasks ──

def save_task(task_id: str, user_id: str, course_url: str, cookie: str,
              status: str, progress_json: str = "{}", error_message: str | None = None,
              created_at: str = ""):
    ensure_user(user_id)
    with _lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT INTO tasks (id, user_id, course_url, cookie, status, progress_json, error_message, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET
                     status=excluded.status,
                     progress_json=excluded.progress_json,
                     error_message=excluded.error_message""",
                (task_id, user_id, course_url, cookie, status, progress_json, error_message, created_at),
            )
            conn.commit()
        finally:
            conn.close()


def update_task_status(task_id: str, status: str, progress_json: str = "{}",
                       error_message: str | None = None):
    with _lock:
        conn = _get_conn()
        try:
            conn.execute(
                "UPDATE tasks SET status=?, progress_json=?, error_message=? WHERE id=?",
                (status, progress_json, error_message, task_id),
            )
            conn.commit()
        finally:
            conn.close()


def delete_task(task_id: str):
    with _lock:
        conn = _get_conn()
        try:
            conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
            conn.commit()
        finally:
            conn.close()


def load_tasks_by_user(user_id: str) -> list[dict]:
    conn = _get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM tasks WHERE user_id=? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def load_tasks_for_recovery() -> list[dict]:
    """Load all tasks that were running/queued before shutdown."""
    conn = _get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM tasks WHERE status IN ('running', 'queued') ORDER BY created_at ASC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ── Login Sessions ──

def save_login_session(session_id: str, user_id: str, domain: str,
                       cookie: str | None = None, created_at: str = ""):
    ensure_user(user_id)
    with _lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT INTO login_sessions (session_id, user_id, domain, cookie, created_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(session_id) DO UPDATE SET cookie=excluded.cookie""",
                (session_id, user_id, domain, cookie, created_at),
            )
            conn.commit()
        finally:
            conn.close()


def update_login_cookie(session_id: str, cookie: str):
    with _lock:
        conn = _get_conn()
        try:
            conn.execute(
                "UPDATE login_sessions SET cookie=? WHERE session_id=?",
                (cookie, session_id),
            )
            conn.commit()
        finally:
            conn.close()


def get_latest_cookie_for_user(user_id: str, domain: str) -> str | None:
    """Get the most recent confirmed cookie for a user+domain combo."""
    conn = _get_conn()
    try:
        row = conn.execute(
            """SELECT cookie FROM login_sessions
               WHERE user_id=? AND domain=? AND cookie IS NOT NULL
               ORDER BY created_at DESC LIMIT 1""",
            (user_id, domain),
        ).fetchone()
        return row["cookie"] if row else None
    finally:
        conn.close()
