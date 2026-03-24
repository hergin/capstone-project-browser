"""
Capstone Project Browser
Entry point — initializes the database and launches the UI.
"""

from app.database.db import create_schema
from app.ui.main_window import MainWindow


def main():
    create_schema()
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
