@echo off
REM =============================================================================
REM OEE Audit Backend - Deployment Script
REM =============================================================================
REM This script deploys the complete OEE Audit system to production.
REM Usage:
REM   deploy.bat           - Run full deployment
REM   deploy.bat --reset  - Reset database (WARNING: deletes all data)
REM =============================================================================
REM NOTE: For manual IT deployment, use:
REM   python setup_production.py
REM =============================================================================

echo.
echo ==============================================================================
echo OEE AUDIT BACKEND - DEPLOYMENT
echo ==============================================================================
echo.

REM Run unified setup script
python setup_production.py %1
exit /b %ERRORLEVEL%
