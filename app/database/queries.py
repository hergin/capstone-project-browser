import sqlite3
from typing import Optional
from app.database.db import get_connection


# ── Repos ─────────────────────────────────────────────────────────────────────

def get_all_repos() -> list[sqlite3.Row]:
    conn = get_connection()
    return conn.execute("SELECT * FROM repos ORDER BY name").fetchall()


def get_repo_by_id(repo_id: int) -> Optional[sqlite3.Row]:
    conn = get_connection()
    return conn.execute("SELECT * FROM repos WHERE id = ?", (repo_id,)).fetchone()


def add_repo(github_url: str, name: str = "") -> int:
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO repos (github_url, name) VALUES (?, ?)",
        (github_url.strip(), name.strip()),
    )
    conn.commit()
    return cur.lastrowid


def update_repo_sync(repo_id: int, name: str, local_path: str,
                     last_synced_at: str, sync_status: str):
    conn = get_connection()
    conn.execute(
        """UPDATE repos
           SET name = ?, local_path = ?, last_synced_at = ?, sync_status = ?
           WHERE id = ?""",
        (name, local_path, last_synced_at, sync_status, repo_id),
    )
    conn.commit()


def update_repo_status(repo_id: int, sync_status: str):
    conn = get_connection()
    conn.execute(
        "UPDATE repos SET sync_status = ? WHERE id = ?",
        (sync_status, repo_id),
    )
    conn.commit()


def delete_repo(repo_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM repos WHERE id = ?", (repo_id,))
    conn.commit()


# ── Team members ──────────────────────────────────────────────────────────────

def get_team_members(repo_id: int) -> list[sqlite3.Row]:
    conn = get_connection()
    return conn.execute(
        "SELECT * FROM team_members WHERE repo_id = ? ORDER BY role, name",
        (repo_id,),
    ).fetchall()


def replace_team_members(repo_id: int, members: list[dict]):
    conn = get_connection()
    conn.execute("DELETE FROM team_members WHERE repo_id = ?", (repo_id,))
    conn.executemany(
        "INSERT INTO team_members (repo_id, name, role) VALUES (?, ?, ?)",
        [(repo_id, m["name"], m.get("role", "student")) for m in members],
    )
    conn.commit()


# ── Clients ───────────────────────────────────────────────────────────────────

def get_client(repo_id: int) -> Optional[sqlite3.Row]:
    conn = get_connection()
    return conn.execute(
        "SELECT * FROM clients WHERE repo_id = ?", (repo_id,)
    ).fetchone()


def replace_client(repo_id: int, company: str, contact: str):
    conn = get_connection()
    conn.execute("DELETE FROM clients WHERE repo_id = ?", (repo_id,))
    conn.execute(
        "INSERT INTO clients (repo_id, company, contact) VALUES (?, ?, ?)",
        (repo_id, company, contact),
    )
    conn.commit()


# ── Tech stack ────────────────────────────────────────────────────────────────

def get_tech_stack(repo_id: int) -> list[sqlite3.Row]:
    conn = get_connection()
    return conn.execute(
        "SELECT * FROM tech_stack WHERE repo_id = ? ORDER BY category, item",
        (repo_id,),
    ).fetchall()


def replace_tech_stack(repo_id: int, items: list[dict]):
    conn = get_connection()
    conn.execute("DELETE FROM tech_stack WHERE repo_id = ?", (repo_id,))
    conn.executemany(
        "INSERT INTO tech_stack (repo_id, category, item) VALUES (?, ?, ?)",
        [(repo_id, i.get("category", ""), i["item"]) for i in items],
    )
    conn.commit()


# ── Requirements ──────────────────────────────────────────────────────────────

def get_requirements(repo_id: int) -> list[sqlite3.Row]:
    conn = get_connection()
    return conn.execute(
        "SELECT * FROM requirements WHERE repo_id = ? ORDER BY req_type, code",
        (repo_id,),
    ).fetchall()


def replace_requirements(repo_id: int, reqs: list[dict]):
    conn = get_connection()
    conn.execute("DELETE FROM requirements WHERE repo_id = ?", (repo_id,))
    conn.executemany(
        """INSERT INTO requirements (repo_id, req_type, code, text, priority)
           VALUES (?, ?, ?, ?, ?)""",
        [(repo_id, r["req_type"], r.get("code", ""), r["text"], r.get("priority", "")) for r in reqs],
    )
    conn.commit()


# ── Meetings ──────────────────────────────────────────────────────────────────

def get_meetings(repo_id: int, meeting_type: Optional[str] = None) -> list[sqlite3.Row]:
    conn = get_connection()
    if meeting_type:
        return conn.execute(
            "SELECT * FROM meetings WHERE repo_id = ? AND meeting_type = ? ORDER BY meeting_date DESC",
            (repo_id, meeting_type),
        ).fetchall()
    return conn.execute(
        "SELECT * FROM meetings WHERE repo_id = ? ORDER BY meeting_type, meeting_date DESC",
        (repo_id,),
    ).fetchall()


def replace_meetings(repo_id: int, meetings: list[dict]):
    conn = get_connection()
    conn.execute("DELETE FROM meetings WHERE repo_id = ?", (repo_id,))
    conn.executemany(
        """INSERT INTO meetings (repo_id, meeting_type, meeting_date, filename, topics, attendees)
           VALUES (?, ?, ?, ?, ?, ?)""",
        [(repo_id, m["meeting_type"], m.get("meeting_date", ""),
          m["filename"], m.get("topics", ""), m.get("attendees", "")) for m in meetings],
    )
    conn.commit()


# ── Doc cache ─────────────────────────────────────────────────────────────────

def get_doc(repo_id: int, doc_type: str) -> Optional[str]:
    conn = get_connection()
    row = conn.execute(
        "SELECT content FROM doc_cache WHERE repo_id = ? AND doc_type = ?",
        (repo_id, doc_type),
    ).fetchone()
    return row["content"] if row else None


def replace_docs(repo_id: int, docs: dict[str, str]):
    conn = get_connection()
    conn.execute("DELETE FROM doc_cache WHERE repo_id = ?", (repo_id,))
    conn.executemany(
        "INSERT INTO doc_cache (repo_id, doc_type, content) VALUES (?, ?, ?)",
        [(repo_id, doc_type, content) for doc_type, content in docs.items()],
    )
    conn.commit()
