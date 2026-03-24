@echo off

:: Check venv exists
if not exist venv (
    echo Virtual environment not found. Please run setup.bat first.
    pause
    exit /b 1
)

:: Activate venv and run
call venv\Scripts\activate.bat
python main.py
