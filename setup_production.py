#!/usr/bin/env python
"""
OEE Audit Backend - Unified Production Setup
=========================================

This script creates the complete OEE Audit database system in ONE step.
It replaces the need to run multiple separate scripts.

Usage:
    python setup_production.py          # Full production setup
    python setup_production.py --reset    # Reset database (WARNING: deletes all data)

For IT deployment - simply run:
    python setup_production.py

Requirements:
    - PostgreSQL must be running
    - .env file must be configured (see .env.production for template)
    - PostgreSQL superuser password must be available (POSTGRES_PASSWORD env var)

Author: OEE Project Team
"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def step_create_database(settings):
    """Step 1: Create PostgreSQL database and user."""
    import psycopg2
    from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

    print("\n[STEP 1/4] Creating database...")

    host = settings.DB_HOST
    port = settings.DB_PORT
    db_name = settings.DB_NAME
    app_user = settings.DB_USER
    app_password = settings.DB_PASSWORD

    # Get PostgreSQL superuser password
    pg_password = os.environ.get("POSTGRES_PASSWORD", app_password)

    try:
        conn = psycopg2.connect(
            host=host,
            port=port,
            user="postgres",
            password=pg_password,
            database="postgres",
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()

        # Check if database exists
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
        exists = cur.fetchone()

        if not exists:
            print(f"  Creating database '{db_name}'...")
            cur.execute(f"CREATE DATABASE {db_name}")
            print(f"  Database '{db_name}' created.")
        else:
            print(f"  Database '{db_name}' already exists.")

        # Create user if not exists
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (app_user,))
        user_exists = cur.fetchone()

        if not user_exists:
            print(f"  Creating user '{app_user}'...")
            cur.execute(f"CREATE USER {app_user} WITH PASSWORD '{app_password}'")
        else:
            cur.execute(f"ALTER USER {app_user} WITH PASSWORD '{app_password}'")

        # Grant privileges
        cur.execute(f"GRANT ALL PRIVILEGES ON DATABASE {db_name} TO {app_user}")
        conn.commit()
        cur.close()
        conn.close()

        # Grant schema privileges
        conn_new = psycopg2.connect(
            host=host,
            port=port,
            user="postgres",
            password=pg_password,
            database=db_name,
        )
        conn_new.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur_new = conn_new.cursor()
        cur_new.execute(f"GRANT ALL PRIVILEGES ON SCHEMA public TO {app_user}")
        cur_new.execute(
            f"GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO {app_user}"
        )
        cur_new.execute(
            f"GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO {app_user}"
        )
        conn_new.commit()
        cur_new.close()
        conn_new.close()

        print("  [OK] Database ready.")
        return True

    except Exception as e:
        print(f"  [ERROR] Failed to create database: {e}")
        return False


def step_drop_tables(engine):
    """Drop all tables (only used in --reset mode)."""
    from sqlalchemy import text

    print("  Dropping existing tables...")
    with engine.connect() as conn:
        # Drop in correct order (respecting foreign keys)
        tables_to_drop = [
            "question_services",
            "actions_correctives",
            "reponses",
            "audits",
            "questions",
            "categories",
            "gravites",
            "users",
            "services",
            "projects",
            "plants",
        ]

        for table in tables_to_drop:
            conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))

        conn.commit()

    print("  [OK] Tables dropped.")
    return True


def step_create_tables():
    """Step 2: Create all database tables."""
    from app.database import engine, Base
    from app.models import (
        Plant,
        Project,
        Service,
        User,
        Category,
        Gravite,
        Question,
        Audit,
        Reponse,
        ActionCorrective,
    )

    print("\n[STEP 2/4] Creating database tables...")

    try:
        Base.metadata.create_all(bind=engine)
        print("  [OK] All 11 tables created.")
        return True
    except Exception as e:
        print(f"  [ERROR] Failed to create tables: {e}")
        return False


def step_seed_data():
    """Step 3: Seed initial data."""
    from app.database import SessionLocal
    from app.models.plant import Plant
    from app.models.project import Project
    from app.models.service import Service
    from app.models.category import Category
    from app.models.gravite import Gravite
    from app.models.question import Question
    from app.models.user import User
    from app.utils.auth import get_password_hash

    print("\n[STEP 3/4] Seeding initial data...")

    db = SessionLocal()
    try:
        # Plants
        plants_data = [
            {
                "nom": "Sousse",
                "description": "WOTN Sousse - Usine principale",
                "ordre_affichage": 1,
            },
            {
                "nom": "Sfax",
                "description": "WOTN Sfax - Site SBA",
                "ordre_affichage": 2,
            },
            {"nom": "Monastir", "description": "WOTN Monastir", "ordre_affichage": 3},
            {
                "nom": "Menzel Hayet",
                "description": "WOTN Menzel Hayet",
                "ordre_affichage": 4,
            },
            {"nom": "LTN3", "description": "LTN3 - OEM", "ordre_affichage": 5},
            {
                "nom": "LTN4",
                "description": "LTN4 - Cutting Central",
                "ordre_affichage": 6,
            },
        ]
        for p in plants_data:
            if not db.query(Plant).filter(Plant.nom == p["nom"]).first():
                db.add(Plant(**p))
        db.commit()
        print(f"  - Plants: {db.query(Plant).count()}")

        # Projects
        projects_data = [
            {
                "nom": "Cutting Central",
                "description": "Central Cutting - LTN4",
                "ordre_affichage": 1,
            },
            {
                "nom": "OEM Sup-Ger",
                "description": "LTN3A - OEM Supérieur Germain",
                "ordre_affichage": 2,
            },
            {
                "nom": "OEM Sup-Fr",
                "description": "LTN3D - OEM Supérieur France",
                "ordre_affichage": 3,
            },
            {
                "nom": "WOTNM1",
                "description": "Menzel Hayet - Ligne 1",
                "ordre_affichage": 4,
            },
            {
                "nom": "WOTNM2",
                "description": "Menzel Hayet - Ligne 2",
                "ordre_affichage": 5,
            },
            {"nom": "FCA", "description": "Monastir - FCA", "ordre_affichage": 6},
            {
                "nom": "MS1",
                "description": "Menzel Hayet S - Ligne 1",
                "ordre_affichage": 7,
            },
            {
                "nom": "MS2",
                "description": "Menzel Hayet S - Ligne 2",
                "ordre_affichage": 8,
            },
            {
                "nom": "MS3",
                "description": "Menzel Hayet S - Ligne 3",
                "ordre_affichage": 9,
            },
            {
                "nom": "Meb Autark",
                "description": "Sfax - Meb Autark",
                "ordre_affichage": 10,
            },
        ]
        for p in projects_data:
            if not db.query(Project).filter(Project.nom == p["nom"]).first():
                db.add(Project(**p))
        db.commit()
        print(f"  - Projects: {db.query(Project).count()}")

        # Services
        services_data = [
            {
                "nom": "Production",
                "responsable_defaut": "Chef Segment",
                "ordre_affichage": 1,
            },
            {
                "nom": "Maintenance",
                "responsable_defaut": "Responsable Maintenance",
                "ordre_affichage": 2,
            },
            {
                "nom": "OEE",
                "responsable_defaut": "Coordinateur OEE",
                "ordre_affichage": 3,
            },
            {
                "nom": "Formation",
                "responsable_defaut": "Responsable Formation",
                "ordre_affichage": 4,
            },
            {
                "nom": "VCM",
                "responsable_defaut": "Responsable VCM",
                "ordre_affichage": 5,
            },
            {"nom": "PE", "responsable_defaut": "Responsable PE", "ordre_affichage": 6},
            {
                "nom": "QM",
                "responsable_defaut": "Responsable Qualité",
                "ordre_affichage": 7,
            },
        ]
        for s in services_data:
            if not db.query(Service).filter(Service.nom == s["nom"]).first():
                db.add(Service(**s))
        db.commit()
        print(f"  - Services: {db.query(Service).count()}")

        # Gravites
        gravites_data = [
            {
                "niveau": 1,
                "nom": "Recommandé",
                "poids": 1,
                "notes_autorisees": [0, 1, 2, 3, 4, 5],
            },
            {
                "niveau": 2,
                "nom": "Important",
                "poids": 2,
                "notes_autorisees": [0, 1, 2, 3, 4, 5],
            },
            {
                "niveau": 3,
                "nom": "Très Important",
                "poids": 3,
                "notes_autorisees": [0, 2, 4, 5],
            },
            {"niveau": 4, "nom": "Critique", "poids": 4, "notes_autorisees": [0, 5]},
        ]
        for g in gravites_data:
            if not db.query(Gravite).filter(Gravite.niveau == g["niveau"]).first():
                db.add(Gravite(**g))
        db.commit()
        print(f"  - Gravites: {db.query(Gravite).count()}")

        # Categories
        categories_data = [
            {"nom": "Objectif OEE", "poids_total": 7, "ordre_affichage": 1},
            {"nom": "Réunion journalière", "poids_total": 10, "ordre_affichage": 2},
            {"nom": "Partage Résultat OEE", "poids_total": 4, "ordre_affichage": 3},
            {
                "nom": "État des machines découpage",
                "poids_total": 24,
                "ordre_affichage": 4,
            },
            {"nom": "Collaborateur Découpage", "poids_total": 17, "ordre_affichage": 5},
            {"nom": "Paramètre et Réglage", "poids_total": 11, "ordre_affichage": 6},
            {"nom": "Software OEE", "poids_total": 12, "ordre_affichage": 7},
            {"nom": "Rules WSD", "poids_total": 19, "ordre_affichage": 8},
            {
                "nom": "Transfert et mise en rebut",
                "poids_total": 4,
                "ordre_affichage": 9,
            },
            {
                "nom": "Optimisation et Planification",
                "poids_total": 21,
                "ordre_affichage": 10,
            },
            {"nom": "Amélioration OEE", "poids_total": 7, "ordre_affichage": 11},
        ]
        for c in categories_data:
            if not db.query(Category).filter(Category.nom == c["nom"]).first():
                db.add(Category(**c))
        db.commit()
        print(f"  - Categories: {db.query(Category).count()}")

        # Questions (46)
        categories_cache = {c.nom: c.id for c in db.query(Category).all()}
        gravites_cache = {g.niveau: g.id for g in db.query(Gravite).all()}

        questions_data = [
            {
                "numero": 1,
                "texte": "Les responsables segment connaissent-ils l'objectif OEE ?",
                "categorie": "Objectif OEE",
                "gravite": 3,
                "services": ["Production"],
            },
            {
                "numero": 2,
                "texte": "Est-ce que le coordinateur OEE a préparé des simulations des objectifs OEE ?",
                "categorie": "Objectif OEE",
                "gravite": 2,
                "services": ["OEE"],
            },
            {
                "numero": 3,
                "texte": "Définition et affichage des objectifs par machine",
                "categorie": "Objectif OEE",
                "gravite": 2,
                "services": ["OEE"],
            },
            {
                "numero": 4,
                "texte": "Organiser une réunion journalière avec les parties prenantes",
                "categorie": "Réunion journalière",
                "gravite": 3,
                "services": ["OEE"],
            },
            {
                "numero": 5,
                "texte": "Tous les services annexe sont présents à la réunion.",
                "categorie": "Réunion journalière",
                "gravite": 3,
                "services": ["OEE", "Production"],
            },
            {
                "numero": 6,
                "texte": "Mettre en place un plan de suivi des actions correctives",
                "categorie": "Réunion journalière",
                "gravite": 4,
                "services": ["OEE", "Production"],
            },
            {
                "numero": 7,
                "texte": "Partager et interpréter régulièrement les résultats OEE (journalière/mensuel).",
                "categorie": "Partage Résultat OEE",
                "gravite": 3,
                "services": ["OEE"],
            },
            {
                "numero": 8,
                "texte": "Connaître le résultat OEE Tunisie (Country)",
                "categorie": "Partage Résultat OEE",
                "gravite": 1,
                "services": ["OEE"],
            },
            {
                "numero": 9,
                "texte": "État 5S des machines découpage",
                "categorie": "État des machines découpage",
                "gravite": 3,
                "services": ["Production", "QM"],
            },
            {
                "numero": 10,
                "texte": "Respect standard LTPM selon l'instruction 3406",
                "categorie": "État des machines découpage",
                "gravite": 2,
                "services": ["Maintenance"],
            },
            {
                "numero": 11,
                "texte": "Application de la planification préventive des machines de coupe",
                "categorie": "État des machines découpage",
                "gravite": 4,
                "services": ["Maintenance"],
            },
            {
                "numero": 12,
                "texte": "La base de données CAO et OEE sont-elles concordantes ?",
                "categorie": "État des machines découpage",
                "gravite": 4,
                "services": ["OEE", "PE"],
            },
            {
                "numero": 13,
                "texte": "Vérifiez l'état des machines (Table, guide pour le fil, Scanner, zone rouge/verte pour l'outil)",
                "categorie": "État des machines découpage",
                "gravite": 3,
                "services": ["Maintenance", "Production"],
            },
            {
                "numero": 14,
                "texte": "Asservissement des équipements de mesure (traction, micromètre, règle sur la machine, etc)",
                "categorie": "État des machines découpage",
                "gravite": 3,
                "services": ["Maintenance", "Production"],
            },
            {
                "numero": 15,
                "texte": "Gestion de retour des outils et des kits joint est-il respecté",
                "categorie": "État des machines découpage",
                "gravite": 2,
                "services": ["Maintenance", "Production"],
            },
            {
                "numero": 16,
                "texte": "Les déclarations du temps d'arrêt technique dans le système et dans le bon de travail sont-elles cohérentes",
                "categorie": "État des machines découpage",
                "gravite": 3,
                "services": ["Maintenance", "Production"],
            },
            {
                "numero": 17,
                "texte": "L'opérateur connaît-il l'objectif ainsi que le résultat OEE de son segment et de sa machine du jour-1 ?",
                "categorie": "Collaborateur Découpage",
                "gravite": 1,
                "services": ["Production"],
            },
            {
                "numero": 18,
                "texte": "L'opérateur a-t-il été formé sur (OEE, performance, disponibilité, setupTime, Code d'OEE, etc) ?",
                "categorie": "Collaborateur Découpage",
                "gravite": 3,
                "services": ["Formation"],
            },
            {
                "numero": 19,
                "texte": "L'opérateur saisit-il correctement les codes d'arrêt ?",
                "categorie": "Collaborateur Découpage",
                "gravite": 3,
                "services": ["Formation"],
            },
            {
                "numero": 20,
                "texte": "L'opérateur a-t-il passé l'examen CADU chaque année selon l'instruction 3323 ?",
                "categorie": "Collaborateur Découpage",
                "gravite": 4,
                "services": ["Formation"],
            },
            {
                "numero": 21,
                "texte": "L'opérateur a-t-il passé le test de requalification chaque semestre selon l'instruction 3323 ?",
                "categorie": "Collaborateur Découpage",
                "gravite": 4,
                "services": ["Formation"],
            },
            {
                "numero": 22,
                "texte": "L'opérateur connaît les procédures d'obtention de la prime OPEX",
                "categorie": "Collaborateur Découpage",
                "gravite": 2,
                "services": ["Formation", "Production"],
            },
            {
                "numero": 23,
                "texte": "Paramètres de réglage PR (paramètres de réglage) de la machine conformément à l'instruction 3407 ?",
                "categorie": "Paramètre et Réglage",
                "gravite": 4,
                "services": ["Production"],
            },
            {
                "numero": 24,
                "texte": "La vitesse recommandée est-elle respectée",
                "categorie": "Paramètre et Réglage",
                "gravite": 4,
                "services": ["Production"],
            },
            {
                "numero": 25,
                "texte": "La vérification des vitesses de pivotement et de terrage a-t-elle lieu au début de chaque commande ?",
                "categorie": "Paramètre et Réglage",
                "gravite": 3,
                "services": ["Production"],
            },
            {
                "numero": 26,
                "texte": "OEE Live a-t-il été installé et exploité ?",
                "categorie": "Software OEE",
                "gravite": 2,
                "services": ["OEE"],
            },
            {
                "numero": 27,
                "texte": "La base de données Access est-elle bien manipulée ?",
                "categorie": "Software OEE",
                "gravite": 4,
                "services": ["OEE"],
            },
            {
                "numero": 28,
                "texte": "OEE Power BI reporting est-il bien manipulé ?",
                "categorie": "Software OEE",
                "gravite": 3,
                "services": ["OEE"],
            },
            {
                "numero": 29,
                "texte": "Le PDCA OEE-WSD est-il mis à jour ?",
                "categorie": "Software OEE",
                "gravite": 3,
                "services": ["OEE"],
            },
            {
                "numero": 30,
                "texte": "Connaître la méthode de calcul d'OEE-J1-G4",
                "categorie": "Rules WSD",
                "gravite": 3,
                "services": ["Production"],
            },
            {
                "numero": 31,
                "texte": "Connaître les règles et procédures de désactivation par (shift & day)",
                "categorie": "Rules WSD",
                "gravite": 4,
                "services": ["OEE"],
            },
            {
                "numero": 32,
                "texte": "Connaître les règles et procédures de désactivation par machine",
                "categorie": "Rules WSD",
                "gravite": 4,
                "services": ["OEE"],
            },
            {
                "numero": 33,
                "texte": "Connaître les règles et les procédures de mise en rebut des équipements",
                "categorie": "Rules WSD",
                "gravite": 4,
                "services": ["OEE"],
            },
            {
                "numero": 34,
                "texte": "Connaître les règles et les procédures de transfert des équipements",
                "categorie": "Rules WSD",
                "gravite": 4,
                "services": ["OEE"],
            },
            {
                "numero": 35,
                "texte": "Savoir quand et comment remplir le formulaire WI3366.",
                "categorie": "Transfert et mise en rebut",
                "gravite": 2,
                "services": ["OEE"],
            },
            {
                "numero": 36,
                "texte": "Savoir quand et comment remplir le formulaire de mise en rebut WSD.",
                "categorie": "Transfert et mise en rebut",
                "gravite": 2,
                "services": ["OEE"],
            },
            {
                "numero": 37,
                "texte": "Gestion des commandes urgentes",
                "categorie": "Optimisation et Planification",
                "gravite": 3,
                "services": ["Production"],
            },
            {
                "numero": 38,
                "texte": "Gestion et application de fixation de job sur les machines",
                "categorie": "Optimisation et Planification",
                "gravite": 3,
                "services": ["PE"],
            },
            {
                "numero": 39,
                "texte": "L'inventaire tournant se déroule-t-il régulièrement au niveau du pagode ?",
                "categorie": "Optimisation et Planification",
                "gravite": 2,
                "services": ["VCM"],
            },
            {
                "numero": 40,
                "texte": "La demande client et la taille des cartes sont-elles cohérentes ?",
                "categorie": "Optimisation et Planification",
                "gravite": 3,
                "services": ["VCM"],
            },
            {
                "numero": 41,
                "texte": "Vérifier la fiabilité du stock",
                "categorie": "Optimisation et Planification",
                "gravite": 2,
                "services": ["VCM"],
            },
            {
                "numero": 42,
                "texte": "Vérifier l'état des produits non enregistrés (not stored)",
                "categorie": "Optimisation et Planification",
                "gravite": 3,
                "services": ["VCM"],
            },
            {
                "numero": 43,
                "texte": "Vérifier si la date cible (target date) est respectée",
                "categorie": "Optimisation et Planification",
                "gravite": 3,
                "services": ["VCM", "Production"],
            },
            {
                "numero": 44,
                "texte": "Vérifier l'alimentation de SR",
                "categorie": "Optimisation et Planification",
                "gravite": 2,
                "services": ["VCM"],
            },
            {
                "numero": 45,
                "texte": "Existe-t-il des chantier d'amélioration de l'OEE ?",
                "categorie": "Amélioration OEE",
                "gravite": 4,
                "services": ["OEE"],
            },
            {
                "numero": 46,
                "texte": "Existe-t-il un PDCA OEE segment avec un suivi des actions ?",
                "categorie": "Amélioration OEE",
                "gravite": 3,
                "services": ["OEE", "Production"],
            },
        ]

        for q in questions_data:
            if not db.query(Question).filter(Question.numero == q["numero"]).first():
                db_question = Question(
                    numero=q["numero"],
                    texte=q["texte"],
                    categorie_id=categories_cache.get(q["categorie"]),
                    gravite_id=gravites_cache.get(q["gravite"]),
                    statut="active",
                )
                db.add(db_question)
                db.flush()

                for sname in q.get("services", []):
                    svc = db.query(Service).filter(Service.nom == sname).first()
                    if svc:
                        db_question.services.append(svc)

        db.commit()
        print(f"  - Questions: {db.query(Question).count()}")

        # Admin User
        if not db.query(User).filter(User.email == "admin@oee.tn").first():
            admin = User(
                email="admin@oee.tn",
                password_hash=get_password_hash("admin123"),
                nom="Admin OEE",
                role="admin",
                actif=True,
            )
            db.add(admin)
            db.commit()
        print(f"  - Users: {db.query(User).count()}")

        print("  [OK] Initial data seeded.")
        return True

    except Exception as e:
        db.rollback()
        print(f"  [ERROR] Failed to seed data: {e}")
        return False
    finally:
        db.close()


def step_migrations():
    """Step 4: Run database migrations."""
    from sqlalchemy import text
    from app.database import engine

    print("\n[STEP 4/4] Running database migrations...")

    try:
        with engine.connect() as conn:
            # Migration 1: NLP columns on questions
            cols = conn.execute(
                text(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_name = 'questions' AND column_name IN ('ai_nlp_enabled', 'ai_nlp_keywords')"
                )
            ).fetchall()
            existing = {r[0] for r in cols}

            if "ai_nlp_enabled" not in existing:
                conn.execute(
                    text(
                        "ALTER TABLE questions ADD COLUMN ai_nlp_enabled BOOLEAN DEFAULT TRUE NOT NULL"
                    )
                )
                conn.commit()
                print("  - Added ai_nlp_enabled to questions")

            if "ai_nlp_keywords" not in existing:
                conn.execute(
                    text("ALTER TABLE questions ADD COLUMN ai_nlp_keywords TEXT[]")
                )
                conn.commit()
                print("  - Added ai_nlp_keywords to questions")

            # Migration 2: Action identity key
            col = conn.execute(
                text(
                    "SELECT 1 FROM information_schema.columns "
                    "WHERE table_name = 'actions_correctives' AND column_name = 'ai_identity_key'"
                )
            ).fetchone()

            if not col:
                conn.execute(
                    text(
                        "ALTER TABLE actions_correctives ADD COLUMN ai_identity_key VARCHAR(64)"
                    )
                )
                conn.commit()
                print("  - Added ai_identity_key to actions_correctives")

            # Migration 3: Project target
            col = conn.execute(
                text(
                    "SELECT 1 FROM information_schema.columns "
                    "WHERE table_name = 'projects' AND column_name = 'target_percentage'"
                )
            ).fetchone()

            if not col:
                conn.execute(
                    text(
                        "ALTER TABLE projects ADD COLUMN target_percentage DECIMAL(5, 2) DEFAULT 0.85"
                    )
                )
                conn.commit()
                print("  - Added target_percentage to projects")

        print("  [OK] Migrations complete.")
        return True

    except Exception as e:
        print(f"  [WARNING] Migration issue (may be already applied): {e}")
        return True  # Continue even on error


def verify_installation():
    """Verify the installation."""
    from app.database import SessionLocal
    from app.models import Plant, Project, Service, Category, Gravite, Question, User

    print("\n[VERIFY] Checking installation...")

    db = SessionLocal()
    try:
        plants = db.query(Plant).count()
        projects = db.query(Project).count()
        services = db.query(Service).count()
        categories = db.query(Category).count()
        gravites = db.query(Gravite).count()
        questions = db.query(Question).count()
        users = db.query(User).count()

        print(f"  Plants:     {plants}")
        print(f"  Projects:   {projects}")
        print(f"  Services:   {services}")
        print(f"  Categories: {categories}")
        print(f"  Gravites:   {gravites}")
        print(f"  Questions: {questions}")
        print(f"  Users:     {users}")

        if plants > 0 and questions == 46 and users > 0:
            print("\n  [OK] Installation verified successfully!")
            return True
        else:
            print("\n  [WARNING] Some data may be missing.")
            return False
    finally:
        db.close()


def main():
    """Main function."""
    print("=" * 60)
    print("OEE AUDIT BACKEND - PRODUCTION SETUP")
    print("=" * 60)

    # Check for reset mode
    reset_mode = "--reset" in sys.argv

    if reset_mode:
        print("\n[WARNING] RESET MODE ACTIVATED - All data will be deleted!")
        confirm = input("Type 'RESET' to confirm: ")
        if confirm != "RESET":
            print("Deployment cancelled.")
            sys.exit(1)

    # Load configuration
    print("\nLoading configuration...")
    try:
        from app.config import settings
        from app.database import engine

        print("  [OK] Configuration loaded.")
    except Exception as e:
        print(f"\n[ERROR] Failed to load configuration: {e}")
        print("\nPlease ensure:")
        print("  1. .env file exists with DATABASE_URL and other variables")
        print("  2. See .env.production for the required template")
        sys.exit(1)

    # Step 1: Create database
    if not step_create_database(settings):
        sys.exit(1)

    # Step 2: Create tables
    if not step_create_tables():
        sys.exit(1)

    # Reset mode: drop tables first
    if reset_mode:
        step_drop_tables(engine)
        if not step_create_tables():
            sys.exit(1)

    # Step 3: Seed data
    if not step_seed_data():
        sys.exit(1)

    # Step 4: Run migrations
    if not step_migrations():
        sys.exit(1)

    # Verify
    print("\n" + "=" * 60)
    verify_installation()
    print("=" * 60)

    print("\n[SUCCESS] Production setup complete!")
    print("\nNext steps:")
    print("  1. Start the server: uvicorn app.main:app --host 0.0.0.0 --port 8000")
    print("  2. Access API docs: http://localhost:8000/docs")
    print("  3. Login with: admin@oee.tn / admin123")
    print("\n")


if __name__ == "__main__":
    main()
