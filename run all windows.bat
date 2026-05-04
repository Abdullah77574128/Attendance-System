@echo off
setlocal

set "PROJECT_DIR=%~dp0"
set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"
set "BACKEND_VENV=%PROJECT_DIR%\.venv-win"

if /i "%~1"=="terminal" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_DIR%\run-all-windows.ps1"
  exit /b %errorlevel%
)

if /i "%~1"=="--terminal" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_DIR%\run-all-windows.ps1"
  exit /b %errorlevel%
)

echo Starting Windows-native backend and frontend from:
echo %PROJECT_DIR%
echo.
echo Note: the Python backend is most reliable on Python 3.10 or 3.11 for InsightFace.
echo This launcher creates the backend virtual environment with Python 3.11 when needed.
echo.

if not exist "%BACKEND_VENV%\Scripts\python.exe" (
  echo Creating Windows virtual environment...
  where uv >nul 2>nul
  if not errorlevel 1 (
    uv venv --python 3.11 "%BACKEND_VENV%"
    if errorlevel 1 goto :fail
    call "%BACKEND_VENV%\Scripts\python.exe" -m ensurepip --upgrade
    if errorlevel 1 goto :fail
  ) else (
    py -3.11 -m venv "%BACKEND_VENV%"
    if errorlevel 1 goto :python_fail
  )
)

echo Installing backend dependencies...
call "%BACKEND_VENV%\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail
call "%BACKEND_VENV%\Scripts\python.exe" -m pip install -r "%PROJECT_DIR%\requirements.txt"
if errorlevel 1 goto :fail

echo Installing frontend dependencies...
cd /d "%PROJECT_DIR%\frontend"
call npm install
if errorlevel 1 goto :fail

cd /d "%PROJECT_DIR%"
start "Attendance Backend (Windows)" cmd /k "cd /d \"%PROJECT_DIR%\" && call \"%BACKEND_VENV%\Scripts\activate.bat\" && python run.py"
start "Attendance Frontend (Windows)" cmd /k "cd /d \"%PROJECT_DIR%\frontend\" && npm run dev -- --host 0.0.0.0"

echo Backend window started.
echo Frontend window started.
echo.
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:5173
echo.
echo Terminal mode:
echo   .\run-all-windows.ps1
echo   or: "run all windows.bat" terminal
goto :eof

:fail
echo.
echo Startup failed. If backend dependency install failed, install Python 3.10 or 3.11 on Windows and rerun this file.
exit /b 1

:python_fail
echo.
echo Startup failed because Python 3.11 was not found.
echo Install Python 3.10/3.11 or install uv, then rerun this file.
exit /b 1
