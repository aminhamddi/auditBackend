"""Modèle Question."""
from sqlalchemy import Column, Integer, String, Text, ForeignKey, ARRAY
from app.database import Base


class Question(Base):
    """Modèle question."""
    
    __tablename__ = "questions"
    
    id = Column(Integer, primary_key=True, index=True)
    numero = Column(Integer, unique=True, nullable=False, index=True)
    texte = Column(Text, nullable=False)
    categorie_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    gravite_id = Column(Integer, ForeignKey("gravites.id"), nullable=False)
    responsables = Column(ARRAY(String), nullable=True)
    statut = Column(String(20), default="active")