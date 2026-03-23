"""Schémas Pydantic pour Project."""

from pydantic import BaseModel
from typing import Optional


class ProjectBase(BaseModel):
    """Schéma de base Project."""

    nom: str
    description: Optional[str] = None
    actif: bool = True
    ordre_affichage: Optional[int] = None


class ProjectCreate(ProjectBase):
    """Schéma création Project."""

    pass


class ProjectUpdate(BaseModel):
    """Schéma mise à jour Project."""

    nom: Optional[str] = None
    description: Optional[str] = None
    actif: Optional[bool] = None
    ordre_affichage: Optional[int] = None


class ProjectResponse(ProjectBase):
    """Schéma réponse Project."""

    id: int

    class Config:
        from_attributes = True
