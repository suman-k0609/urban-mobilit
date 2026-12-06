@echo off
title Urban Mobility Launcher
echo.
echo  ================================================
echo    Urban Traffic Intelligence - Starting Up...
echo  ================================================
echo.

rem Check and initialize .env from .env.example if missing
if not exist "%~dp0backend\.env" (
    if exist "%~dp0backend\.env.example" (
        echo  [Setup] Initializing backend\.env from template...
        copy "%~dp0backend\.env.example" "%~dp0backend\.env" >nul
    )
)

echo  [1/3] Starting Backend (FastAPI on port 8000)...
start "Urban Mobility - Backend" cmd /k "cd /d "%~dp0backend" && python -m uvicorn main:app --reload --port 8000"

echo  [2/3] Waiting for backend to initialize...
timeout /t 4 /nobreak >nul

echo  [3/3] Starting Frontend (Vite on port 5173)...
start "Urban Mobility - Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo  Waiting for frontend to initialize...
timeout /t 5 /nobreak >nul

echo.
echo  Opening browser at http://localhost:5173 ...
start http://localhost:5173

echo.
echo  Both servers are running!
echo  - Backend : http://localhost:8000
echo  - Frontend : http://localhost:5173
echo  - API Docs : http://localhost:8000/docs
echo.
echo  Close the two server windows to stop the app.
pause
