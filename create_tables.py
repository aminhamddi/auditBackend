"""Créer les tables en base de données (idempotent — ne supprime rien)."""

import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import engine, Base

# Import all models so SQLAlchemy knows about them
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
    """Créer toutes les tables si elles n'existent pas."""
    print("Création des tables (si nécessaire)...")
    Base.metadata.create_all(bind=engine)
    print("Tables créées avec succès !")


if __name__ == "__main__":
    create_tables()
