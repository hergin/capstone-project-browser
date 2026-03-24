"""
Parse a locally cloned capstone repo directory into structured data.
All functions are tolerant of missing files/sections — they return empty
results rather than raising exceptions.

Handles formatting variations observed across all 9 capstone repos.
"""

import re
from pathlib import Path


# ── Public entry point ────────────────────────────────────────────────────────

def parse_repo(repo_path: Path) -> dict:
    return {
        "name":         _parse_name(repo_path),
        "team_members": _parse_team_members(repo_path),
        "client":       _parse_client(repo_path),
        "tech_stack":   _parse_techstack(repo_path),
        "requirements": _parse_requirements(repo_path),
        "meetings":     _parse_all_meetings(repo_path),
        "docs":         _parse_docs(repo_path),
    }


# ── Text cleaning helpers ─────────────────────────────────────────────────────

def _read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []


def _read_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def _strip_md_emphasis(text: str) -> str:
    """Remove bold/italic markers: **x**, *x*, __x__, _x_"""
    return re.sub(r"[\*_]{1,3}(.*?)[\*_]{1,3}", r"\1", text)


def _strip_html_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text)


def _is_list_bullet(line: str) -> bool:
    return bool(re.match(r"^\s*[-\*]\s+", line))


def _list_content(line: str) -> str:
    """Return text after leading -/* bullet."""
    return re.sub(r"^\s*[-\*]\s+", "", line).strip()


# ── README.md ─────────────────────────────────────────────────────────────────

def _parse_name(repo_path: Path) -> str:
    lines = _read_lines(repo_path / "README.md")
    for line in lines:
        if line.startswith("# "):
            return _strip_md_emphasis(line[2:].strip())
    return repo_path.name


def _parse_team_members(repo_path: Path) -> list[dict]:
    lines = _read_lines(repo_path / "README.md")
    members = []
    in_section = False

    for line in lines:
        stripped = _strip_md_emphasis(line.strip())

        # Match "## Team Members" OR "## Members"
        if re.match(r"^##\s+(Team\s+)?Members\b", stripped, re.IGNORECASE):
            in_section = True
            continue

        if in_section:
            if stripped.startswith("## "):
                break
            if _is_list_bullet(stripped):
                name = _list_content(stripped)
                # Skip URLs and empty lines
                if name and not name.startswith("http"):
                    members.append({"name": name, "role": "student"})

    return members


def _parse_client(repo_path: Path) -> dict:
    lines = _read_lines(repo_path / "README.md")
    company = ""
    contacts = []
    in_client = False
    in_people = False

    for line in lines:
        stripped = _strip_md_emphasis(line.strip())

        if re.match(r"^##\s+Client", stripped, re.IGNORECASE):
            in_client = True
            in_people = False
            continue

        if in_client:
            if re.match(r"^##\s+", stripped) and not re.match(r"^###", stripped):
                break
            if re.match(r"^###\s+Company", stripped, re.IGNORECASE):
                in_people = False
                continue
            if re.match(r"^###\s+People", stripped, re.IGNORECASE):
                in_people = True
                continue
            if re.match(r"^###\s+", stripped):
                in_people = False
                continue
            # Company name: non-bullet, non-heading, non-URL text
            if not in_people and stripped and not _is_list_bullet(stripped) \
                    and not stripped.startswith("#") and not stripped.startswith("http") \
                    and not stripped.startswith("?"):
                if not company:
                    company = stripped.rstrip(":")
            # Contact names from bullet list
            if in_people and _is_list_bullet(stripped):
                name = _list_content(stripped)
                # Skip emails, URLs, social links
                if name and not any(c in name for c in ("@", "http", "linkedin")):
                    contacts.append(name)

    return {"company": company, "contact": "\n".join(contacts)}


# ── Design/TechStack.md ───────────────────────────────────────────────────────

_MD_LINK_TEXT = re.compile(r"^\[([^\]]+)\]")
_INLINE_MD_LINK = re.compile(r"\([^)]*\)")  # removes (url) or ([text](url)) tails


