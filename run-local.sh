#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Creato .env da .env.example."
  echo "Apri .env e sostituisci NANZIOW_ADMIN_TOKEN con un segreto casuale lungo."
  echo "Poi esegui di nuovo ./run-local.sh."
  exit 1
fi

if grep -q 'replace-with-a-long-random-secret' .env; then
  echo "ERRORE: modifica NANZIOW_ADMIN_TOKEN nel file .env prima di avviare."
  exit 1
fi

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r backend/requirements.txt

cd backend
exec ../.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
