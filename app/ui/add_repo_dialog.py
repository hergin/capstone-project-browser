import customtkinter as ctk


class AddRepoDialog(ctk.CTkToplevel):
    def __init__(self, parent, on_confirm):
        super().__init__(parent)
        self.title("Add Repository")
        self.geometry("440x220")
        self.resizable(False, False)
        self._on_confirm = on_confirm

        self._build()

    def _build(self):
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="GitHub Repository URL",
            font=ctk.CTkFont(weight="bold")
        ).grid(row=0, column=0, padx=20, pady=(20, 4), sticky="w")

        self._url_entry = ctk.CTkEntry(
            self, placeholder_text="https://github.com/user/repo",
            width=400
        )
        self._url_entry.grid(row=1, column=0, padx=20, pady=(0, 10))

        ctk.CTkLabel(
            self, text="Display Name (optional)",
            font=ctk.CTkFont(weight="bold")
        ).grid(row=2, column=0, padx=20, pady=(0, 4), sticky="w")

        self._name_entry = ctk.CTkEntry(
            self, placeholder_text="Leave blank to use repo name",
            width=400
        )
        self._name_entry.grid(row=3, column=0, padx=20, pady=(0, 16))

        self._error_label = ctk.CTkLabel(
            self, text="", text_color="#f28b82", font=ctk.CTkFont(size=11)
        )
        self._error_label.grid(row=4, column=0, padx=20)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=5, column=0, pady=(0, 16))

        ctk.CTkButton(
            btn_frame, text="Cancel", width=100,
            fg_color="gray40", hover_color="gray30",
            command=self.destroy
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_frame, text="Add Only", width=100,
            command=lambda: self._submit(sync_now=False)
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_frame, text="Add & Sync", width=110,
            command=lambda: self._submit(sync_now=True)
        ).pack(side="left", padx=8)

        self._url_entry.focus()
        self.bind("<Return>", lambda e: self._submit(sync_now=True))

    def _submit(self, sync_now: bool):
        url = self._url_entry.get().strip()
        name = self._name_entry.get().strip()

        if not url:
            self._error_label.configure(text="URL is required.")
            return
        if not (url.startswith("http://") or url.startswith("https://") or url.startswith("git@")):
            self._error_label.configure(text="Please enter a valid git URL.")
            return

        self._on_confirm(url, name, sync_now)
        self.destroy()
