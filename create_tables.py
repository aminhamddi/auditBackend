"""Script pour créer les tables en base de données."""

from app.database import engine, Base
from app.models.user import User
from app.models.audit import Audit
from app.models.category import Category
from app.models.gravite import Gravite
from app.models.question import Question
from app.models.reponse import Reponse
from app.models.action_corrective import ActionCorrective


def create_tables():
    """Créer toutes les tables."""
    print("Création des tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables creees avec succes!")


if __name__ == "__main__":
    create_tables()