def _clean_tech_item_heading(text: str) -> str:
    """Clean a tech name from a heading — keep meaningful parens like (React)."""
    text = _strip_md_emphasis(text)
    # Convert markdown links [text](url) → text
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    # Remove only URL-containing parens
    text = re.sub(r"\s*\([^)]*https?://[^)]*\)", "", text).strip()
    # Strip unbalanced trailing parens
    while text.endswith(")") and text.count("(") < text.count(")"):
        text = text[:-1].rstrip()
    return text.strip()


def _clean_tech_item_list(text: str) -> str:
    """Clean a tech name from a list item — strip link parens aggressively."""
    text = _strip_md_emphasis(text)
    # Remove ([link text](url)) patterns first (nested link parens in list items)
    text = re.sub(r"\s*\(\[[^\]]*\]\([^)]*\)\)", "", text).strip()
    # Convert remaining markdown links [text](url) → text
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    # Remove remaining paren groups containing URLs
    text = re.sub(r"\s*\([^)]*https?://[^)]*\)", "", text).strip()
    # Strip unbalanced trailing parens
    while text.endswith(")") and text.count("(") < text.count(")"):
        text = text[:-1].rstrip()
    # Split on description separators and take first part
    text = re.split(r"\s+[—–\-]{1,2}\s+", text)[0].strip()
    return text


def _parse_techstack(repo_path: Path) -> list[dict]:
    lines = _read_lines(repo_path / "Design" / "TechStack.md")

    # Pre-scan: if file only has ### headings (no # or ##), treat ### as categories
    has_top_heading = any(
        re.match(r"^#{1,2}\s+\S", l.strip())
        for l in lines
        if not l.strip().startswith("###")
    )
    triple_hash_is_category = not has_top_heading

    items = []
    current_category = ""
    inside_triple_hash_item = False

    for line in lines:
        stripped = line.strip()
        clean = _strip_md_emphasis(stripped)

        heading_match = re.match(r"^(#{1,3})\s+(.*)", clean)
        if heading_match:
            level = len(heading_match.group(1))
            heading_text = heading_match.group(2).strip()

            if level == 3:
                if triple_hash_is_category:
                    inside_triple_hash_item = False
                    current_category = heading_text.rstrip(":")
                else:
                    inside_triple_hash_item = True
                    item_name = _clean_tech_item_heading(heading_text.rstrip(":"))
                    if item_name:
                        items.append({"category": current_category, "item": item_name})
            else:
                inside_triple_hash_item = False
                # contentstack style: "## Category: [Item](url)" or "## Category: Item"
                if ":" in heading_text:
                    cat_part, _, item_part = heading_text.partition(":")
                    cat_part = cat_part.strip().rstrip(":")
                    item_part = _clean_tech_item_heading(item_part.strip())
                    current_category = cat_part
                    if item_part and not item_part.startswith("http"):
                        items.append({"category": current_category, "item": item_part})
                else:
                    current_category = heading_text.rstrip(":")
            continue

        if _is_list_bullet(stripped) and current_category and not inside_triple_hash_item:
            item_text = _list_content(stripped)
            # Try plain markdown link first: [Item Name](url)
            lm = _MD_LINK_TEXT.match(item_text)
            if lm:
                item_name = lm.group(1)
            else:
                item_name = _clean_tech_item_list(item_text)

            # Skip URLs, notes, and overly long/generic lines
            if (item_name
                    and not item_name.startswith("http")
                    and not re.match(r"(note:|client preference)", item_name, re.IGNORECASE)
                    and len(item_name) < 60):
                items.append({"category": current_category, "item": item_name})

    # Deduplicate preserving order
    seen = set()
    unique = []
    for item in items:
        key = (item["category"], item["item"])
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


# ── Design/Requirements.md ────────────────────────────────────────────────────

_REQ_CODE = re.compile(r"\b(FR|NR|NFR)(\d+)\b", re.IGNORECASE)
_BRACKET_CODE = re.compile(r"\[(FR|NR|NFR)(\d+)\]", re.IGNORECASE)
_TABLE_ROW = re.compile(
    r"^\|\s*(FR|NR|NFR)(\d+)\s*\|\s*([^|]+?)\s*\|\s*(High|Medium-High|Medium-Low|Medium|Low)[^|]*\|",
    re.IGNORECASE,
)
_PRIORITY_WORD = re.compile(
    r"\b(High|Medium-High|Medium-Low|Medium|Low)\b", re.IGNORECASE
)
_PRIORITY_CONTEXT_HDR = re.compile(
    r"^#{2,}\s+(High|Medium-High|Medium-Low|Medium|Low)\s+Priority",
    re.IGNORECASE,
)


