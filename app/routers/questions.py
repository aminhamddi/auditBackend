"""Routes Questions."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List
from app.database import get_db
from app.models.question import Question
from app.models.category import Category
from app.models.gravite import Gravite
from app.schemas.question import QuestionResponse
from app.schemas.category import CategoryResponse
from app.schemas.gravite import GraviteResponse

router = APIRouter(prefix="/api/questions", tags=["Questions"])


@router.get("", response_model=List[QuestionResponse])
def get_questions(db: Session = Depends(get_db)):
    """Récupérer toutes les questions."""
    questions = (
        db.query(Question)
        .options(joinedload(Question.services))
        .order_by(Question.numero)
        .all()
    )
    return questions


@router.get("/categories", response_model=List[CategoryResponse])
def get_categories(db: Session = Depends(get_db)):
    """Récupérer toutes les catégories."""
    categories = db.query(Category).order_by(Category.ordre_affichage).all()
    return categories


@router.get("/gravites", response_model=List[GraviteResponse])
def get_gravites(db: Session = Depends(get_db)):
    """Récupérer toutes les gravités."""
    gravites = db.query(Gravite).order_by(Gravite.niveau).all()
    return gravites


@router.get("/{question_id}", response_model=QuestionResponse)
def get_question(question_id: int, db: Session = Depends(get_db)):
    """Récupérer une question par son ID."""
    question = (
        db.query(Question)
        .options(joinedload(Question.services))
        .filter(Question.id == question_id)
        .first()
    )
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Question not found"
        )

    # Debug: Check the question object attributes
    print(f"Question object attributes: {dir(question)}")

    return question
