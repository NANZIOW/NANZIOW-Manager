@echo off
setlocal
cd /d "%~dp0"

if not exist .env (
  copy .env.example .env >nul
  echo Created .env from .env.example.
  echo Edit .env and replace NANZIOW_ADMIN_TOKEN with a long random secret.
  echo Then run run-local.bat again.
  pause
  exit /b 1
)

findstr /C:"replace-with-a-long-random-secret" .env >nul
if not errorlevel 1 (
  echo ERROR: edit NANZIOW_ADMIN_TOKEN in .env before starting.
  pause
  exit /b 1
)

if not exist .venv\Scripts\python.exe py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
