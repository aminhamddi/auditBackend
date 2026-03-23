"""Script pour créer les tables en base de données."""

import os
import sys

# Add the current directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from create_database import create_database_if_not_exists
from app.database import engine, Base

# Import all models
from app.models.plant import Plant
from app.models.project import Project
from app.models.service import Service
from app.models.user import User
from app.models.audit import Audit
from app.models.category import Category
from app.models.gravite import Gravite
from app.models.question import Question
from app.models.question import question_services
from app.models.reponse import Reponse
from app.models.action_corrective import ActionCorrective


def create_tables():
    """Créer toutes les tables."""
    # Ensure the database exists
    create_database_if_not_exists()

    print("Création des tables...")

    # Create tables in FK dependency order
    # 1. Tables with no dependencies first
    Plant.__table__.create(bind=engine, checkfirst=True)
    print("Table 'plants' créée.")

    Project.__table__.create(bind=engine, checkfirst=True)
    print("Table 'projects' créée.")

    Service.__table__.create(bind=engine, checkfirst=True)
    print("Table 'services' créée.")

    Category.__table__.create(bind=engine, checkfirst=True)
    print("Table 'categories' créée.")

    Gravite.__table__.create(bind=engine, checkfirst=True)
    print("Table 'gravites' créée.")

    # 2. User depends on Service and Plant
    User.__table__.create(bind=engine, checkfirst=True)
    print("Table 'users' créée.")

    # 3. Question depends on Category and Gravite
    Question.__table__.create(bind=engine, checkfirst=True)
    print("Table 'questions' créée.")

    # 4. Junction table
    question_services.create(bind=engine, checkfirst=True)
    print("Table 'question_services' créée.")

    # 5. Audit depends on User, Plant, Project, Service
    Audit.__table__.create(bind=engine, checkfirst=True)
    print("Table 'audits' créée.")

    # 6. Reponse depends on Audit and Question
    Reponse.__table__.create(bind=engine, checkfirst=True)
    print("Table 'reponses' créée.")

    # 7. ActionCorrective depends on Audit and Reponse
    ActionCorrective.__table__.create(bind=engine, checkfirst=True)
    print("Table 'actions_correctives' créée.")

    print("Tables creees avec succes!")


if __name__ == "__main__":
    create_tables()
