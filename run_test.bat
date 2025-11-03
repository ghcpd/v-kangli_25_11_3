@echo off
REM CollabDocs Test Runner for Windows
REM This script runs automated tests and generates a test report

echo ==========================================
echo CollabDocs - Automated Test Suite
echo ==========================================
echo.

REM Test report file
set REPORT_FILE=test_report_%date:~-4,4%%date:~-10,2%%date:~-7,2%_%time:~0,2%%time:~3,2%%time:~6,2%.txt
set REPORT_FILE=%REPORT_FILE: =0%

REM Function to log results
echo ========================================== > %REPORT_FILE%
echo CollabDocs - Test Report >> %REPORT_FILE%
echo Date: %date% %time% >> %REPORT_FILE%
echo ========================================== >> %REPORT_FILE%
echo. >> %REPORT_FILE%

REM Check if virtual environment exists
if not exist "venv\" (
    echo [!] Virtual environment not found. Running setup...
    call setup.bat
    if %errorlevel% neq 0 (
        echo [X] Setup failed
        exit /b 1
    )
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Test 1: Check Python dependencies
echo Test 1: Checking Python Dependencies >> %REPORT_FILE%
echo --------------------------------------- >> %REPORT_FILE%

set TEST1_PASS=1

pip list | findstr /C:"Flask" >nul
if %errorlevel% equ 0 (
    echo [OK] Flask installed
    echo [OK] Flask installed >> %REPORT_FILE%
) else (
    echo [X] Flask not installed
    echo [X] Flask not installed >> %REPORT_FILE%
    set TEST1_PASS=0
)

pip list | findstr /C:"Flask-SocketIO" >nul
if %errorlevel% equ 0 (
    echo [OK] Flask-SocketIO installed
    echo [OK] Flask-SocketIO installed >> %REPORT_FILE%
) else (
    echo [X] Flask-SocketIO not installed
    echo [X] Flask-SocketIO not installed >> %REPORT_FILE%
    set TEST1_PASS=0
)

pip list | findstr /C:"Flask-Login" >nul
if %errorlevel% equ 0 (
    echo [OK] Flask-Login installed
    echo [OK] Flask-Login installed >> %REPORT_FILE%
) else (
    echo [X] Flask-Login not installed
    echo [X] Flask-Login not installed >> %REPORT_FILE%
    set TEST1_PASS=0
)
echo. >> %REPORT_FILE%

REM Test 2: Check file structure
echo.
echo Test 2: Checking File Structure
echo Test 2: Checking File Structure >> %REPORT_FILE%
echo --------------------------------------- >> %REPORT_FILE%

set FILE_TEST_PASS=1

if exist "app.py" (
    echo [OK] app.py exists
    echo [OK] app.py exists >> %REPORT_FILE%
) else (
    echo [X] app.py missing
    echo [X] app.py missing >> %REPORT_FILE%
    set FILE_TEST_PASS=0
)

if exist "requirements.txt" (
    echo [OK] requirements.txt exists
    echo [OK] requirements.txt exists >> %REPORT_FILE%
) else (
    echo [X] requirements.txt missing
    echo [X] requirements.txt missing >> %REPORT_FILE%
    set FILE_TEST_PASS=0
)

if exist "templates\index.html" (
    echo [OK] templates\index.html exists
    echo [OK] templates\index.html exists >> %REPORT_FILE%
) else (
    echo [X] templates\index.html missing
    echo [X] templates\index.html missing >> %REPORT_FILE%
    set FILE_TEST_PASS=0
)

if exist "templates\login.html" (
    echo [OK] templates\login.html exists
    echo [OK] templates\login.html exists >> %REPORT_FILE%
) else (
    echo [X] templates\login.html missing
    echo [X] templates\login.html missing >> %REPORT_FILE%
    set FILE_TEST_PASS=0
)

if exist "templates\register.html" (
    echo [OK] templates\register.html exists
    echo [OK] templates\register.html exists >> %REPORT_FILE%
) else (
    echo [X] templates\register.html missing
    echo [X] templates\register.html missing >> %REPORT_FILE%
    set FILE_TEST_PASS=0
)

if exist "static\client.js" (
    echo [OK] static\client.js exists
    echo [OK] static\client.js exists >> %REPORT_FILE%
) else (
    echo [X] static\client.js missing
    echo [X] static\client.js missing >> %REPORT_FILE%
    set FILE_TEST_PASS=0
)
echo. >> %REPORT_FILE%

REM Test 3: Code quality checks
echo.
echo Test 3: Code Quality Checks
echo Test 3: Code Quality Checks >> %REPORT_FILE%
echo --------------------------------------- >> %REPORT_FILE%

