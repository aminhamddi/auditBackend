"""Configuration de la base de données SQLAlchemy."""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings

# Créer engine SQLAlchemy
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"client_encoding": "utf8"},
    echo=settings.DEBUG  # Log des requêtes SQL en mode debug
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class pour les modèles
Base = declarative_base()


def get_db():
    """Dependency pour obtenir une session DB."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()