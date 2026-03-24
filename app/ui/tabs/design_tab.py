import customtkinter as ctk
from app.database import queries

PRIORITY_COLORS = {
    "high":        "#4caf50",
    "medium-high": "#8bc34a",
    "medium":      "#f0c040",
    "medium-low":  "#ff9800",
    "low":         "#f28b82",
}


class DesignTab(ctk.CTkFrame):
    def __init__(self, parent, repo_id: int):
        super().__init__(parent, fg_color="transparent")
        self.pack(fill="both", expand=True)
        self._build(repo_id)

    def _build(self, repo_id: int):
        inner = ctk.CTkTabview(self)
        inner.pack(fill="both", expand=True, padx=4, pady=4)

        inner.add("Requirements")
        inner.add("Tech Stack")
        inner.add("Use Cases")

        self._build_requirements(inner.tab("Requirements"), repo_id)
        self._build_techstack(inner.tab("Tech Stack"), repo_id)
        self._build_use_cases(inner.tab("Use Cases"), repo_id)

    # ── Requirements ──────────────────────────────────────────────────────────

    def _build_requirements(self, parent, repo_id: int):
        reqs = queries.get_requirements(repo_id)
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=4, pady=4)
        scroll.grid_columnconfigure(0, weight=1)

        functional = [r for r in reqs if r["req_type"] == "functional"]
        nonfunctional = [r for r in reqs if r["req_type"] == "nonfunctional"]

        row = 0
        if functional:
            _section_header(scroll, "Functional Requirements", row)
            row += 1
            for req in functional:
                _req_row(scroll, req, row)
                row += 1

        if nonfunctional:
            _section_header(scroll, "Non-Functional Requirements", row)
            row += 1
            for req in nonfunctional:
                _req_row(scroll, req, row)
                row += 1

        if not reqs:
            ctk.CTkLabel(scroll, text="No requirements data — sync the repo first.",
                         text_color="gray").grid(row=0, column=0, pady=20)

    # ── Tech Stack ────────────────────────────────────────────────────────────

    def _build_techstack(self, parent, repo_id: int):
        items = queries.get_tech_stack(repo_id)
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=4, pady=4)
        scroll.grid_columnconfigure(0, weight=1)

        if not items:
            ctk.CTkLabel(scroll, text="No tech stack data — sync the repo first.",
                         text_color="gray").grid(row=0, column=0, pady=20)
            return

        # Group by category
        categories: dict[str, list] = {}
        for item in items:
            cat = item["category"] or "Other"
            categories.setdefault(cat, []).append(item["item"])

        row = 0
        for cat, tech_items in categories.items():
            _section_header(scroll, cat, row)
            row += 1
            for tech in tech_items:
                ctk.CTkLabel(
                    scroll, text=f"    • {tech}",
                    anchor="w", font=ctk.CTkFont(size=13)
                ).grid(row=row, column=0, padx=8, pady=2, sticky="w")
                row += 1

    # ── Use Cases ─────────────────────────────────────────────────────────────

    def _build_use_cases(self, parent, repo_id: int):
        content = queries.get_doc(repo_id, "use_cases") or ""
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=4, pady=4)
        scroll.grid_columnconfigure(0, weight=1)

        if not content:
            ctk.CTkLabel(scroll, text="No use cases data — sync the repo first.",
                         text_color="gray").grid(row=0, column=0, pady=20)
            return

        _markdown_text(scroll, content, row=0)


# ── Shared helpers ────────────────────────────────────────────────────────────

def _section_header(parent, text: str, row: int):
    ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont(size=14, weight="bold"), anchor="w"
    ).grid(row=row, column=0, padx=4, pady=(12, 2), sticky="w")


def _req_row(parent, req, row: int):
    frame = ctk.CTkFrame(parent, corner_radius=6, fg_color=("gray90", "gray20"))
    frame.grid(row=row, column=0, sticky="ew", padx=4, pady=2)
    frame.grid_columnconfigure(1, weight=1)

    ctk.CTkLabel(
        frame, text=req["code"] or "",
        font=ctk.CTkFont(size=12, weight="bold"),
        width=45, anchor="center"
    ).grid(row=0, column=0, padx=(8, 4), pady=6)

    ctk.CTkLabel(
        frame, text=req["text"],
        anchor="w", wraplength=580, justify="left",
        font=ctk.CTkFont(size=12)
    ).grid(row=0, column=1, padx=4, pady=6, sticky="w")

    priority = (req["priority"] or "").lower()
    if priority:
        color = PRIORITY_COLORS.get(priority, "gray")
        ctk.CTkLabel(
            frame, text=req["priority"],
            text_color=color,
            font=ctk.CTkFont(size=11),
            width=80, anchor="e"
        ).grid(row=0, column=2, padx=(4, 8), pady=6)


def _markdown_text(parent, content: str, row: int):
    """Render markdown content as a simple read-only text widget."""
    text_widget = ctk.CTkTextbox(
        parent, wrap="word",
        font=ctk.CTkFont(family="Courier", size=12),
        fg_color="transparent",
        activate_scrollbars=False,
    )
    text_widget.grid(row=row, column=0, sticky="nsew", padx=4, pady=4)
    parent.grid_rowconfigure(row, weight=1)
    text_widget.insert("0.0", content)
    text_widget.configure(state="disabled")
