"""Modèle Category."""
from sqlalchemy import Column, Integer, String
from app.database import Base


class Category(Base):
    
    __tablename__ = "categories"
    
    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(100), unique=True, nullable=False)
    poids_total = Column(Integer, nullable=False)
    ordre_affichage = Column(Integer, nullable=True)