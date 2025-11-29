@echo off
REM Windows validation script for Kite Trading Application
REM This script checks if all required files are present

echo ================================
echo Kite Trading Application Setup
echo ================================
echo.

REM Check if all required files exist
echo Checking required files...

set "missing_files="

if not exist "app.py" (
    echo [ERROR] app.py not found
    set "missing_files=1"
) else (
    echo [OK] app.py found
)

if not exist "requirements.txt" (
    echo [ERROR] requirements.txt not found
    set "missing_files=1"
) else (
    echo [OK] requirements.txt found
)

if not exist ".env" (
    echo [ERROR] .env not found
    set "missing_files=1"
) else (
    echo [OK] .env found
)

if not exist "database_schema.sql" (
    echo [ERROR] database_schema.sql not found
    set "missing_files=1"
) else (
    echo [OK] database_schema.sql found
)

if not exist "apache_config.conf" (
    echo [ERROR] apache_config.conf not found
    set "missing_files=1"
) else (
    echo [OK] apache_config.conf found
)

if not exist "kite_app.service" (
    echo [ERROR] kite_app.service not found
    set "missing_files=1"
) else (
    echo [OK] kite_app.service found
)

if not exist "setup.sh" (
    echo [ERROR] setup.sh not found
    set "missing_files=1"
) else (
    echo [OK] setup.sh found
)

if not exist "db_utils.py" (
    echo [ERROR] db_utils.py not found
    set "missing_files=1"
) else (
    echo [OK] db_utils.py found
)

if not exist "analysis.py" (
    echo [ERROR] analysis.py not found
    set "missing_files=1"
) else (
    echo [OK] analysis.py found
)

if not exist "README.md" (
    echo [ERROR] README.md not found
    set "missing_files=1"
) else (
    echo [OK] README.md found
)

echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% == 0 (
    echo [OK] Python is installed
    python --version
) else (
    echo [ERROR] Python is not installed or not in PATH
)

echo.

REM Summary
if defined missing_files (
    echo [ERROR] Some required files are missing!
    echo Please ensure all files are properly created.
) else (
    echo [SUCCESS] All required files are present!
    echo.
    echo Next steps for Ubuntu deployment:
    echo 1. Transfer all files to your Ubuntu server
    echo 2. Run: chmod +x setup.sh
    echo 3. Run: ./setup.sh
    echo 4. Configure your .env file with actual credentials
    echo 5. Visit your domain and authenticate
)

echo.
echo Configuration files created:
echo - Flask application (app.py)
echo - Database schema (database_schema.sql)
echo - Apache configuration (apache_config.conf)
echo - Systemd service (kite_app.service)
echo - Python dependencies (requirements.txt)
echo - Environment template (.env)
echo - Setup script (setup.sh)
echo - Database utilities (db_utils.py)
echo - Analysis tools (analysis.py)
echo - Documentation (README.md)
echo - Setup commands (SETUP_COMMANDS.md)
echo.

pause
