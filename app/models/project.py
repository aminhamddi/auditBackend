"""Modèle Project."""

from sqlalchemy import Column, Integer, String, Boolean, DECIMAL
from sqlalchemy.orm import relationship
from app.database import Base


class Project(Base):
    """Modèle Project (Filière/Projet)."""

    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    actif = Column(Boolean, default=True)
    ordre_affichage = Column(Integer, nullable=True)
    target_percentage = Column(DECIMAL(5, 2), nullable=True, default=0.85)

    # Relationships
    audits = relationship("Audit", back_populates="project_rel")
