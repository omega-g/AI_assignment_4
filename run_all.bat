@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ============================================================
echo   GridWorld RL Lab - Starting Backend and Frontend
echo ============================================================
echo.

:: Detect a working Python 3 executable
set "PYTHON_EXE="
if exist "C:\msys64\ucrt64\bin\python.exe" (
    set "PYTHON_EXE=C:\msys64\ucrt64\bin\python.exe"
) else (
    where python >nul 2>nul
    if %ERRORLEVEL%==0 (
        python -c "import sys; sys.exit(0)" >nul 2>nul
        if %ERRORLEVEL%==0 set "PYTHON_EXE=python"
    )
)
if not defined PYTHON_EXE (
    where py >nul 2>nul
    if %ERRORLEVEL%==0 (
        py -3 -c "import sys; sys.exit(0)" >nul 2>nul
        if %ERRORLEVEL%==0 set "PYTHON_EXE=py -3"
    )
)

if not defined PYTHON_EXE (
    echo [ERROR] No working Python 3 interpreter was found.
    echo Install Python 3.10+ or ensure C:\msys64\ucrt64\bin\python.exe exists.
    pause
    exit /b 1
)

:: Check npm
where npm.cmd >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [ERROR] npm.cmd was not found on PATH. Please install Node.js 18+.
    pause
    exit /b 1
)

:: Install frontend dependencies if missing
if not exist "frontend\node_modules" (
    echo [1/4] Installing frontend dependencies...
    call npm.cmd --prefix frontend install
    if %ERRORLEVEL% neq 0 (
        echo [ERROR] npm install failed.
        pause
        exit /b 1
    )
) else (
    echo [1/4] Frontend dependencies already installed.
)

:: Choose Next.js mode (--dev forces dev server; otherwise use built app if present)
set "NEXT_CMD=dev"
if /I not "%~1"=="--dev" (
    if exist "frontend\.next\BUILD_ID" (
        set "NEXT_CMD=start"
    )
)

echo [2/4] Starting Python MDP API on http://127.0.0.1:8000 ...
start "GridWorld MDP API (Port 8000)" /D "%~dp0" cmd /k "%PYTHON_EXE% api\server.py --host 127.0.0.1 --port 8000"

:: Brief pause so the API binds before the frontend requests /api/health
ping 127.0.0.1 -n 3 >nul

echo [3/4] Starting Next.js frontend (%NEXT_CMD%) on http://127.0.0.1:3000 ...
if "%NEXT_CMD%"=="start" (
    start "GridWorld RL Lab Frontend (Port 3000)" /D "%~dp0" cmd /k "npm.cmd --prefix frontend run start -- -H 127.0.0.1 -p 3000"
) else (
    start "GridWorld RL Lab Frontend (Port 3000)" /D "%~dp0" cmd /k "npm.cmd --prefix frontend run dev -- -H 127.0.0.1 -p 3000"
)

:: Wait briefly then open default browser
ping 127.0.0.1 -n 4 >nul
echo [4/4] Opening http://127.0.0.1:3000 in your browser...
start "" "http://127.0.0.1:3000"

echo.
echo Both servers are running in separate terminal windows:
echo   - Backend API : http://127.0.0.1:8000
echo   - Frontend UI : http://127.0.0.1:3000
echo.
echo Tip: Close those two windows (or press Ctrl+C in each) to stop them.
echo Tip: Run "run_all.bat --dev" to force Next.js dev mode with hot reload.
echo.
endlocal
