import os
import platform
import subprocess
from pathlib import Path

import customtkinter as ctk
from app.database import queries


DOC_SECTIONS = [
    ("description",  "Project Description"),
    ("user_doc",     "User Documentation"),
    ("dev_doc",      "Development Guide"),
    ("deploy_doc",   "Deployment Guide"),
    ("uat_doc",      "UAT Documentation"),
    ("architecture", "Architecture"),
    ("use_cases",    "Use Cases"),
    ("domain_model", "Domain Model"),
]

PRESENTATION_NAMES = [
    "DesignDay.pdf",
    "IterationDay_1.pdf",
    "IterationDay_2.pdf",
    "IterationDay_3.pdf",
    "IterationDay_4.pdf",
]


class DocsTab(ctk.CTkFrame):
    def __init__(self, parent, repo_id: int):
        super().__init__(parent, fg_color="transparent")
        self.pack(fill="both", expand=True)
        self._build(repo_id)

    def _build(self, repo_id: int):
        repo = queries.get_repo_by_id(repo_id)
        local_path = Path(repo["local_path"]) if repo and repo["local_path"] else None

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=8, pady=8)
        scroll.grid_columnconfigure(0, weight=1)

        row = 0

        # ── Documentation files ────────────────────────────────────────────
        _section_label(scroll, "Documentation", row)
        row += 1

        any_doc = False
        for doc_type, label in DOC_SECTIONS:
            content = queries.get_doc(repo_id, doc_type)
            if content:
                any_doc = True
                file_path = _resolve_doc_path(local_path, doc_type)
                row = _doc_row(scroll, label, content, file_path, row)

        if not any_doc:
            ctk.CTkLabel(scroll, text="No documentation data — sync the repo first.",
                         text_color="gray").grid(row=row, column=0, pady=6, sticky="w")
            row += 1

        # ── Presentations ──────────────────────────────────────────────────
        _section_label(scroll, "Presentations", row)
        row += 1

        any_pres = False
        if local_path:
            pres_dir = local_path / "Presentations"
            for filename in PRESENTATION_NAMES:
                pdf_path = pres_dir / filename
                if pdf_path.exists():
                    any_pres = True
                    _pdf_row(scroll, filename, pdf_path, row)
                    row += 1

        if not any_pres:
            ctk.CTkLabel(scroll, text="No presentation files found.",
                         text_color="gray").grid(row=row, column=0, pady=6, sticky="w")
            row += 1


# ── Helpers ───────────────────────────────────────────────────────────────────

def _section_label(parent, text: str, row: int):
    ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont(size=14, weight="bold"), anchor="w"
    ).grid(row=row, column=0, padx=4, pady=(12, 4), sticky="w")


def _doc_row(parent, label: str, content: str, file_path, row: int) -> int:
    """Collapsible doc entry with a preview and optional open button."""
    frame = ctk.CTkFrame(parent, corner_radius=6, fg_color=("gray90", "gray20"))
    frame.grid(row=row, column=0, sticky="ew", padx=4, pady=2)
    frame.grid_columnconfigure(0, weight=1)

    header = ctk.CTkFrame(frame, fg_color="transparent")
    header.grid(row=0, column=0, sticky="ew")
    header.grid_columnconfigure(0, weight=1)

    ctk.CTkLabel(
        header, text=f"  {label}",
        font=ctk.CTkFont(size=13, weight="bold"), anchor="w"
    ).grid(row=0, column=0, padx=4, pady=6, sticky="w")

    btn_frame = ctk.CTkFrame(header, fg_color="transparent")
    btn_frame.grid(row=0, column=1, padx=6, pady=4)

    detail_frame = ctk.CTkFrame(frame, fg_color="transparent")
    toggle_state = {"open": False}

    def toggle():
        if toggle_state["open"]:
            detail_frame.grid_remove()
            preview_btn.configure(text="Preview ▶")
        else:
            detail_frame.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
            preview_btn.configure(text="Preview ▼")
        toggle_state["open"] = not toggle_state["open"]

    preview_btn = ctk.CTkButton(
        btn_frame, text="Preview ▶", width=90, height=24,
        fg_color="transparent", hover_color=("gray70", "gray35"),
        command=toggle
    )
    preview_btn.pack(side="left", padx=4)

    if file_path and Path(file_path).exists():
        ctk.CTkButton(
            btn_frame, text="Open File", width=80, height=24,
            command=lambda p=file_path: _open_file(p)
        ).pack(side="left", padx=4)

    # Detail: scrollable text preview
    detail_frame.grid_columnconfigure(0, weight=1)
    tb = ctk.CTkTextbox(
        detail_frame, height=200, wrap="word",
        font=ctk.CTkFont(family="Courier", size=11),
        fg_color=("gray85", "gray15"),
    )
    tb.grid(row=0, column=0, sticky="ew", pady=4)
    tb.insert("0.0", content)
    tb.configure(state="disabled")

    return row + 1


def _pdf_row(parent, filename: str, pdf_path: Path, row: int):
    frame = ctk.CTkFrame(parent, corner_radius=6, fg_color=("gray90", "gray20"))
    frame.grid(row=row, column=0, sticky="ew", padx=4, pady=2)
    frame.grid_columnconfigure(0, weight=1)

    ctk.CTkLabel(
        frame, text=f"  {filename}",
        font=ctk.CTkFont(size=13), anchor="w"
    ).grid(row=0, column=0, padx=4, pady=8, sticky="w")

    ctk.CTkButton(
        frame, text="Open PDF", width=90, height=28,
        command=lambda p=pdf_path: _open_file(p)
    ).grid(row=0, column=1, padx=8, pady=4)


def _open_file(path):
    path = str(path)
    system = platform.system()
    try:
        if system == "Windows":
            os.startfile(path)
        elif system == "Darwin":
            subprocess.run(["open", path])
        else:
            subprocess.run(["xdg-open", path])
    except Exception:
        pass


def _resolve_doc_path(local_path, doc_type: str):
    if not local_path:
        return None
    mapping = {
        "description":  local_path / "ProjectDescription.md",
        "architecture": local_path / "Design" / "Architecture.md",
        "use_cases":    local_path / "Design" / "UseCases.md",
        "domain_model": local_path / "Design" / "DomainModel.md",
        "user_doc":     local_path / "Documentation" / "User.md",
        "dev_doc":      local_path / "Documentation" / "Development.md",
        "deploy_doc":   local_path / "Documentation" / "Deployment.md",
        "uat_doc":      local_path / "Documentation" / "uat.md",
    }
    p = mapping.get(doc_type)
    return p if p and p.exists() else None
