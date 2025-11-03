@echo off
REM CollabDocs Setup Script for Windows
REM This script sets up the development environment for CollabDocs

echo ==========================================
echo CollabDocs - Setup Script
echo ==========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo X Python is not installed. Please install Python 3.7 or higher.
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version') do set PYTHON_VERSION=%%i
echo [OK] Python found: %PYTHON_VERSION%
echo.

REM Create virtual environment if it doesn't exist
if not exist "venv\" (
    echo [*] Creating virtual environment...
    python -m venv venv
    echo [OK] Virtual environment created
) else (
    echo [OK] Virtual environment already exists
)
echo.

REM Activate virtual environment
echo [*] Activating virtual environment...
call venv\Scripts\activate.bat
echo [OK] Virtual environment activated
echo.

REM Upgrade pip
echo [*] Upgrading pip...
python -m pip install --upgrade pip >nul 2>&1
echo [OK] pip upgraded
echo.

REM Install dependencies
echo [*] Installing dependencies from requirements.txt...
pip install -r requirements.txt
if %errorlevel% equ 0 (
    echo [OK] Dependencies installed successfully
) else (
    echo [X] Failed to install dependencies
    exit /b 1
)
echo.

REM Create necessary directories
echo [*] Creating necessary directories...
if not exist "static\" mkdir static
if not exist "templates\" mkdir templates
echo [OK] Directories created
echo.

echo ==========================================
echo [OK] Setup completed successfully!
echo ==========================================
echo.
echo To start the application:
echo   1. Activate the virtual environment: venv\Scripts\activate.bat
echo   2. Run the application: python app.py
echo.
echo Or simply run: run_test.bat
echo.
pause
