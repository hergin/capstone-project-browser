import sqlite3
from app.config import DB_PATH

_conn = None


def get_connection() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA foreign_keys = ON")
    return _conn


def create_schema():
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS repos (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL DEFAULT '',
            github_url      TEXT NOT NULL UNIQUE,
            local_path      TEXT,
            last_synced_at  TEXT,
            sync_status     TEXT DEFAULT 'never'
        );

        CREATE TABLE IF NOT EXISTS team_members (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            repo_id INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
            name    TEXT NOT NULL,
            role    TEXT DEFAULT 'student'
        );

        CREATE TABLE IF NOT EXISTS clients (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            repo_id     INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
            company     TEXT,
            contact     TEXT
        );

        CREATE TABLE IF NOT EXISTS tech_stack (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            repo_id  INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
            category TEXT,
            item     TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS requirements (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            repo_id  INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
            req_type TEXT NOT NULL,
            code     TEXT,
            text     TEXT NOT NULL,
            priority TEXT
        );

        CREATE TABLE IF NOT EXISTS meetings (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            repo_id       INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
            meeting_type  TEXT NOT NULL,
            meeting_date  TEXT,
            filename      TEXT NOT NULL,
            topics        TEXT,
            attendees     TEXT
        );

        CREATE TABLE IF NOT EXISTS doc_cache (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            repo_id   INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
            doc_type  TEXT NOT NULL,
            content   TEXT NOT NULL
        );
    """)
    conn.commit()
