"""Schémas Pydantic pour Audit."""

from pydantic import BaseModel
from datetime import date, time, datetime
from typing import Optional
from decimal import Decimal


class PlantResponse(BaseModel):
    """Schéma réponse Plant."""

    id: int
    nom: str
    description: Optional[str] = None

    class Config:
        from_attributes = True


class ProjectResponse(BaseModel):
    """Schéma réponse Project."""

    id: int
    nom: str
    description: Optional[str] = None

    class Config:
        from_attributes = True


class AuditBase(BaseModel):
    """Schéma de base Audit."""

    plant_id: int
    project_id: Optional[int] = None
    date_audit: date
    heure_debut: Optional[time] = None
    heure_fin: Optional[time] = None
    commentaire_global: Optional[str] = None


class AuditCreate(AuditBase):
    """Schéma création Audit."""

    service_id: Optional[int] = None


class AuditUpdate(BaseModel):
    """Schéma mise à jour Audit."""

    heure_fin: Optional[time] = None
    commentaire_global: Optional[str] = None
    statut: Optional[str] = None


class AuditResponse(AuditBase):
    """Schéma réponse Audit."""

    id: int
    auditeur_id: int
    service_id: Optional[int] = None
    score_global: Optional[Decimal]
    statut: str
    nb_deviations: int
    nb_actions_generees: int
    created_at: datetime
    finalized_at: Optional[datetime]
    plant: Optional[PlantResponse] = None
    project: Optional[ProjectResponse] = None

    class Config:
        from_attributes = True
