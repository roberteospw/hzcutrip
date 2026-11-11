@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"

set "BACKEND_DIR=%~dp0..\backend"
set "FRONTEND_DIR=%~dp0..\frontend"

echo ==========================================
echo   TongPin Travel Companion - Quick Start
echo ==========================================
echo.

where python >nul 2>&1
if errorlevel 1 goto no_python
where npm >nul 2>&1
if errorlevel 1 goto no_node

set "BACKEND_RUNNING="
netstat -ano | findstr "LISTENING" | findstr ":8000 " >nul
if not errorlevel 1 set "BACKEND_RUNNING=1"

set "FRONTEND_RUNNING="
netstat -ano | findstr "LISTENING" | findstr ":5173 " >nul
if not errorlevel 1 set "FRONTEND_RUNNING=1"

if defined BACKEND_RUNNING goto backend_ready
echo [1/3] Checking backend dependencies ...
python -c "import fastapi, uvicorn, sqlalchemy, multipart" >nul 2>&1
if not errorlevel 1 goto backend_deps_ok
echo       Installing backend dependencies (first run) ...
python -m pip install -r "%BACKEND_DIR%\requirements.txt"
if errorlevel 1 goto backend_install_failed
:backend_deps_ok
echo       Starting backend on http://127.0.0.1:8000 ...
start "TongPin Backend" powershell -NoExit -Command "Set-Location -LiteralPath '%BACKEND_DIR%'; python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
goto frontend_check
:backend_ready
echo [1/3] Backend already running on port 8000, skipped.

:frontend_check
if defined FRONTEND_RUNNING goto frontend_ready
echo [2/3] Checking frontend dependencies ...
if exist "%FRONTEND_DIR%\node_modules" goto frontend_deps_ok
echo       Installing frontend dependencies (first run, may take a while) ...
pushd "%FRONTEND_DIR%"
call npm install
popd
if errorlevel 1 goto frontend_install_failed
:frontend_deps_ok
echo       Starting frontend on http://127.0.0.1:5173 ...
start "TongPin Frontend" powershell -NoExit -Command "Set-Location -LiteralPath '%FRONTEND_DIR%'; npm run dev"
goto open_browser
:frontend_ready
echo [2/3] Frontend already running on port 5173, skipped.

:open_browser
echo [3/3] Waiting for services and opening browser ...
if not defined FRONTEND_RUNNING ping -n 9 127.0.0.1 >nul
start "" "http://127.0.0.1:5173"

echo.
echo Ready: http://127.0.0.1:5173   API docs: http://127.0.0.1:8000/docs
echo Demo accounts: 20230001 / 123456, 20230002 / 123456, admin / admin123
echo Close the two opened terminal windows to stop the services.
goto end

:no_python
echo [ERROR] Python not found. Install Python 3.10+ and add it to PATH.
pause
exit /b 1

:no_node
echo [ERROR] npm not found. Install Node.js 18+.
pause
exit /b 1

:backend_install_failed
echo [ERROR] Failed to install backend dependencies.
pause
exit /b 1

:frontend_install_failed
echo [ERROR] Failed to install frontend dependencies.
pause
exit /b 1

:end
endlocal