def _extract_req_text_and_priority(remainder: str, priority_context: str):
    """
    Given everything after the FR/NR code, extract clean description text
    and inline priority. Handles:
      (HIGH, UC1): description
      (High): description
      : description
      description — UC1
    """
    priority = priority_context

    # Optional inline parens: (HIGH, UC1) or (High) immediately after code
    paren_match = re.match(r"\s*\(([^)]+)\)", remainder)
    if paren_match:
        paren_content = paren_match.group(1)
        pw = _PRIORITY_WORD.search(paren_content)
        if pw:
            priority = pw.group(1)
        remainder = remainder[paren_match.end():]

    # Strip leading colon/space
    remainder = remainder.lstrip(":").strip()

    # Remove trailing UC references like " — UC1" or " - UC2"
    remainder = re.split(r"\s*[—–\-]{1,2}\s*UC\d+", remainder)[0].strip()

    return remainder, priority


def _parse_requirements(repo_path: Path) -> list[dict]:
    lines = _read_lines(repo_path / "Design" / "Requirements.md")
    reqs = []
    current_req = None
    current_type = "functional"
    priority_context = ""   # set by #### High/Medium/Low Priority headings

    def _commit(req):
        if req:
            reqs.append(req)

    for line in lines:
        original = line.strip()
        # Strip HTML tags (full-court-analytics uses <h2> etc.)
        original = _strip_html_tags(original)
        stripped = _strip_md_emphasis(original)

        # ── Section type headers ──────────────────────────────────────────
        if re.match(r"^#+.*Non.Functional", stripped, re.IGNORECASE):
            _commit(current_req); current_req = None
            current_type = "nonfunctional"
            priority_context = ""
            continue
        if re.match(r"^#+.*Functional", stripped, re.IGNORECASE):
            _commit(current_req); current_req = None
            current_type = "functional"
            priority_context = ""
            continue

        # ── Priority context heading: #### High Priority ──────────────────
        pcm = _PRIORITY_CONTEXT_HDR.match(stripped)
        if pcm:
            priority_context = pcm.group(1)
            continue

        # ── Skip non-req headings (### Group 1:, ### UC1:, etc.) ─────────
        if re.match(r"^#{1,3}\s+", stripped) and not _REQ_CODE.search(stripped):
            continue

        # ── Table row: | FR1 | Description | High | UC1 | ─────────────────
        tm = _TABLE_ROW.match(stripped)
        if tm:
            _commit(current_req)
            prefix = tm.group(1).upper()
            number = tm.group(2)
            text = tm.group(3).strip()
            priority = tm.group(4).strip()
            req_type = "nonfunctional" if prefix in ("NR", "NFR") else "functional"
            display_prefix = "NR" if prefix in ("NR", "NFR") else "FR"
            current_req = {"req_type": req_type, "code": f"{display_prefix}{number}",
                           "text": text, "priority": priority}
            continue

        # ── Pollinator style: text at end in [FR1] ─────────────────────────
        bm = _BRACKET_CODE.search(stripped)
        if bm and _is_list_bullet(stripped):
            _commit(current_req)
            prefix = bm.group(1).upper()
            number = bm.group(2)
            text = stripped[:bm.start()].lstrip("-* ").rstrip()
            req_type = "nonfunctional" if prefix in ("NR", "NFR") else "functional"
            display_prefix = "NR" if prefix in ("NR", "NFR") else "FR"
            current_req = {"req_type": req_type, "code": f"{display_prefix}{number}",
                           "text": text, "priority": priority_context}
            continue

        # ── Standard inline FR#/NR# anywhere in the line ──────────────────
        cm = _REQ_CODE.search(stripped)
        if cm:
            # Must be a bullet line, a heading, or start with the code itself
            is_req_line = (
                _is_list_bullet(stripped)
                or re.match(r"^(FR|NR|NFR)\d+", stripped, re.IGNORECASE)
                or re.match(r"^\|", stripped)
            )
            if is_req_line:
                _commit(current_req)
                prefix = cm.group(1).upper()
                number = cm.group(2)
                remainder = stripped[cm.end():]
                text, priority = _extract_req_text_and_priority(remainder, priority_context)
                req_type = "nonfunctional" if prefix in ("NR", "NFR") else "functional"
                display_prefix = "NR" if prefix in ("NR", "NFR") else "FR"
                current_req = {"req_type": req_type, "code": f"{display_prefix}{number}",
                               "text": text, "priority": priority}
                continue

        # ── Priority sub-bullet (- High Priority / - Priority: HIGH) ──────
        if current_req and _is_list_bullet(stripped):
            pw = _PRIORITY_WORD.search(stripped)
            if pw and not current_req["priority"]:
                current_req["priority"] = pw.group(1)

    _commit(current_req)
    return reqs


