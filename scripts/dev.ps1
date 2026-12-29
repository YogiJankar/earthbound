# Windows PowerShell launch script for EARTHBOUND (Phase 1)
$Root = Split-Path -Parent $PSScriptRoot

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\backend'; .\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\frontend'; npm run dev"
Write-Host "EARTHBOUND starting: Backend http://127.0.0.1:8000 | Frontend http://localhost:5173" -ForegroundColor Cyan
