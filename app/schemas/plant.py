"""Schémas Pydantic pour Plant."""

from pydantic import BaseModel
from typing import Optional


class PlantBase(BaseModel):
    """Schéma de base Plant."""

    nom: str
    description: Optional[str] = None
    actif: bool = True
    ordre_affichage: Optional[int] = None
    target: Optional[float] = 0.85
    st_target: Optional[float] = 0.95


class PlantCreate(PlantBase):
    """Schéma création Plant."""

    pass


class PlantUpdate(BaseModel):
    """Schéma mise à jour Plant."""

    nom: Optional[str] = None
    description: Optional[str] = None
    actif: Optional[bool] = None
    ordre_affichage: Optional[int] = None
    target: Optional[float] = None
    st_target: Optional[float] = None


class PlantResponse(PlantBase):
    """Schéma réponse Plant."""

    id: int

    class Config:
        from_attributes = True