# ── MeetingMinutes/ ───────────────────────────────────────────────────────────

_DATE_IN_FILENAME = re.compile(r"(\d{4})[/_-](\d{1,2})[/_-](\d{1,2})")
_DATE_IN_CONTENT  = re.compile(r"(\d{4})[/\-](\d{1,2})[/\-](\d{1,2})")

# ## or ### markdown headings, or **Bold:** alone on a line
_MD_SECTION_HDR = re.compile(
    r"^#{2,3}\s+(.*)"
    r"|\*\*([^*]+?)\*\*\s*:?\s*$",
    re.IGNORECASE,
)
# HTML heading tags: <h2>Content</h2> or <h3>Content</h3>
_HTML_HDR = re.compile(r"^<h[23]>(.*?)</h[23]>", re.IGNORECASE)
# Inline bold key-value: **Key:** value or **Key:** value (colon may be inside bold)
_INLINE_KV = re.compile(r"^\*\*([^*]+?)\*\*\s*:?\s+(.+)$")

# Section names that mean "Topics Discussed"
_TOPICS_ALIASES = re.compile(
    r"Topics?\s+Discussed|Key\s+Takeaways?|Agenda|Discussion",
    re.IGNORECASE,
)


def _extract_date_from_filename(stem: str) -> str:
    m = _DATE_IN_FILENAME.search(stem)
    if m:
        return f"{m.group(1)}-{m.group(2).zfill(2)}-{m.group(3).zfill(2)}"
    return ""


def _extract_date_from_content(lines: list[str]) -> str:
    for line in lines:
        # Look for YYYY/MM/DD or YYYY-MM-DD in content (e.g. **2025/09/25/...**)
        m = re.search(r"\b(\d{4})[/\-](\d{1,2})[/\-](\d{1,2})", line)
        if m and int(m.group(1)) >= 2020:   # sanity check: plausible year
            return f"{m.group(1)}-{m.group(2).zfill(2)}-{m.group(3).zfill(2)}"
    return ""


def _add_names(raw: str, attendees: list[str], space_split: bool = False):
    """Split a string of names and add each to attendees list.

    space_split=True: also split on spaces when no commas present
    (used for HTML headings like <h2>Present Emmaline Owen Priscilla</h2>).
    """
    raw = re.sub(r"\band\b", ",", raw, flags=re.IGNORECASE)
    if "," in raw:
        parts = raw.split(",")
    elif space_split:
        # Space-separated first names embedded in a heading
        parts = raw.strip().split()
    else:
        parts = [raw]
    for name in parts:
        name = name.strip()
        if name and len(name) < 50 and not name.startswith("http"):
            attendees.append(name)


