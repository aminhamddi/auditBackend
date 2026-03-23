"""Schémas Pydantic pour Admin."""

from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime
from app.schemas.service import ServiceResponse


class QuestionCreate(BaseModel):
    """Schéma création question par admin."""

    numero: int
    texte: str
    instructions: Optional[str] = None
    categorie_id: int
    gravite_id: int
    service_ids: Optional[List[int]] = []
    statut: str = "active"
    ordre_affichage: Optional[int] = None
    ai_vision_enabled: bool = False
    ai_vision_classes: Optional[List[str]] = []
    ai_nlp_enabled: bool = False
    ai_nlp_keywords: Optional[List[str]] = []


class QuestionUpdate(BaseModel):
    """Schéma mise à jour question."""

    texte: Optional[str] = None
    instructions: Optional[str] = None
    categorie_id: Optional[int] = None
    gravite_id: Optional[int] = None
    service_ids: Optional[List[int]] = None
    statut: Optional[str] = None
    ordre_affichage: Optional[int] = None
    ai_vision_enabled: Optional[bool] = None
    ai_vision_classes: Optional[List[str]] = None
    ai_nlp_enabled: Optional[bool] = None
    ai_nlp_keywords: Optional[List[str]] = None


class QuestionResponse(BaseModel):
    """Schéma réponse question."""

    id: int
    numero: int
    texte: str
    instructions: Optional[str]
    categorie_id: int
    gravite_id: int
    services: List[ServiceResponse] = []
    statut: str
    ordre_affichage: Optional[int]
    ai_vision_enabled: bool
    ai_vision_classes: List[str]
    ai_nlp_enabled: bool
    ai_nlp_keywords: List[str]
    created_at: datetime
    updated_at: Optional[datetime]
    version: int

    model_config = ConfigDict(from_attributes=True, extra="ignore")


class GraviteCreate(BaseModel):
    """Schéma création gravité."""

    niveau: int
    nom: str
    description: Optional[str] = None
    poids: int
    notes_autorisees: List[int]
    couleur_badge: Optional[str] = None


class GraviteUpdate(BaseModel):
    """Schéma update gravité."""

    nom: Optional[str] = None
    description: Optional[str] = None
    poids: Optional[int] = None
    notes_autorisees: Optional[List[int]] = None
    couleur_badge: Optional[str] = None


class GraviteResponse(BaseModel):
    """Schéma réponse gravité."""

    id: int
    niveau: int
    nom: str
    description: Optional[str]
    poids: int
    notes_autorisees: List[int]
    couleur_badge: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, extra="ignore")
