@echo off
title Analyst_MJ Launcher
echo Starting Analyst_MJ Backend (FastAPI on port 8000)...
start "Analyst_MJ Backend" cmd /k "cd /d %~dp0backend && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

timeout /t 2 /nobreak >nul
echo Starting Analyst_MJ Frontend (Web & Mobile on port 5173)...
start "Analyst_MJ Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo Analyst_MJ is starting!
echo   Web:    http://localhost:5173
echo   API:    http://localhost:8000/docs
echo   Mobile: Open http://^<YOUR-PC-IP^>:5173 on your phone (same Wi-Fi)
echo.
pause
