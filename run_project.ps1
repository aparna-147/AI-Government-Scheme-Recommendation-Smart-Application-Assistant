$ErrorActionPreference = "Stop"
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Host "Install Python 3.11+ from https://www.python.org/downloads/ and run this script again." -ForegroundColor Yellow
    exit 1
}
if (-not (Test-Path .venv)) { py -3 -m venv .venv }
& .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Start-Process powershell -ArgumentList "-NoExit", "-Command", ".\.venv\Scripts\Activate.ps1; uvicorn backend.main:app --reload"
Start-Sleep -Seconds 3
Start-Process "http://localhost:8501"
streamlit run frontend/app.py
