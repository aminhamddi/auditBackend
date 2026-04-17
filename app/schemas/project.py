"""Schémas Pydantic pour Project."""

from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal


class ProjectBase(BaseModel):
    """Schéma de base Project."""

    nom: str
    description: Optional[str] = None
    actif: bool = True
    ordre_affichage: Optional[int] = None
    target_percentage: Optional[Decimal] = Field(default=Decimal("0.85"), ge=0, le=1)


class ProjectCreate(ProjectBase):
    """Schéma création Project."""

    pass


class ProjectUpdate(BaseModel):
    """Schéma mise à jour Project."""

    nom: Optional[str] = None
    description: Optional[str] = None
    actif: Optional[bool] = None
    ordre_affichage: Optional[int] = None
    target_percentage: Optional[Decimal] = Field(None, ge=0, le=1)


class ProjectResponse(ProjectBase):
    """Schéma réponse Project."""

    id: int

    class Config:
        from_attributes = True
