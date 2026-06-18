@echo off
setlocal enabledelayedexpansion

REM Databricks Multi-Agent Chat Setup Script for Windows
REM This script helps set up both frontend and backend components

echo 🚀 Databricks Multi-Agent Chat Setup Script
echo ==========================================
echo.

REM Check Python
echo [INFO] Checking prerequisites...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is required but not found. Please install Python 3.10 or higher.
    pause
    exit /b 1
) else (
    for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
    echo [SUCCESS] Python found: !PYTHON_VERSION!
)

REM Check Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is required but not found. Please install Node.js 16 or higher.
    pause
    exit /b 1
) else (
    for /f %%i in ('node --version') do set NODE_VERSION=%%i
    echo [SUCCESS] Node.js found: !NODE_VERSION!
)

REM Check npm
npm --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm is required but not found.
    pause
    exit /b 1
) else (
    for /f %%i in ('npm --version') do set NPM_VERSION=%%i
    echo [SUCCESS] npm found: !NPM_VERSION!
)

echo.
echo This script will help you set up Databricks Multi-Agent Chat.
echo It will install dependencies for both frontend and backend.
echo.

set /p "CONTINUE=Continue with setup? (y/N): "
if /i not "%CONTINUE%"=="y" (
    echo Setup cancelled.
    pause
    exit /b 0
)

echo.
echo What would you like to set up?
echo 1) Both frontend and backend (recommended)
echo 2) Backend only
echo 3) Frontend only
echo.

set /p "CHOICE=Enter your choice (1-3): "

if "%CHOICE%"=="1" goto setup_both
if "%CHOICE%"=="2" goto setup_backend
if "%CHOICE%"=="3" goto setup_frontend

echo [ERROR] Invalid choice. Exiting.
pause
exit /b 1

:setup_both
call :setup_backend_func
call :setup_frontend_func
goto show_next_steps

:setup_backend
call :setup_backend_func
goto show_next_steps

:setup_frontend
call :setup_frontend_func
goto show_next_steps

:setup_backend_func
echo [INFO] Setting up backend...
cd backend

echo [INFO] Creating Python virtual environment...
python -m venv venv

echo [INFO] Activating virtual environment...
call venv\Scripts\activate.bat

echo [INFO] Installing Python dependencies...
pip install -r requirements.txt

echo [SUCCESS] Backend dependencies installed!

echo [INFO] Running environment configuration...
python setup_env.py

cd ..
echo.
exit /b 0

:setup_frontend_func
echo [INFO] Setting up frontend...
cd frontend

echo [INFO] Installing Node.js dependencies...
npm install

echo [SUCCESS] Frontend dependencies installed!

cd ..
echo.
exit /b 0

:show_next_steps
echo.
echo [SUCCESS] Setup completed!
echo.
echo Next steps:
echo.
echo 1. Configure or review your Databricks workspace, model serving,
echo    embedding, and Vector Search settings in backend\.env
echo.
echo 2. Start the backend server:
echo    cd backend
echo    venv\Scripts\activate.bat
echo    uvicorn main:app --reload
echo.
echo 3. Start the frontend (in a new command prompt):
echo    cd frontend
echo    npm start
echo.
echo 4. Open your browser to http://localhost:3000
echo.
echo [INFO] Happy chatting! 🎉
echo.

pause
