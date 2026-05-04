@echo off
setlocal

set "PROJECT_DIR=%~dp0"
set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"

echo Starting backend and frontend from:
echo %PROJECT_DIR%
echo.

start "Attendance Backend" cmd /k wsl bash -lc "cd \"$(wslpath '%PROJECT_DIR%')\" && source .venv/bin/activate && python run.py"
start "Attendance Frontend" cmd /k wsl bash -lc "cd \"$(wslpath '%PROJECT_DIR%/frontend')\" && npm run dev -- --host 0.0.0.0"

echo Backend window started.
echo Frontend window started.
echo.
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:5173

endlocal
