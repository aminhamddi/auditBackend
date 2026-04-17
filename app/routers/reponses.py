"""Routes CRUD Reponses."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.user import User
from app.models.reponse import Reponse
from app.schemas.reponse import ReponseCreate, ReponseUpdate, ReponseResponse
from app.utils.auth import get_current_active_user

router = APIRouter(prefix="/api/reponses", tags=["Reponses"])


@router.post("", response_model=ReponseResponse, status_code=status.HTTP_201_CREATED)
def create_reponse(
    reponse_data: ReponseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Créer ou mettre à jour une réponse (Upsert)."""

    # Vérifier si la réponse existe déjà pour cet audit/question
    existing_reponse = (
        db.query(Reponse)
        .filter(
            Reponse.audit_id == reponse_data.audit_id,
            Reponse.question_id == reponse_data.question_id,
        )
        .first()
    )

    if existing_reponse:
        # Update
        for field, value in reponse_data.model_dump(exclude_unset=True).items():
            setattr(existing_reponse, field, value)
        db.commit()
        db.refresh(existing_reponse)
        return existing_reponse

    # Create
    db_reponse = Reponse(**reponse_data.model_dump())
    db.add(db_reponse)
    db.commit()
    db.refresh(db_reponse)

    return db_reponse


@router.get("/audit/{audit_id}", response_model=List[ReponseResponse])
def get_reponses_by_audit(
    audit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Récupérer toutes les réponses d'un audit."""
    reponses = db.query(Reponse).filter(Reponse.audit_id == audit_id).all()
    return reponses


@router.get("/{reponse_id}", response_model=ReponseResponse)
def get_reponse(
    reponse_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Récupérer une réponse par ID."""
    reponse = db.query(Reponse).filter(Reponse.id == reponse_id).first()

    if not reponse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Reponse {reponse_id} not found",
        )

    return reponse


@router.put("/{reponse_id}", response_model=ReponseResponse)
def update_reponse(
    reponse_id: int,
    reponse_data: ReponseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Mettre à jour une réponse."""
    reponse = db.query(Reponse).filter(Reponse.id == reponse_id).first()

    if not reponse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Reponse {reponse_id} not found",
        )

    # Mettre à jour champs
    for field, value in reponse_data.model_dump(exclude_unset=True).items():
        setattr(reponse, field, value)

    db.commit()
    db.refresh(reponse)

    return reponse


@router.delete("/{reponse_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reponse(
    reponse_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Supprimer une réponse."""
    reponse = db.query(Reponse).filter(Reponse.id == reponse_id).first()

    if not reponse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Reponse {reponse_id} not found",
        )

    db.delete(reponse)
    db.commit()

    return None
