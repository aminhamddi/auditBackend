@echo off
REM =============================================================================
REM OEE Audit Backend - Deployment Script
REM =============================================================================
REM This script deploys the complete OEE Audit system to production.
REM It creates the database, tables, seed data, and runs all necessary migrations.
REM
REM Usage:
REM   deploy.bat           - Run full deployment
REM   deploy.bat --reset   - Reset database (WARNING: deletes all data)
REM =============================================================================

setlocal enabledelayedexpansion

echo.
echo ==============================================================================
echo OEE AUDIT BACKEND - DEPLOYMENT SCRIPT
echo ==============================================================================
echo.

REM Check if running in reset mode
set "RESET_MODE="
if "%1"=="--reset" (
    set "RESET_MODE=1"
    echo [WARNING] RESET MODE ACTIVATED - All data will be lost!
    echo.
    set /p CONFIRM="Type 'RESET' to confirm: "
    if not "!CONFIRM!"=="RESET" (
        echo Deployment cancelled.
        exit /b 1
    )
)

REM ==============================================================================
REM STEP 1: Check Environment Variables
REM ==============================================================================
echo.
echo [STEP 1/6] Checking environment variables...
echo ------------------------------------------------------------------------------

python -c "from app.config import settings" 2>nul
if errorlevel 1 (
    echo [ERROR] Failed to load configuration.
    echo         Please ensure .env file exists with all required variables.
    echo         See .env.example for required fields.
    exit /b 1
)
echo [OK] Environment variables loaded successfully.

REM ==============================================================================
REM STEP 2: Create Database
REM ==============================================================================
echo.
echo [STEP 2/6] Creating database...
echo ------------------------------------------------------------------------------
python create_database.py
if errorlevel 1 (
    echo [ERROR] Failed to create database.
    exit /b 1
)
echo [OK] Database ready.

REM ==============================================================================
REM STEP 3: Create Tables
REM ==============================================================================
echo.
echo [STEP 3/6] Creating database tables...
echo ------------------------------------------------------------------------------

if defined RESET_MODE (
    echo [INFO] Reset mode: Dropping existing tables...
    python -c "from app.database import engine; from sqlalchemy import text; 
               with engine.connect() as c: 
                   c.execute(text('DROP TABLE IF EXISTS question_services CASCADE'))
                   c.execute(text('DROP TABLE IF EXISTS actions_correctives CASCADE'))
                   c.execute(text('DROP TABLE IF EXISTS reponses CASCADE'))
                   c.execute(text('DROP TABLE IF EXISTS audits CASCADE'))
                   c.execute(text('DROP TABLE IF EXISTS questions CASCADE'))
                   c.execute(text('DROP TABLE IF EXISTS categories CASCADE'))
                   c.execute(text('DROP TABLE IF EXISTS gravites CASCADE'))
                   c.execute(text('DROP TABLE IF EXISTS users CASCADE'))
                   c.execute(text('DROP TABLE IF EXISTS services CASCADE'))
                   c.execute(text('DROP TABLE IF EXISTS projects CASCADE'))
                   c.execute(text('DROP TABLE IF EXISTS plants CASCADE'))
                   c.commit()"
    if errorlevel 1 (
        echo [ERROR] Failed to drop tables.
        exit /b 1
    )
    echo [OK] Tables dropped.
)

python create_tables.py
if errorlevel 1 (
    echo [ERROR] Failed to create tables.
    exit /b 1
)
echo [OK] Tables created.

REM ==============================================================================
REM STEP 4: Seed Initial Data
REM ==============================================================================
echo.
echo [STEP 4/6] Seeding initial data...
echo ------------------------------------------------------------------------------
python seed_from_excel.py
if errorlevel 1 (
    echo [ERROR] Failed to seed data.
    exit /b 1
)
echo [OK] Initial data seeded.

REM ==============================================================================
REM STEP 5: Run Migrations
REM ==============================================================================
echo.
echo [STEP 5/6] Running database migrations...
echo ------------------------------------------------------------------------------

echo [INFO] Running migration: NLP columns on questions...
python migrate_add_nlp_columns.py
if errorlevel 1 (
    echo [WARNING] Migration failed but continuing...
) else (
    echo [OK] NLP columns migration complete.
)

echo [INFO] Running migration: Action identity key...
python migrate_add_action_identity_key.py
if errorlevel 1 (
    echo [WARNING] Migration failed but continuing...
) else (
    echo [OK] Action identity key migration complete.
)

echo [INFO] Running migration: Project target percentage...
python migrate_add_project_target.py
if errorlevel 1 (
    echo [WARNING] Migration failed but continuing...
) else (
    echo [OK] Project target migration complete.
)

REM ==============================================================================
REM STEP 6: Verify Installation
REM ==============================================================================
echo.
echo [STEP 6/6] Verifying installation...
echo ------------------------------------------------------------------------------

python -c "
from app.database import SessionLocal
from app.models import Plant, Project, Service, Category, Gravite, Question, User

db = SessionLocal()
try:
    plants = db.query(Plant).count()
    projects = db.query(Project).count()
    services = db.query(Service).count()
    categories = db.query(Category).count()
    gravites = db.query(Gravite).count()
    questions = db.query(Question).count()
    users = db.query(User).count()
    
    print(f'  Plants: {plants}')
    print(f'  Projects: {projects}')
    print(f'  Services: {services}')
    print(f'  Categories: {categories}')
    print(f'  Gravites: {gravites}')
    print(f'  Questions: {questions}')
    print(f'  Users: {users}')
    
    if plants > 0 and questions == 46 and users > 0:
        print('  [OK] Installation verified successfully!')
    else:
        print('  [WARNING] Some data may be missing.')
finally:
    db.close()
"
if errorlevel 1 (
    echo [WARNING] Verification failed but deployment may still be functional.
)

REM ==============================================================================
REM DEPLOYMENT COMPLETE
REM ==============================================================================
echo.
echo ==============================================================================
echo DEPLOYMENT COMPLETE
echo ==============================================================================
echo.
echo You can now start the server with:
echo   uvicorn app.main:app --host 0.0.0.0 --port 8000
echo.
echo Default admin credentials:
echo   Email: admin@oee.tn
echo   Password: admin123
echo.
echo API Documentation available at:
echo   http://localhost:8000/docs
echo.
echo ==============================================================================

exit /b 0
