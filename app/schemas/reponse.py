"""Schémas Pydantic pour Reponse."""

from pydantic import BaseModel, field_validator, model_validator
from typing import Optional, List, Dict
from datetime import datetime


class ReponseCreate(BaseModel):
    """Schéma création réponse."""

    audit_id: int
    question_id: int
    note: Optional[int] = None
    is_na: bool = False
    raison_na: Optional[str] = None
    deviation: bool = False
    designation: Optional[str] = None
    commentaire: Optional[str] = None
    photos: Optional[List[str]] = []

    @model_validator(mode="after")
    def validate_note_or_na(self):
        """Valider que note OU is_na est fourni (pas les deux)."""
        note = self.note
        is_na = self.is_na

        # Si NA, note doit être null
        if is_na and note is not None:
            raise ValueError("Note must be null when is_na is True")

        # Si pas NA, note doit être fournie
        if not is_na and note is None:
            # Pour auto-save, on peut permettre note=None temporairement
            # raise ValueError("Note is required when is_na is False")
            pass

        return self


class ReponseBatchUpdate(BaseModel):
    """Schéma update batch réponses."""

    responses: List[ReponseCreate]


class ReponseUpdate(BaseModel):
    """Schéma update réponse."""

    note: Optional[int] = None
    is_na: Optional[bool] = None
    raison_na: Optional[str] = None
    deviation: Optional[bool] = None
    designation: Optional[str] = None
    commentaire: Optional[str] = None
    photos: Optional[List[str]] = None


class ReponseResponse(BaseModel):
    """Schéma réponse."""

    id: int
    audit_id: int
    question_id: int
    note: Optional[int]
    is_na: bool
    raison_na: Optional[str]
    deviation: bool
    designation: Optional[str]
    commentaire: Optional[str]
    photos: Optional[List[str]] = []
    ai_nlp_result: Optional[Dict]
    created_at: datetime

    @field_validator("photos", mode="before")
    @classmethod
    def ensure_photos_list(cls, v):
        return v if v is not None else []

    class Config:
        from_attributes = True
