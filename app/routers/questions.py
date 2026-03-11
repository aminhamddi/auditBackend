"""Routes Questions."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.question import Question
from app.models.category import Category
from app.models.gravite import Gravite

router = APIRouter(prefix="/api/questions", tags=["Questions"])


@router.get("")
def get_questions(db: Session = Depends(get_db)):
    """Récupérer toutes les questions."""
    questions = db.query(Question).order_by(Question.numero).all()
    return questions


@router.get("/categories")
def get_categories(db: Session = Depends(get_db)):
    """Récupérer toutes les catégories."""
    categories = db.query(Category).order_by(Category.ordre_affichage).all()
    return categories


@router.get("/gravites")
def get_gravites(db: Session = Depends(get_db)):
    """Récupérer toutes les gravités."""
    gravites = db.query(Gravite).order_by(Gravite.niveau).all()
    return gravites