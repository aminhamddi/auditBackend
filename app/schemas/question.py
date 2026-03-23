"""Schémas Pydantic pour Question."""

from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from app.schemas.service import ServiceResponse


class QuestionBase(BaseModel):
    """Schéma de base Question (commun aux create/update)."""

    numero: int
    texte: str
    categorie_id: int
    gravite_id: int


class QuestionCreate(QuestionBase):
    """Schéma création Question."""

    service_ids: Optional[List[int]] = []


class QuestionUpdate(BaseModel):
    """Schéma mise à jour Question."""

    numero: Optional[int] = None
    texte: Optional[str] = None
    categorie_id: Optional[int] = None
    gravite_id: Optional[int] = None
    service_ids: Optional[List[int]] = None


class QuestionResponse(QuestionBase):
    """Schéma réponse Question."""

    id: int
    statut: str
    services: List[ServiceResponse] = []

    model_config = ConfigDict(
        from_attributes=True,
        extra="ignore",  # Ignore extra fields from the ORM object
    )
