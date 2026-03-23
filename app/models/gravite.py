"""Modèle Gravite."""

from sqlalchemy import Column, Integer, String, ARRAY
from sqlalchemy.orm import relationship
from app.database import Base


class Gravite(Base):
    __tablename__ = "gravites"

    id = Column(Integer, primary_key=True, index=True)
    niveau = Column(Integer, unique=True, nullable=False)
    nom = Column(String(50), nullable=False)
    poids = Column(Integer, nullable=False)
    notes_autorisees = Column(ARRAY(Integer), nullable=False)

    # Relationship with Question
    questions = relationship("Question", back_populates="gravite")
