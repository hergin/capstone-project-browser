import re
import threading
from datetime import datetime, timezone
from pathlib import Path

import git

from app.config import REPOS_DIR
from app.database import queries
from app.services.parser_service import parse_repo


def _slug_from_url(url: str) -> str:
    """Derive a filesystem-safe folder name from a GitHub URL."""
    name = url.rstrip("/").split("/")[-1]
    name = re.sub(r"\.git$", "", name, flags=re.IGNORECASE)
    name = re.sub(r"[^\w\-]", "_", name)
    return name


def clone_or_pull(repo_id: int, github_url: str,
                  on_progress=None, on_done=None):
    """
    Clone or pull a repo in a background thread.
    on_progress(msg: str)  — called with status text (runs on worker thread)
    on_done(success: bool, msg: str) — called when finished (runs on worker thread)
    """
    def _run():
        slug = _slug_from_url(github_url)
        local_path = REPOS_DIR / slug

        try:
            if local_path.exists():
                if on_progress:
                    on_progress(f"Pulling {slug}…")
                repo = git.Repo(str(local_path))
                repo.remotes.origin.pull()
            else:
                if on_progress:
                    on_progress(f"Cloning {slug}…")
                git.Repo.clone_from(github_url, str(local_path))

            if on_progress:
                on_progress(f"Parsing {slug}…")

            data = parse_repo(local_path)
            _save_to_db(repo_id, local_path, data)

            if on_done:
                on_done(True, "Sync complete")

        except git.GitCommandError as e:
            msg = f"Git error: {e.stderr.strip() if e.stderr else str(e)}"
            queries.update_repo_status(repo_id, "error")
            if on_done:
                on_done(False, msg)
        except Exception as e:
            queries.update_repo_status(repo_id, "error")
            if on_done:
                on_done(False, f"Error: {e}")

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    return t


def _save_to_db(repo_id: int, local_path: Path, data: dict):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Only use the parsed name if the user hasn't set a custom display name
    existing = queries.get_repo_by_id(repo_id)
    existing_name = existing["name"].strip() if existing and existing["name"] else ""
    resolved_name = existing_name or data.get("name") or local_path.name

    queries.update_repo_sync(
        repo_id=repo_id,
        name=resolved_name,
        local_path=str(local_path),
        last_synced_at=now,
        sync_status="ok",
    )

    if data.get("team_members"):
        queries.replace_team_members(repo_id, data["team_members"])

    if data.get("client"):
        c = data["client"]
        queries.replace_client(repo_id, c.get("company", ""), c.get("contact", ""))

    if data.get("tech_stack"):
        queries.replace_tech_stack(repo_id, data["tech_stack"])

    if data.get("requirements"):
        queries.replace_requirements(repo_id, data["requirements"])

    if data.get("meetings"):
        queries.replace_meetings(repo_id, data["meetings"])

    if data.get("docs"):
        queries.replace_docs(repo_id, data["docs"])
