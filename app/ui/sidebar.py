import customtkinter as ctk
from app.ui.add_repo_dialog import AddRepoDialog


STATUS_COLORS = {
    "never": "#888888",
    "ok":    "#4caf50",
    "error": "#f28b82",
}


class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, on_select, on_add, on_remove, on_sync):
        super().__init__(parent, width=230, corner_radius=8)
        self.grid_propagate(False)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._on_select = on_select
        self._on_add = on_add
        self._on_remove = on_remove
        self._on_sync = on_sync

        self._selected_repo_id = None
        self._repo_buttons: dict[int, ctk.CTkButton] = {}
        self._repo_status_dots: dict[int, ctk.CTkLabel] = {}
        self._repos_data: list = []

        self._build()

    def _build(self):
        # Header
        ctk.CTkLabel(
            self, text="Projects",
            font=ctk.CTkFont(size=13, weight="bold")
        ).grid(row=0, column=0, padx=12, pady=(12, 4), sticky="w")

        # Scrollable list
        self._list_frame = ctk.CTkScrollableFrame(self, label_text="")
        self._list_frame.grid(row=1, column=0, sticky="nsew", padx=6, pady=4)
        self._list_frame.grid_columnconfigure(0, weight=1)

        # Bottom buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=2, column=0, sticky="ew", padx=8, pady=(4, 10))
        btn_frame.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkButton(
            btn_frame, text="+ Add", width=60, height=28,
            command=self._add_clicked
        ).grid(row=0, column=0, padx=2)

        self._remove_btn = ctk.CTkButton(
            btn_frame, text="Remove", width=68, height=28,
            fg_color="#c0392b", hover_color="#922b21",
            command=self._remove_clicked, state="disabled"
        )
        self._remove_btn.grid(row=0, column=1, padx=2)

        self._sync_btn = ctk.CTkButton(
            btn_frame, text="Sync", width=60, height=28,
            command=self._sync_clicked, state="disabled"
        )
        self._sync_btn.grid(row=0, column=2, padx=2)

    # ── Public API ────────────────────────────────────────────────────────────

    def populate(self, repos):
        """Rebuild the repo list from a list of sqlite3.Row objects."""
        self._repos_data = list(repos)
        # Clear existing widgets
        for w in self._list_frame.winfo_children():
            w.destroy()
        self._repo_buttons.clear()
        self._repo_status_dots.clear()

        for repo in self._repos_data:
            self._add_repo_row(repo)

    def select_repo(self, repo_id: int):
        self._select(repo_id)

    def refresh_status(self, repo_id: int, status: str):
        dot = self._repo_status_dots.get(repo_id)
        if dot:
            dot.configure(text_color=STATUS_COLORS.get(status, "gray"))

    def set_repo_syncing(self, repo_id: int, syncing: bool):
        dot = self._repo_status_dots.get(repo_id)
        if dot:
            dot.configure(text_color="#f0c040" if syncing else "gray")

    # ── Internal ──────────────────────────────────────────────────────────────

    def _add_repo_row(self, repo):
        repo_id = repo["id"]
        name = repo["name"] or repo["github_url"].rstrip("/").split("/")[-1]
        status = repo["sync_status"] or "never"

        row = ctk.CTkFrame(self._list_frame, fg_color="transparent")
        row.pack(fill="x", pady=2)
        row.grid_columnconfigure(1, weight=1)

        dot = ctk.CTkLabel(
            row, text="●", width=16,
            text_color=STATUS_COLORS.get(status, "gray"),
            font=ctk.CTkFont(size=10)
        )
        dot.grid(row=0, column=0, padx=(4, 2))
        self._repo_status_dots[repo_id] = dot

        btn = ctk.CTkButton(
            row, text=name, anchor="w", height=30,
            fg_color="transparent",
            hover_color=("gray75", "gray30"),
            text_color=("gray10", "gray90"),
            command=lambda rid=repo_id: self._select(rid),
        )
        btn.grid(row=0, column=1, sticky="ew")
        self._repo_buttons[repo_id] = btn

        # Re-apply selected highlight if needed
        if repo_id == self._selected_repo_id:
            self._highlight(repo_id)

    def _select(self, repo_id: int):
        # Unhighlight previous
        if self._selected_repo_id and self._selected_repo_id in self._repo_buttons:
            self._repo_buttons[self._selected_repo_id].configure(
                fg_color="transparent"
            )

        self._selected_repo_id = repo_id
        self._highlight(repo_id)
        self._remove_btn.configure(state="normal")
        self._sync_btn.configure(state="normal")
        self._on_select(repo_id)

    def _highlight(self, repo_id: int):
        btn = self._repo_buttons.get(repo_id)
        if btn:
            btn.configure(fg_color=("gray70", "gray25"))

    def _add_clicked(self):
        dialog = AddRepoDialog(self, on_confirm=self._on_add)
        dialog.grab_set()

    def _remove_clicked(self):
        if not self._selected_repo_id:
            return
        # Confirm dialog
        dialog = _ConfirmDialog(
            self,
            message="Remove this repository?\n(Local clone will not be deleted.)",
            on_confirm=lambda: self._on_remove(self._selected_repo_id),
        )
        dialog.grab_set()

    def _sync_clicked(self):
        if self._selected_repo_id:
            self._on_sync(self._selected_repo_id)


class _ConfirmDialog(ctk.CTkToplevel):
    def __init__(self, parent, message: str, on_confirm):
        super().__init__(parent)
        self.title("Confirm")
        self.geometry("320x140")
        self.resizable(False, False)
        self._on_confirm = on_confirm

        ctk.CTkLabel(self, text=message, wraplength=280).pack(pady=20)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack()
        ctk.CTkButton(btn_frame, text="Cancel", width=90,
                      command=self.destroy).pack(side="left", padx=8)
        ctk.CTkButton(btn_frame, text="Remove", width=90,
                      fg_color="#c0392b", hover_color="#922b21",
                      command=self._confirm).pack(side="left", padx=8)

    def _confirm(self):
        self._on_confirm()
        self.destroy()
