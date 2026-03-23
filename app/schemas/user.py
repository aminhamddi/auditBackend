"""Schémas Pydantic pour User."""

from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional


class UserBase(BaseModel):
    """Schéma de base User."""

    email: EmailStr
    nom: str
    role: str
    service_id: Optional[int] = None
    plant_id: Optional[int] = None
    plant: Optional[str] = None


class UserCreate(UserBase):
    """Schéma création User."""

    password: str


class UserLogin(BaseModel):
    """Schéma login."""

    email: EmailStr
    password: str


class UserResponse(UserBase):
    """Schéma réponse User (sans password)."""

    id: int
    actif: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    """Schéma token JWT."""

    access_token: str
    token_type: str


class TokenData(BaseModel):
    """Données contenues dans le token."""

    email: Optional[str] = None