def _parse_meeting_file(path: Path, meeting_type: str) -> dict:
    lines = _read_lines(path)
    attendees: list[str] = []
    topics: list[str] = []
    in_present = False
    in_topics = False

    for line in lines:
        original = line.strip()
        if not original:
            continue

        # ── 1. HTML headings: <h2>Content</h2> ───────────────────────────
        html_m = _HTML_HDR.match(original)
        if html_m:
            content = html_m.group(1).strip()
            if re.match(r"Present\b", content, re.IGNORECASE):
                in_present = True
                in_topics = False
                # Names may be embedded: "<h2>Present Emmaline Owen Priscilla</h2>"
                names_part = re.sub(r"^Present\s*:?\s*", "", content, flags=re.IGNORECASE)
                if names_part:
                    _add_names(names_part, attendees, space_split=True)
            elif _TOPICS_ALIASES.match(content):
                in_topics = True
                in_present = False
            else:
                in_present = False
                in_topics = False
            continue

        # Strip HTML tags for all remaining processing
        clean = re.sub(r"<[^>]+>", "", original).strip()
        if not clean:
            continue

        # ── 2. Inline key-value: **Present:** Names on same line ──────────
        kv_m = _INLINE_KV.match(clean)
        if kv_m:
            key   = kv_m.group(1).strip()
            value = kv_m.group(2).strip()
            if re.match(r"Present", key, re.IGNORECASE):
                in_present = False   # names are here, not on following lines
                in_topics  = False
                _add_names(value, attendees)
            elif _TOPICS_ALIASES.match(key):
                in_topics  = True
                in_present = False
            else:
                in_present = False
                in_topics  = False
            continue

        # ── 3. Markdown headings: ## / ### / **Bold:** alone ─────────────
        md_m = _MD_SECTION_HDR.match(clean)
        if md_m:
            sec = (md_m.group(1) or md_m.group(2) or "").strip().rstrip(":")
            in_present = bool(re.match(r"Present", sec, re.IGNORECASE))
            in_topics  = bool(_TOPICS_ALIASES.match(sec))
            continue

        # ── 4. Content lines ──────────────────────────────────────────────
        if in_present:
            if _is_list_bullet(clean):
                _add_names(_list_content(clean), attendees)
            else:
                _add_names(clean, attendees)

        elif in_topics:
            if _is_list_bullet(clean):
                item = _strip_md_emphasis(_list_content(clean))
            else:
                item = _strip_md_emphasis(clean)
            if item and not item.startswith("http") and len(item) > 5:
                topics.append(item)

    # Prefer date from filename; content date as fallback
    date = _extract_date_from_filename(path.stem) or _extract_date_from_content(lines)

    # Deduplicate attendees preserving order
    seen: set[str] = set()
    unique_attendees = [a for a in attendees if not (a in seen or seen.add(a))]

    return {
        "meeting_type": meeting_type,
        "meeting_date": date,
        "filename": path.name,
        "topics": "\n".join(topics),
        "attendees": ", ".join(unique_attendees),
    }


def _parse_meetings_in_folder(folder: Path, meeting_type: str) -> list[dict]:
    if not folder.exists():
        return []
    results = []
    for p in sorted(folder.iterdir()):
        if not p.is_file() or p.suffix.lower() != ".md":
            continue
        if "template" in p.stem.lower():
            continue
        results.append(_parse_meeting_file(p, meeting_type))
    return results


def _parse_all_meetings(repo_path: Path) -> list[dict]:
    base = repo_path / "MeetingMinutes"
    meetings = []
    meetings += _parse_meetings_in_folder(base / "Team", "team")
    meetings += _parse_meetings_in_folder(base / "ClientPartner", "client")
    meetings += _parse_meetings_in_folder(base / "Mentor", "mentor")
    return meetings


# ── Documentation (raw blobs) ─────────────────────────────────────────────────

def _parse_docs(repo_path: Path) -> dict[str, str]:
    docs = {}
    mappings = {
        "description":   repo_path / "ProjectDescription.md",
        "architecture":  repo_path / "Design" / "Architecture.md",
        "use_cases":     repo_path / "Design" / "UseCases.md",
        "domain_model":  repo_path / "Design" / "DomainModel.md",
        "user_doc":      repo_path / "Documentation" / "User.md",
        "dev_doc":       repo_path / "Documentation" / "Development.md",
        "deploy_doc":    repo_path / "Documentation" / "Deployment.md",
        "uat_doc":       repo_path / "Documentation" / "uat.md",
    }
    for key, path in mappings.items():
        if path.exists():
            content = _read_file(path)
            if content.strip():
                docs[key] = content
    return docs
