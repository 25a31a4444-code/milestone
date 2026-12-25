@echo off
title MILESTONE Launcher
echo Starting MILESTONE Backend (http://127.0.0.1:8000) and Frontend (http://localhost:5173)...
start "MILESTONE Backend" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
timeout /t 2 /nobreak >nul
start "MILESTONE Frontend" cmd /k "cd /d "%~dp0frontend" && npm.cmd run dev -- --host 127.0.0.1 --port 5173"
timeout /t 3 /nobreak >nul
start http://localhost:5173/
