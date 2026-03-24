from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class ServiceQuestionMini(BaseModel):
    """Question minimale pour affichage sous un service."""

    id: int
    numero: int
    texte: str
    statut: str = "active"

    class Config:
        from_attributes = True


class ServiceBase(BaseModel):
    """Schéma de base Service."""

    nom: str
    responsable_defaut: Optional[str] = None
    actif: Optional[bool] = True
    ordre_affichage: Optional[int] = None


class ServiceCreate(ServiceBase):
    """Schéma création Service."""

    pass


class ServiceUpdate(BaseModel):
    """Schéma mise à jour Service."""

    nom: Optional[str] = None
    responsable_defaut: Optional[str] = None
    actif: Optional[bool] = None
    ordre_affichage: Optional[int] = None


class ServiceResponse(ServiceBase):
    """Schéma réponse Service."""

    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ServiceWithQuestions(ServiceResponse):
    """Service avec ses questions associées."""

    questions: List[ServiceQuestionMini] = []

    class Config:
        from_attributes = True
