@echo off
REM Daily Kite Token Check Script
REM Run this every morning at 9:00 AM

echo =====================================
echo     KITE TOKEN DAILY CHECK
echo =====================================
echo.
echo Time: %date% %time%
echo.

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python not found in PATH
    echo Please install Python or add it to PATH
    pause
    exit /b 1
)

echo Checking Kite access token status...
echo.

REM Run the token check script
python check_token.py

echo.
echo =====================================
echo If token needed, visit:
echo https://vijayanandpremnath.cloud/login
echo =====================================
echo.

pause
