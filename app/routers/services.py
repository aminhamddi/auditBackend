from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List

from app.database import get_db
from app.models.service import Service
from app.schemas.service import (
    ServiceCreate,
    ServiceUpdate,
    ServiceResponse,
    ServiceWithQuestions,
)
from app.utils.auth import get_current_active_user
from app.models.user import User

router = APIRouter(prefix="/api/services", tags=["Services"])


@router.get("/with-questions", response_model=List[ServiceWithQuestions])
def read_services_with_questions(db: Session = Depends(get_db)):
    """Récupérer les services avec leurs questions associées."""
    services = (
        db.query(Service)
        .options(joinedload(Service.questions))
        .filter(Service.actif == True)
        .order_by(Service.ordre_affichage.asc().nulls_last(), Service.nom.asc())
        .all()
    )
    return services


@router.get("", response_model=List[ServiceResponse])
def read_services(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Récupérer la liste des services."""
    print("DEBUG: read_services endpoint called")
    services = (
        db.query(Service)
        .order_by(Service.ordre_affichage.asc().nulls_last(), Service.nom.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return services


@router.post("", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
def create_service(
    service: ServiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Créer un nouveau service."""
    # Check if admin
    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Non autorisé")

    db_service = db.query(Service).filter(Service.nom == service.nom).first()
    if db_service:
        raise HTTPException(status_code=400, detail="Ce nom de service existe déjà")

    new_service = Service(**service.model_dump())
    db.add(new_service)
    db.commit()
    db.refresh(new_service)
    return new_service


@router.put("/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: int,
    service_update: ServiceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Mettre à jour un service."""
    # Check if admin
    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Non autorisé")

    db_service = db.query(Service).filter(Service.id == service_id).first()
    if not db_service:
        raise HTTPException(status_code=404, detail="Service non trouvé")

    # Check if new name already exists
    if service_update.nom and service_update.nom != db_service.nom:
        existing = db.query(Service).filter(Service.nom == service_update.nom).first()
        if existing:
            raise HTTPException(status_code=400, detail="Ce nom de service existe déjà")

    # Update fields
    for field, value in service_update.model_dump(exclude_unset=True).items():
        setattr(db_service, field, value)

    db.commit()
    db.refresh(db_service)
    return db_service


@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_service(
    service_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Supprimer un service."""
    # Check if admin
    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Non autorisé")

    db_service = db.query(Service).filter(Service.id == service_id).first()
    if not db_service:
        raise HTTPException(status_code=404, detail="Service non trouvé")

    # Check if service has associated questions or users
    if db_service.questions:
        raise HTTPException(
            status_code=400,
            detail="Impossible de supprimer un service utilisé par des questions",
        )
    if db_service.users:
        raise HTTPException(
            status_code=400,
            detail="Impossible de supprimer un service utilisé par des utilisateurs",
        )

    db.delete(db_service)
    db.commit()
    return None
