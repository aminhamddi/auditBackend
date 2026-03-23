"""Modèle Plant."""

from sqlalchemy import Column, Integer, String, Boolean, Numeric
from sqlalchemy.orm import relationship
from app.database import Base


class Plant(Base):
    """Modèle Plant (Usine/Site)."""

    __tablename__ = "plants"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    actif = Column(Boolean, default=True)
    ordre_affichage = Column(Integer, nullable=True)
    target = Column(Numeric(5, 4), nullable=True, default=0.85)
    st_target = Column(Numeric(5, 4), nullable=True, default=0.95)

    # Relationships
    audits = relationship("Audit", back_populates="plant_rel")
    users = relationship("User", back_populates="plant_rel")
