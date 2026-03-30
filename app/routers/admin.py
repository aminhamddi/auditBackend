"""Routes Admin pour CRUD Questions, Users, Catégories, Gravités, Plants, Projects."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models.user import User
from app.models.question import Question
from app.models.category import Category
from app.models.gravite import Gravite
from app.models.service import Service
from app.models.plant import Plant
from app.models.project import Project
from app.schemas.question import QuestionCreate, QuestionUpdate, QuestionResponse
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse
from app.schemas.gravite import GraviteCreate, GraviteUpdate, GraviteResponse
from app.schemas.plant import PlantCreate, PlantUpdate, PlantResponse
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse
from app.utils.auth import get_current_active_user, get_password_hash

router = APIRouter(prefix="/api", tags=["Admin"])

ADMIN_MANAGER_ROLES = ("admin", "manager")


def require_admin_or_manager(current_user: User = Depends(get_current_active_user)):
    """Vérifier que l'utilisateur est admin ou manager."""
    if current_user.role not in ADMIN_MANAGER_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin ou Manager access required",
        )
    return current_user


def require_admin(current_user: User = Depends(get_current_active_user)):
    """Vérifier que l'utilisateur est admin uniquement (gestion utilisateurs)."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required"
        )
    return current_user


print(">>> Admin router loaded: require_admin_or_manager on non-user endpoints <<<")


# ===== PLANTS =====


@router.get("/plants", response_model=List[PlantResponse])
def get_plants(
    db: Session = Depends(get_db), user: User = Depends(require_admin_or_manager)
):
    """Liste tous les plants."""
    return db.query(Plant).order_by(Plant.ordre_affichage).all()


@router.post("/plants", response_model=PlantResponse)
def create_plant(
    plant: PlantCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin_or_manager),
):
    """Créer un plant."""
    db_plant = Plant(**plant.model_dump())
    db.add(db_plant)
    db.commit()
    db.refresh(db_plant)
    return db_plant


@router.put("/plants/{plant_id}", response_model=PlantResponse)
def update_plant(
    plant_id: int,
    plant_update: PlantUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin_or_manager),
):
    """Mettre à jour un plant."""
    plant = db.query(Plant).filter(Plant.id == plant_id).first()
    if not plant:
        raise HTTPException(status_code=404, detail="Plant not found")

    for field, value in plant_update.model_dump(exclude_unset=True).items():
        setattr(plant, field, value)

    db.commit()
    db.refresh(plant)
    return plant


@router.delete("/plants/{plant_id}")
def delete_plant(
    plant_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin_or_manager),
):
    """Supprimer un plant."""
    plant = db.query(Plant).filter(Plant.id == plant_id).first()
    if not plant:
        raise HTTPException(status_code=404, detail="Plant not found")

    db.delete(plant)
    db.commit()
    return {"message": "Plant deleted"}


# ===== PROJECTS =====


@router.get("/projects", response_model=List[ProjectResponse])
def get_projects(
    db: Session = Depends(get_db), user: User = Depends(require_admin_or_manager)
):
    """Liste tous les projects."""
    return db.query(Project).order_by(Project.ordre_affichage).all()


@router.post("/projects", response_model=ProjectResponse)
def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin_or_manager),
):
    """Créer un project."""
    db_project = Project(**project.model_dump())
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project


@router.put("/projects/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    project_update: ProjectUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin_or_manager),
):
    """Mettre à jour un project."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    for field, value in project_update.model_dump(exclude_unset=True).items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin_or_manager),
):
    """Supprimer un project."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    db.delete(project)
    db.commit()
    return {"message": "Project deleted"}


# ===== QUESTIONS =====


@router.post("/questions", response_model=QuestionResponse)
def create_question(
    question: QuestionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin_or_manager),
):
    """Créer une question."""
    question_data = question.model_dump()
    service_ids = question_data.pop("service_ids", [])

    db_question = Question(**question_data)
    db.add(db_question)
    db.commit()

    if service_ids:
        services = db.query(Service).filter(Service.id.in_(service_ids)).all()
        db_question.services = services
        db.commit()
        db.refresh(db_question)

    return db_question


@router.put("/questions/{question_id}", response_model=QuestionResponse)
def update_question(
    question_id: int,
    question_update: QuestionUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin_or_manager),
):
    """Mettre à jour une question."""
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    question_data = question_update.model_dump(exclude_unset=True)
    service_ids = question_data.pop("service_ids", None)

    for field, value in question_data.items():
        setattr(question, field, value)

    if service_ids is not None:
        services = db.query(Service).filter(Service.id.in_(service_ids)).all()
        question.services = services

    db.commit()
    db.refresh(question)
    return question


@router.delete("/questions/{question_id}")
def delete_question(
    question_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin_or_manager),
):
    """Supprimer une question."""
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    db.delete(question)
    db.commit()
    return {"message": "Question deleted"}


# ===== USERS — ADMIN ONLY =====


@router.get("/users", response_model=List[dict])
def get_users(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """Liste tous les users (admin only)."""
    users = db.query(User).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "nom": u.nom,
            "role": u.role,
            "plant": u.plant,
            "plant_id": u.plant_id,
            "service_id": u.service_id,
            "actif": u.actif,
            "created_at": u.created_at,
        }
        for u in users
    ]


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    user_data: dict,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Mettre à jour un user (admin only)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if "password" in user_data and user_data["password"]:
        user.password_hash = get_password_hash(user_data["password"])

    for field in ["email", "nom", "role", "plant_id", "service_id"]:
        if field in user_data:
            setattr(user, field, user_data[field])

    db.commit()
    db.refresh(user)
    return {"message": "User updated"}


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)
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
    user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)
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
    user: User = Depends(require_admin_or_manager),
):
    """Créer une catégorie."""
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
    user: User = Depends(require_admin_or_manager),
):
    """Mettre à jour une catégorie."""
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
    user: User = Depends(require_admin_or_manager),
):
    """Supprimer une catégorie."""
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
    user: User = Depends(require_admin_or_manager),
):
    """Créer une gravité."""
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
    user: User = Depends(require_admin_or_manager),
):
    """Mettre à jour une gravité."""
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
    user: User = Depends(require_admin_or_manager),
):
    """Supprimer une gravité."""
    gravite = db.query(Gravite).filter(Gravite.id == gravite_id).first()
    if not gravite:
        raise HTTPException(status_code=404, detail="Gravite not found")

    db.delete(gravite)
    db.commit()
    return {"message": "Gravite deleted"}
