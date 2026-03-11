"""Schémas Pydantic pour Audit."""
from pydantic import BaseModel
from datetime import date, time, datetime
from typing import Optional
from decimal import Decimal


class AuditBase(BaseModel):
    """Schéma de base Audit."""
    plant: str
    date_audit: date
    heure_debut: Optional[time] = None
    heure_fin: Optional[time] = None
    commentaire_global: Optional[str] = None


class AuditCreate(AuditBase):
    """Schéma création Audit."""
    pass


class AuditUpdate(BaseModel):
    """Schéma mise à jour Audit."""
    heure_fin: Optional[time] = None
    commentaire_global: Optional[str] = None
    statut: Optional[str] = None


class AuditResponse(AuditBase):
    """Schéma réponse Audit."""
    id: int
    auditeur_id: int
    score_global: Optional[Decimal]
    statut: str
    nb_deviations: int
    nb_actions_generees: int
    created_at: datetime
    finalized_at: Optional[datetime]
    
    class Config:
        from_attributes = True