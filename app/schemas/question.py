"""Schémas Pydantic pour Question."""
from pydantic import BaseModel
from typing import List, Optional


class QuestionBase(BaseModel):
    """Schéma de base Question."""
    numero: int
    texte: str
    categorie_id: int
    gravite_id: int
    responsables: Optional[List[str]] = []


class QuestionCreate(QuestionBase):
    """Schéma création Question."""
    pass


class QuestionUpdate(BaseModel):
    """Schéma mise à jour Question."""
    numero: Optional[int] = None
    texte: Optional[str] = None
    categorie_id: Optional[int] = None
    gravite_id: Optional[int] = None
    responsables: Optional[List[str]] = None


class QuestionResponse(QuestionBase):
    """Schéma réponse Question."""
    id: int
    statut: str

    class Config:
        from_attributes = True
