"""Routes Admin pour CRUD Questions, Users, Catégories, Gravités."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models.user import User
from app.models.question import Question
from app.models.category import Category
from app.models.gravite import Gravite
from app.schemas.question import QuestionCreate, QuestionUpdate, QuestionResponse
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse
from app.schemas.gravite import GraviteCreate, GraviteUpdate, GraviteResponse
from app.utils.auth import get_current_active_user, get_password_hash

router = APIRouter(prefix="/api", tags=["Admin"])


def require_admin(current_user: User = Depends(get_current_active_user)):
    """Vérifier que l'utilisateur est admin."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user


# ===== QUESTIONS =====

@router.post("/questions", response_model=QuestionResponse)
def create_question(
    question: QuestionCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Créer une question (admin only)."""
    db_question = Question(**question.model_dump())
    db.add(db_question)
    db.commit()
    db.refresh(db_question)
    return db_question


@router.put("/questions/{question_id}", response_model=QuestionResponse)
def update_question(
    question_id: int,
    question_update: QuestionUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Mettre à jour une question (admin only)."""
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    for field, value in question_update.model_dump(exclude_unset=True).items():
        setattr(question, field, value)
    
    db.commit()
    db.refresh(question)
    return question


@router.delete("/questions/{question_id}")
def delete_question(
    question_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Supprimer une question (admin only)."""
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    db.delete(question)
    db.commit()
    return {"message": "Question deleted"}


# ===== USERS =====

@router.get("/users", response_model=List[dict])
def get_users(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Liste tous les users (admin only)."""
    users = db.query(User).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "nom": u.nom,
            "role": u.role,
            "plant": u.plant,
            "service": u.service,
            "actif": u.actif,
            "created_at": u.created_at
        }
        for u in users
    ]


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    user_data: dict,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Mettre à jour un user (admin only)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Ne pas mettre à jour password si vide
    if "password" in user_data and user_data["password"]:
        user.password_hash = get_password_hash(user_data["password"])
    
    for field in ["email", "nom", "role", "plant", "service"]:
        if field in user_data:
            setattr(user, field, user_data[field])
    
    db.commit()
    db.refresh(user)
    return {"message": "User updated"}


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Supprimer un user (admin only)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    db.delete(user)
    db.commit()
    return {"message": "User deleted"}


@router.patch("/users/{user_id}/toggle-status")
def toggle_user_status(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Activer/désactiver un user (admin only)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.actif = not user.actif
    db.commit()
    return {"message": f"User {'activated' if user.actif else 'deactivated'}"}


# ===== CATEGORIES =====

@router.post("/categories", response_model=CategoryResponse)
def create_category(
    category: CategoryCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Créer une catégorie (admin only)."""
    db_category = Category(**category.model_dump())
    db.add(db_category)
    db.commit()
    db.refresh(db_category)
    return db_category


@router.put("/categories/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    category_update: CategoryUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Mettre à jour une catégorie (admin only)."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    for field, value in category_update.model_dump(exclude_unset=True).items():
        setattr(category, field, value)
    
    db.commit()
    db.refresh(category)
    return category


@router.delete("/categories/{category_id}")
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Supprimer une catégorie (admin only)."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    db.delete(category)
    db.commit()
    return {"message": "Category deleted"}


# ===== GRAVITES =====

@router.post("/gravites", response_model=GraviteResponse)
def create_gravite(
    gravite: GraviteCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Créer une gravité (admin only)."""
    db_gravite = Gravite(**gravite.model_dump())
    db.add(db_gravite)
    db.commit()
    db.refresh(db_gravite)
    return db_gravite


@router.put("/gravites/{gravite_id}", response_model=GraviteResponse)
def update_gravite(
    gravite_id: int,
    gravite_update: GraviteUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Mettre à jour une gravité (admin only)."""
    gravite = db.query(Gravite).filter(Gravite.id == gravite_id).first()
    if not gravite:
        raise HTTPException(status_code=404, detail="Gravite not found")
    
    for field, value in gravite_update.model_dump(exclude_unset=True).items():
        setattr(gravite, field, value)
    
    db.commit()
    db.refresh(gravite)
    return gravite


@router.delete("/gravites/{gravite_id}")
def delete_gravite(
    gravite_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Supprimer une gravité (admin only)."""
    gravite = db.query(Gravite).filter(Gravite.id == gravite_id).first()
    if not gravite:
        raise HTTPException(status_code=404, detail="Gravite not found")
    
    db.delete(gravite)
    db.commit()
    return {"message": "Gravite deleted"}