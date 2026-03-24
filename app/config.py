from pathlib import Path

# Root of the Python project (capstone-project-browser/)
BASE_DIR = Path(__file__).resolve().parent.parent

# All persistent data lives under data/
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "capstone.db"
REPOS_DIR = DATA_DIR / "repos"

# Ensure directories exist at import time
DATA_DIR.mkdir(exist_ok=True)
REPOS_DIR.mkdir(exist_ok=True)

# UI constants
WINDOW_TITLE = "Capstone Project Browser"
WINDOW_SIZE = "1200x740"
SIDEBAR_WIDTH = 230
