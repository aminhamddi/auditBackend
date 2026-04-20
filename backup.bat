@echo off
REM =============================================================================
REM OEE Audit Backend - Backup Script
REM =============================================================================
REM This script creates a full backup of the OEE Audit database.
REM
REM Usage:
REM   backup.bat                    - Create backup with timestamp
REM   backup.bat custom_name         - Create backup with custom name
REM =============================================================================

setlocal enabledelayedexpansion

echo.
echo ==============================================================================
echo OEE AUDIT BACKEND - DATABASE BACKUP
echo ==============================================================================
echo.

REM Load environment variables
python -c "from app.config import settings" 2>nul
if errorlevel 1 (
    echo [ERROR] Failed to load configuration.
    exit /b 1
)

REM Get database credentials from config
for /f "tokens=1-5 delims=/@" %%a in ("%DATABASE_URL%") do (
    set "DB_USER=%%b"
    for /f "tokens=1 delims=:" %%p in ("%%b") do set "DB_USER=%%p"
)
for /f "tokens=2 delims=:" %%a in ("%DATABASE_URL%") do set "DB_PASS=%%a"
for /f "tokens=3 delims=@:" %%a in ("%DATABASE_URL%") do set "DB_HOST=%%a"
for /f "tokens=1 delims=:" %%a in ("%DB_HOST%") do set "DB_HOST=%%a"
for /f "tokens=4 delims=:/" %%a in ("%DATABASE_URL%") do set "DB_PORT=%%a"
for /f "tokens=5 delims=:/" %%a in ("%DATABASE_URL%") do set "DB_NAME=%%a"

REM Extract password (remove any trailing whitespace)
for /f "tokens=* delims= " %%a in ("%DB_PASS%") do set "DB_PASS=%%a"

REM Set backup filename
set "TIMESTAMP=%date:~-4%%date:~3,2%%date:~0,2%_%time:~0,2%%time:~3,2%%time:~6,2%"
set "TIMESTAMP=%TIMESTAMP: =0%"
set "BACKUP_DIR=%~dp0backups"

if "%1"=="" (
    set "BACKUP_NAME=oee_backup_%TIMESTAMP%"
) else (
    set "BACKUP_NAME=oee_backup_%1"
)

REM Create backup directory if not exists
if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

set "BACKUP_FILE=%BACKUP_DIR%\%BACKUP_NAME%.sql"

echo.
echo Creating backup...
echo   Database: %DB_NAME%
echo   Host: %DB_HOST%
echo   Output: %BACKUP_FILE%
echo.

REM Run pg_dump
pg_dump -h %DB_HOST% -p %DB_PORT% -U %DB_USER% -F c -b -v -f "%BACKUP_FILE%" %DB_NAME% 2>nul

if errorlevel 1 (
    echo.
    echo [ERROR] Backup failed.
    echo.
    echo Make sure:
    echo   1. PostgreSQL client tools are installed
    echo   2. pg_dump is in PATH
    echo   3. Database credentials are correct
    echo.
    exit /b 1
)

REM Get file size
for %%A in ("%BACKUP_FILE%") do set "SIZE=%%~zA"
set /a "SIZE_MB=%SIZE% / 1048576"

echo.
echo ==============================================================================
echo BACKUP COMPLETE
echo ==============================================================================
echo.
echo File: %BACKUP_FILE%
echo Size: %SIZE_MB% MB
echo.
echo To restore this backup:
echo   pg_restore -h %DB_HOST% -p %DB_PORT% -U %DB_USER% -d %DB_NAME% -c "%BACKUP_FILE%"
echo.
echo ==============================================================================

exit /b 0