python -m py_compile app.py >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] app.py syntax valid
    echo [OK] app.py syntax valid >> %REPORT_FILE%
    set SYNTAX_TEST_PASS=1
) else (
    echo [X] app.py has syntax errors
    echo [X] app.py has syntax errors >> %REPORT_FILE%
    set SYNTAX_TEST_PASS=0
)
echo. >> %REPORT_FILE%

REM Test 4: Start server briefly and check
echo.
echo Test 4: Testing Server Startup
echo Test 4: Testing Server Startup >> %REPORT_FILE%
echo --------------------------------------- >> %REPORT_FILE%

echo [*] Starting server for testing...
echo [*] Starting server for testing... >> %REPORT_FILE%

start /B python app.py > server.log 2>&1

REM Wait for server to start
timeout /t 5 /nobreak >nul

REM Check if Python process is running
tasklist /FI "IMAGENAME eq python.exe" 2>NUL | find /I /N "python.exe">NUL
if %errorlevel% equ 0 (
    echo [OK] Server started successfully
    echo [OK] Server started successfully >> %REPORT_FILE%
    set ENDPOINT_TEST_PASS=1
    
    REM Kill the server
    for /f "tokens=2" %%a in ('tasklist /FI "IMAGENAME eq python.exe" /NH') do (
        taskkill /PID %%a /F >nul 2>&1
        goto :killed
    )
    :killed
    echo [OK] Server stopped
    echo [OK] Server stopped >> %REPORT_FILE%
) else (
    echo [X] Server failed to start
    echo [X] Server failed to start >> %REPORT_FILE%
    set ENDPOINT_TEST_PASS=0
)
echo. >> %REPORT_FILE%

REM Summary
echo.
echo ==========================================
echo Test Summary
echo ==========================================
echo ========================================== >> %REPORT_FILE%
echo Test Summary >> %REPORT_FILE%
echo ========================================== >> %REPORT_FILE%

set TOTAL_TESTS=4
set PASSED_TESTS=0

if %TEST1_PASS%==1 (
    echo [OK] Dependencies Test: PASSED
    echo [OK] Dependencies Test: PASSED >> %REPORT_FILE%
    set /a PASSED_TESTS+=1
) else (
    echo [X] Dependencies Test: FAILED
    echo [X] Dependencies Test: FAILED >> %REPORT_FILE%
)

if %FILE_TEST_PASS%==1 (
    echo [OK] File Structure Test: PASSED
    echo [OK] File Structure Test: PASSED >> %REPORT_FILE%
    set /a PASSED_TESTS+=1
) else (
    echo [X] File Structure Test: FAILED
    echo [X] File Structure Test: FAILED >> %REPORT_FILE%
)

if %SYNTAX_TEST_PASS%==1 (
    echo [OK] Code Quality Test: PASSED
    echo [OK] Code Quality Test: PASSED >> %REPORT_FILE%
    set /a PASSED_TESTS+=1
) else (
    echo [X] Code Quality Test: FAILED
    echo [X] Code Quality Test: FAILED >> %REPORT_FILE%
)

if %ENDPOINT_TEST_PASS%==1 (
    echo [OK] Server Startup Test: PASSED
    echo [OK] Server Startup Test: PASSED >> %REPORT_FILE%
    set /a PASSED_TESTS+=1
) else (
    echo [X] Server Startup Test: FAILED
    echo [X] Server Startup Test: FAILED >> %REPORT_FILE%
)

echo.
echo Total Tests: %TOTAL_TESTS%
echo Passed: %PASSED_TESTS%
echo Total Tests: %TOTAL_TESTS% >> %REPORT_FILE%
echo Passed: %PASSED_TESTS% >> %REPORT_FILE%
echo. >> %REPORT_FILE%

if %PASSED_TESTS%==%TOTAL_TESTS% (
    echo [OK] ALL TESTS PASSED!
    echo [OK] ALL TESTS PASSED! >> %REPORT_FILE%
) else (
    echo [!] SOME TESTS FAILED
    echo [!] SOME TESTS FAILED >> %REPORT_FILE%
)

echo.
echo ==========================================
echo Test report saved to: %REPORT_FILE%
echo ==========================================
echo ========================================== >> %REPORT_FILE%
echo Test report saved to: %REPORT_FILE% >> %REPORT_FILE%
echo ========================================== >> %REPORT_FILE%

echo.
echo Test report saved to: %REPORT_FILE%
echo.

REM Ask if user wants to start the application
set /p START_APP="Do you want to start the application now? (y/n): "
if /i "%START_APP%"=="y" (
    echo.
    echo Starting CollabDocs...
    echo Access at: http://localhost:5000
    echo Press Ctrl+C to stop
    echo.
    python app.py
)
