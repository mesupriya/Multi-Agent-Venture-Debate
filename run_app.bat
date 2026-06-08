@echo off
echo ========================================================
echo Starting Devil's Advocate AI (Backend + Frontend)
echo ========================================================

:: Get script directory
set "SCRIPT_DIR=%~dp0"

:: Start FastAPI Backend in a new window
echo Starting Backend Server on http://localhost:8000...
start "Devil's Advocate Backend" cmd /k "cd /d %SCRIPT_DIR% && python app/main.py"

:: Wait 2 seconds for backend initialization
timeout /t 2 /nobreak >nul

:: Start Vite Frontend in a new window
echo Starting Frontend Dev Server on http://localhost:5173...
start "Devil's Advocate Frontend" cmd /k "cd /d %SCRIPT_DIR%\frontend && npm run dev"

echo.
echo ========================================================
echo Backend is running at:  http://localhost:8000
echo Frontend is running at: http://localhost:5173
echo ========================================================
echo.
pause
