import threading
import customtkinter as ctk

from app.database import queries
from app.services import sync_service
from app.ui.sidebar import Sidebar
from app.ui.tabs.overview_tab import OverviewTab
from app.ui.tabs.design_tab import DesignTab
from app.ui.tabs.meetings_tab import MeetingsTab
from app.ui.tabs.docs_tab import DocsTab
from app import config


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title(config.WINDOW_TITLE)
        self.geometry(config.WINDOW_SIZE)
        self.minsize(900, 600)

        self._selected_repo_id = None
        self._build_layout()
        self._load_repo_list()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Top bar
        top = ctk.CTkFrame(self, height=48, corner_radius=0)
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            top, text="Capstone Project Browser",
            font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, padx=16, pady=10, sticky="w")

        self._sync_all_btn = ctk.CTkButton(
            top, text="Sync All", width=100,
            command=self._sync_all
        )
        self._sync_all_btn.grid(row=0, column=1, padx=12, pady=8, sticky="e")

        self._status_label = ctk.CTkLabel(top, text="", text_color="gray")
        self._status_label.grid(row=0, column=2, padx=12, pady=8, sticky="e")

        # Sidebar
        self.sidebar = Sidebar(
            self,
            on_select=self._on_repo_selected,
            on_add=self._on_add_repo,
            on_remove=self._on_remove_repo,
            on_sync=self._on_sync_repo,
        )
        self.sidebar.grid(row=1, column=0, sticky="nsew", padx=(8, 0), pady=8)

        # Content area with tabs
        self._content_frame = ctk.CTkFrame(self)
        self._content_frame.grid(row=1, column=1, sticky="nsew", padx=8, pady=8)
        self._content_frame.grid_rowconfigure(0, weight=1)
        self._content_frame.grid_columnconfigure(0, weight=1)

        self._placeholder = ctk.CTkLabel(
            self._content_frame,
            text="Select a project from the sidebar\nor add a new repository to get started.",
            font=ctk.CTkFont(size=14),
            text_color="gray",
        )
        self._placeholder.grid(row=0, column=0)

        self._tabview = None

    def _build_tabview(self, repo_id: int):
        if self._tabview:
            self._tabview.destroy()
        self._placeholder.grid_remove()

        self._tabview = ctk.CTkTabview(self._content_frame)
        self._tabview.grid(row=0, column=0, sticky="nsew")

        for name in ("Overview", "Design", "Meetings", "Docs"):
            self._tabview.add(name)

        self._overview_tab = OverviewTab(
            self._tabview.tab("Overview"), repo_id)
        self._design_tab = DesignTab(
            self._tabview.tab("Design"), repo_id)
        self._meetings_tab = MeetingsTab(
            self._tabview.tab("Meetings"), repo_id)
        self._docs_tab = DocsTab(
            self._tabview.tab("Docs"), repo_id)

    # ── Repo list ─────────────────────────────────────────────────────────────

    def _load_repo_list(self):
        repos = queries.get_all_repos()
        self.sidebar.populate(repos)

    # ── Callbacks ─────────────────────────────────────────────────────────────

    def _on_repo_selected(self, repo_id: int):
        self._selected_repo_id = repo_id
        repo = queries.get_repo_by_id(repo_id)
        if repo and repo["sync_status"] == "never":
            self._placeholder.configure(
                text="This repository has not been synced yet.\nClick 'Sync' in the sidebar to fetch its content."
            )
            self._placeholder.grid()
            if self._tabview:
                self._tabview.destroy()
                self._tabview = None
        else:
            self._build_tabview(repo_id)

    def _on_add_repo(self, github_url: str, display_name: str, sync_now: bool):
        try:
            repo_id = queries.add_repo(github_url, display_name)
        except Exception as e:
            self._set_status(f"Error: {e}", error=True)
            return

        self._load_repo_list()
        self.sidebar.select_repo(repo_id)
        self._on_repo_selected(repo_id)

        if sync_now:
            self._run_sync(repo_id, github_url)

    def _on_remove_repo(self, repo_id: int):
        queries.delete_repo(repo_id)
        self._selected_repo_id = None
        if self._tabview:
            self._tabview.destroy()
            self._tabview = None
        self._placeholder.configure(text="Select a project from the sidebar\nor add a new repository to get started.")
        self._placeholder.grid()
        self._load_repo_list()

    def _on_sync_repo(self, repo_id: int):
        repo = queries.get_repo_by_id(repo_id)
        if repo:
            self._run_sync(repo_id, repo["github_url"])

    def _sync_all(self):
        repos = queries.get_all_repos()
        if not repos:
            return
        self._sync_all_btn.configure(state="disabled")

        def _worker():
            for repo in repos:
                self.after(0, self._set_status, f"Syncing {repo['name'] or repo['github_url'].split('/')[-1]}…")
                done_event = threading.Event()

                def _done(success, msg, rid=repo["id"], ev=done_event):
                    self.after(0, self.sidebar.refresh_status, rid, "ok" if success else "error")
                    ev.set()

                sync_service.clone_or_pull(
                    repo["id"], repo["github_url"],
                    on_done=_done,
                )
                done_event.wait(timeout=300)

            self.after(0, self._on_sync_all_done)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_sync_all_done(self):
        self._sync_all_btn.configure(state="normal")
        self._set_status("All repos synced.")
        self._load_repo_list()
        if self._selected_repo_id:
            self._on_repo_selected(self._selected_repo_id)

    def _run_sync(self, repo_id: int, github_url: str):
        self.sidebar.set_repo_syncing(repo_id, True)
        self._set_status("Syncing…")

        def _progress(msg):
            self.after(0, self._set_status, msg)

        def _done(success, msg):
            self.after(0, self._on_single_sync_done, repo_id, success, msg)

        sync_service.clone_or_pull(repo_id, github_url,
                                   on_progress=_progress, on_done=_done)

    def _on_single_sync_done(self, repo_id: int, success: bool, msg: str):
        self.sidebar.set_repo_syncing(repo_id, False)
        self.sidebar.refresh_status(repo_id, "ok" if success else "error")
        self._set_status(msg, error=not success)
        self._load_repo_list()
        if self._selected_repo_id == repo_id:
            self._on_repo_selected(repo_id)

    def _set_status(self, msg: str, error: bool = False):
        color = "#f28b82" if error else "gray"
        self._status_label.configure(text=msg, text_color=color)
