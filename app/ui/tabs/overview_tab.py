import customtkinter as ctk
from app.database import queries


class OverviewTab(ctk.CTkFrame):
    def __init__(self, parent, repo_id: int):
        super().__init__(parent, fg_color="transparent")
        self.pack(fill="both", expand=True)
        self._build(repo_id)

    def _build(self, repo_id: int):
        repo = queries.get_repo_by_id(repo_id)
        members = queries.get_team_members(repo_id)
        client = queries.get_client(repo_id)
        description = queries.get_doc(repo_id, "description") or ""

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=8, pady=8)
        scroll.grid_columnconfigure(0, weight=1)

        row = 0

        # Project name
        name = repo["name"] if repo else "Unknown Project"
        ctk.CTkLabel(
            scroll, text=name,
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w"
        ).grid(row=row, column=0, columnspan=2, padx=4, pady=(4, 2), sticky="w")
        row += 1

        # Summary from description doc (first non-empty line)
        summary = _first_paragraph(description)
        if summary:
            ctk.CTkLabel(
                scroll, text=summary,
                font=ctk.CTkFont(size=12),
                text_color="gray",
                wraplength=700,
                anchor="w", justify="left"
            ).grid(row=row, column=0, columnspan=2, padx=4, pady=(0, 12), sticky="w")
            row += 1

        # Divider
        _divider(scroll, row)
        row += 1

        # Two-column: team | client
        scroll.grid_columnconfigure(0, weight=1)
        scroll.grid_columnconfigure(1, weight=1)

        # Team members card
        team_card = _card(scroll, "Team Members")
        team_card.grid(row=row, column=0, padx=(4, 8), pady=4, sticky="nsew")

        if members:
            for m in members:
                ctk.CTkLabel(
                    team_card, text=f"  {m['name']}",
                    anchor="w", font=ctk.CTkFont(size=13)
                ).pack(fill="x", pady=1)
        else:
            ctk.CTkLabel(team_card, text="  No data", text_color="gray").pack()

        # Client card
        client_card = _card(scroll, "Client Partner")
        client_card.grid(row=row, column=1, padx=(0, 4), pady=4, sticky="nsew")

        if client:
            if client["company"]:
                ctk.CTkLabel(
                    client_card, text=f"  {client['company']}",
                    font=ctk.CTkFont(size=13, weight="bold"), anchor="w"
                ).pack(fill="x", pady=(0, 4))
            if client["contact"]:
                for contact in client["contact"].split("\n"):
                    if contact.strip():
                        ctk.CTkLabel(
                            client_card, text=f"  {contact.strip()}",
                            anchor="w", font=ctk.CTkFont(size=13)
                        ).pack(fill="x", pady=1)
        else:
            ctk.CTkLabel(client_card, text="  No data", text_color="gray").pack()

        row += 1

        # Repo URL
        _divider(scroll, row)
        row += 1

        if repo:
            _info_row(scroll, row, "GitHub URL", repo["github_url"])
            row += 1
            synced = repo["last_synced_at"] or "Never"
            _info_row(scroll, row, "Last synced", synced)
            row += 1


# ── Helpers ───────────────────────────────────────────────────────────────────

def _first_paragraph(text: str) -> str:
    """Return the first meaningful paragraph from a markdown string."""
    lines = text.splitlines()
    para = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        if stripped:
            para.append(stripped)
            if len(" ".join(para)) > 300:
                break
        elif para:
            break
    return " ".join(para)[:400]


def _divider(parent, row: int):
    ctk.CTkFrame(parent, height=1, fg_color="gray30").grid(
        row=row, column=0, columnspan=2, sticky="ew", padx=4, pady=6
    )


def _card(parent, title: str) -> ctk.CTkFrame:
    frame = ctk.CTkFrame(parent, corner_radius=8)
    ctk.CTkLabel(
        frame, text=title,
        font=ctk.CTkFont(size=13, weight="bold"),
        anchor="w"
    ).pack(fill="x", padx=10, pady=(8, 4))
    ctk.CTkFrame(frame, height=1, fg_color="gray40").pack(fill="x", padx=10, pady=(0, 6))
    return frame


def _info_row(parent, row: int, label: str, value: str):
    ctk.CTkLabel(
        parent, text=f"{label}:", font=ctk.CTkFont(weight="bold"),
        anchor="w"
    ).grid(row=row, column=0, padx=(4, 8), pady=2, sticky="w")
    ctk.CTkLabel(
        parent, text=value, anchor="w",
        text_color="gray", wraplength=500
    ).grid(row=row, column=1, padx=4, pady=2, sticky="w")
