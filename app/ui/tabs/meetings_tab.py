import customtkinter as ctk
from app.database import queries


MEETING_TYPES = [
    ("team",   "Team Meetings"),
    ("client", "Client Partner Meetings"),
    ("mentor", "Mentor Meetings"),
]


class MeetingsTab(ctk.CTkFrame):
    def __init__(self, parent, repo_id: int):
        super().__init__(parent, fg_color="transparent")
        self.pack(fill="both", expand=True)
        self._build(repo_id)

    def _build(self, repo_id: int):
        all_meetings = queries.get_meetings(repo_id)

        # Summary bar at the top
        summary_frame = ctk.CTkFrame(self, corner_radius=8, height=60)
        summary_frame.pack(fill="x", padx=8, pady=(8, 4))
        summary_frame.pack_propagate(False)
        summary_frame.grid_columnconfigure((0, 1, 2), weight=1)

        for col, (mtype, label) in enumerate(MEETING_TYPES):
            typed = [m for m in all_meetings if m["meeting_type"] == mtype]
            latest = max((m["meeting_date"] for m in typed if m["meeting_date"]), default="—")
            count = len(typed)

            cell = ctk.CTkFrame(summary_frame, fg_color="transparent")
            cell.grid(row=0, column=col, padx=8, pady=8, sticky="nsew")

            ctk.CTkLabel(
                cell, text=label,
                font=ctk.CTkFont(size=12, weight="bold"), anchor="center"
            ).pack()
            ctk.CTkLabel(
                cell,
                text=f"{count} meeting{'s' if count != 1 else ''}  •  Latest: {latest}",
                font=ctk.CTkFont(size=11), text_color="gray", anchor="center"
            ).pack()

        # Detail section — scrollable list
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        scroll.grid_columnconfigure(0, weight=1)

        row = 0
        for mtype, label in MEETING_TYPES:
            typed = sorted(
                [m for m in all_meetings if m["meeting_type"] == mtype],
                key=lambda m: m["meeting_date"] or "",
                reverse=True,
            )
            if not typed:
                continue

            _section_header(scroll, label, row)
            row += 1

            for meeting in typed:
                row = _meeting_row(scroll, meeting, row)

        if not all_meetings:
            ctk.CTkLabel(scroll, text="No meeting data — sync the repo first.",
                         text_color="gray").grid(row=0, column=0, pady=20)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _section_header(parent, text: str, row: int):
    ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont(size=13, weight="bold"), anchor="w"
    ).grid(row=row, column=0, padx=4, pady=(10, 2), sticky="w")


def _meeting_row(parent, meeting, row: int) -> int:
    """Render a collapsible meeting row. Returns next available row index."""
    date = meeting["meeting_date"] or "Unknown date"
    topics = meeting["topics"] or ""
    attendees = meeting["attendees"] or ""

    frame = ctk.CTkFrame(parent, corner_radius=6, fg_color=("gray90", "gray20"))
    frame.grid(row=row, column=0, sticky="ew", padx=4, pady=2)
    frame.grid_columnconfigure(0, weight=1)

    # Header row (always visible)
    header = ctk.CTkFrame(frame, fg_color="transparent")
    header.grid(row=0, column=0, sticky="ew")
    header.grid_columnconfigure(0, weight=1)

    first_topic = topics.splitlines()[0] if topics else "—"
    if len(first_topic) > 80:
        first_topic = first_topic[:77] + "…"

    ctk.CTkLabel(
        header,
        text=f"  {date}   {first_topic}",
        anchor="w", font=ctk.CTkFont(size=12)
    ).grid(row=0, column=0, padx=4, pady=6, sticky="w")

    # Expandable detail
    detail_frame = ctk.CTkFrame(frame, fg_color="transparent")
    toggle_state = {"open": False}

    def toggle():
        if toggle_state["open"]:
            detail_frame.grid_remove()
            toggle_btn.configure(text="▶")
        else:
            detail_frame.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 6))
            toggle_btn.configure(text="▼")
        toggle_state["open"] = not toggle_state["open"]

    toggle_btn = ctk.CTkButton(
        header, text="▶", width=28, height=24,
        fg_color="transparent", hover_color=("gray70", "gray35"),
        font=ctk.CTkFont(size=10),
        command=toggle
    )
    toggle_btn.grid(row=0, column=1, padx=(0, 6))

    # Detail content
    detail_frame.grid_columnconfigure(0, weight=1)
    if attendees:
        ctk.CTkLabel(
            detail_frame, text=f"Present: {attendees}",
            anchor="w", text_color="gray", font=ctk.CTkFont(size=11),
            wraplength=650
        ).grid(row=0, column=0, padx=4, pady=(2, 0), sticky="w")

    if topics:
        for i, line in enumerate(topics.splitlines(), start=1):
            ctk.CTkLabel(
                detail_frame, text=f"  • {line}",
                anchor="w", font=ctk.CTkFont(size=11),
                wraplength=650
            ).grid(row=i, column=0, padx=4, pady=1, sticky="w")

    return row + 1
