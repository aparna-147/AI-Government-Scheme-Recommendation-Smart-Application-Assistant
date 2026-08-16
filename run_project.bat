@echo off
setlocal
where py >nul 2>nul
if errorlevel 1 (
  echo Python 3.11 or newer is required. Install it from https://www.python.org/downloads/ and run this file again.
  pause
  exit /b 1
)
if not exist .venv py -3 -m venv .venv
call .venv\Scripts\activate.bat
pip install -r requirements.txt
start "Scheme Sathi API" cmd /k "call .venv\Scripts\activate.bat ^&^& uvicorn backend.main:app --reload"
timeout /t 3 /nobreak >nul
start "Scheme Sathi" http://localhost:8501
streamlit run frontend/app.py
