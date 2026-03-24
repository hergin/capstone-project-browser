# Capstone Project Browser

A local desktop application for browsing and tracking capstone project repositories. Built with Python and CustomTkinter.

---

## Requirements

- Python 3.10 or higher
- Git installed and available on your system PATH
- Git credentials configured for any private repositories

---

## Setup (Windows)

### 1. Create and activate a virtual environment

Open a terminal (Command Prompt or PowerShell) in the project folder:

```bat
python -m venv venv
venv\Scripts\activate
```

You should see `(venv)` appear at the start of your prompt.

### 2. Install dependencies

```bat
pip install -r requirements.txt
```

### 3. Run the app

```bat
python main.py
```

---

## Quick start (using the helper scripts)

Two batch scripts are provided for convenience:

| Script | What it does |
|---|---|
| `setup.bat` | Creates the virtual environment and installs dependencies |
| `run.bat` | Activates the venv and launches the app |

**First time:**
```bat
setup.bat
```

**Every time after:**
```bat
run.bat
```

---

## How to use

### Adding a repository

1. Click **+ Add** in the sidebar.
2. Paste the GitHub URL (e.g. `https://github.com/user/repo`).
3. Optionally enter a display name.
4. Click **Add & Sync** to clone it immediately, or **Add Only** to add it without syncing.

### Syncing a repository

- **Single repo:** Select it in the sidebar, then click **Sync**.
- **All repos:** Click **Sync All** in the top-right corner.

Syncing clones the repository (first time) or pulls the latest changes (subsequent times), then parses the content into the local database. This may take a few seconds per repo depending on your internet connection.

The status dot next to each repo name indicates sync state:

| Color | Meaning |
|---|---|
| Gray | Never synced |
| Yellow | Sync in progress |
| Green | Last sync successful |
| Red | Last sync failed |

### Removing a repository

Select a repo in the sidebar and click **Remove**. This removes it from the database only — the local clone in `data/repos/` is not deleted.

### Browsing project info

Select a synced repository and use the four tabs:

- **Overview** — Project name, summary, team members, client partner, last synced time.
- **Design** — Functional and non-functional requirements, tech stack by category, use cases (raw markdown view).
- **Meetings** — Meeting counts and latest dates for Team, Client Partner, and Mentor meetings. Each meeting is expandable to show attendees and topics.
- **Docs** — Previews of project documentation files (description, user guide, dev guide, deployment, UAT, architecture, domain model). Presentations (PDF) can be opened directly.

---

## Project structure

```
capstone-project-browser/
├── main.py                  # Entry point
├── requirements.txt         # Python dependencies
├── setup.bat                # One-time setup script (Windows)
├── run.bat                  # Launch script (Windows)
├── README.md
├── app/
│   ├── config.py            # Paths and window settings
│   ├── database/
│   │   ├── db.py            # SQLite connection and schema
│   │   └── queries.py       # All database queries
│   ├── services/
│   │   ├── sync_service.py  # Git clone/pull logic
│   │   └── parser_service.py # Markdown parsing for repo content
│   └── ui/
│       ├── main_window.py
│       ├── sidebar.py
│       ├── add_repo_dialog.py
│       └── tabs/
│           ├── overview_tab.py
│           ├── design_tab.py
│           ├── meetings_tab.py
│           └── docs_tab.py
└── data/                    # Auto-created on first run
    ├── capstone.db          # SQLite database
    └── repos/               # Cloned repositories
```

---

## Data storage

All data is stored locally inside the `data/` folder:

- `data/capstone.db` — SQLite database storing repo metadata, team members, requirements, tech stack, meeting records, and cached document content.
- `data/repos/` — Local git clones of each repository.

The `data/` folder is not tracked by git (see `.gitignore`).

---

## Expected repository structure

The app is designed for capstone repos that follow this folder layout:

```
repo/
├── README.md                       # Project name, team, client info
├── ProjectDescription.md
├── Design/
│   ├── Requirements.md
│   ├── TechStack.md
│   ├── UseCases.md
│   ├── Architecture.md
│   └── DomainModel.md
├── Discovery/
├── Documentation/
│   ├── User.md
│   ├── Development.md
│   ├── Deployment.md
│   └── uat.md
├── MeetingMinutes/
│   ├── Team/                       # Dated .md files
│   ├── ClientPartner/              # Dated .md files
│   └── Mentor/                     # Optional
└── Presentations/
    ├── DesignDay.pdf
    ├── IterationDay_1.pdf
    └── IterationDay_2.pdf
```

The parser is tolerant of missing folders and files — it logs warnings rather than crashing.

---

## Troubleshooting

**Sync fails with a git authentication error**
Make sure your git credentials are configured for the repository. For GitHub, you can use the [Git Credential Manager](https://github.com/git-ecosystem/git-credential-manager) or SSH keys.

**App window doesn't appear**
Ensure you are running inside the virtual environment (`venv\Scripts\activate`) and that `customtkinter` is installed.

**Requirements or team members show as empty after sync**
The repo's markdown files may use a formatting style not yet handled by the parser. Check the console output for warnings, and feel free to open an issue.
