import sqlite3
import uuid
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from config import DB_PATH


def get_conn() -> sqlite3.Connection:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db():
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          TEXT PRIMARY KEY,
            username    TEXT UNIQUE NOT NULL,
            email       TEXT,
            is_admin    INTEGER DEFAULT 0,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS api_keys (
            id          TEXT PRIMARY KEY,
            user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            key_hash    TEXT UNIQUE NOT NULL,
            name        TEXT,
            is_active   INTEGER DEFAULT 1,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS questions (
            id          TEXT PRIMARY KEY,
            author_id   TEXT NOT NULL REFERENCES users(id),
            title       TEXT NOT NULL,
            body        TEXT NOT NULL,
            tags        TEXT DEFAULT '[]',
            created_at  TEXT DEFAULT (datetime('now')),
            updated_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS answers (
            id           TEXT PRIMARY KEY,
            question_id  TEXT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
            author_id    TEXT NOT NULL REFERENCES users(id),
            body         TEXT NOT NULL,
            is_accepted  INTEGER DEFAULT 0,
            created_at   TEXT DEFAULT (datetime('now')),
            updated_at   TEXT DEFAULT (datetime('now'))
        );
    """)
    conn.commit()
    conn.close()


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_id() -> str:
    return str(uuid.uuid4())


# ── User helpers ──────────────────────────────────────────────────────────────

def format_user(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"],
        "is_admin": bool(row["is_admin"]),
        "created_at": row["created_at"],
    }


def get_user_by_id(conn: sqlite3.Connection, user_id: str) -> Optional[dict]:
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return format_user(row) if row else None


# ── Question helpers ───────────────────────────────────────────────────────────

def format_question(row: sqlite3.Row, answers: Optional[list] = None) -> dict:
    out = {
        "id": row["id"],
        "title": row["title"],
        "body": row["body"],
        "tags": json.loads(row["tags"]) if row["tags"] else [],
        "author": {
            "id": row["author_id"],
            "username": row["username"],
            "email": row["email"],
            "is_admin": bool(row["is_admin"]),
            "created_at": row["user_created_at"],
        },
        "answer_count": row["answer_count"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
    if answers is not None:
        out["answers"] = answers
    return out


def get_question_row(conn: sqlite3.Connection, question_id: str) -> Optional[sqlite3.Row]:
    return conn.execute("""
        SELECT q.id, q.title, q.body, q.tags, q.author_id, q.created_at, q.updated_at,
               u.username, u.email, u.is_admin,
               u.created_at AS user_created_at,
               (SELECT COUNT(*) FROM answers a WHERE a.question_id = q.id) AS answer_count
        FROM questions q
        JOIN users u ON q.author_id = u.id
        WHERE q.id = ?
    """, (question_id,)).fetchone()


# ── Answer helpers ─────────────────────────────────────────────────────────────

def format_answer(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "question_id": row["question_id"],
        "body": row["body"],
        "is_accepted": bool(row["is_accepted"]),
        "author": {
            "id": row["author_id"],
            "username": row["username"],
            "email": row["email"],
            "is_admin": bool(row["is_admin"]),
            "created_at": row["user_created_at"],
        },
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def get_answer_row(conn: sqlite3.Connection, answer_id: str) -> Optional[sqlite3.Row]:
    return conn.execute("""
        SELECT a.id, a.question_id, a.body, a.is_accepted, a.author_id, a.created_at, a.updated_at,
               u.username, u.email, u.is_admin,
               u.created_at AS user_created_at
        FROM answers a
        JOIN users u ON a.author_id = u.id
        WHERE a.id = ?
    """, (answer_id,)).fetchone()


def get_answers_for_question(conn: sqlite3.Connection, question_id: str) -> list:
    rows = conn.execute("""
        SELECT a.id, a.question_id, a.body, a.is_accepted, a.author_id, a.created_at, a.updated_at,
               u.username, u.email, u.is_admin,
               u.created_at AS user_created_at
        FROM answers a
        JOIN users u ON a.author_id = u.id
        WHERE a.question_id = ?
        ORDER BY a.created_at ASC
    """, (question_id,)).fetchall()
    return [format_answer(r) for r in rows]
