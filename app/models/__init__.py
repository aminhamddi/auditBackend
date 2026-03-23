"""Import all models for SQLAlchemy metadata discovery."""

from app.models.service import Service
from app.models.user import User
from app.models.category import Category
from app.models.gravite import Gravite
from app.models.question import Question, question_services
from app.models.audit import Audit
from app.models.reponse import Reponse
from app.models.action_corrective import ActionCorrective
from app.models.plant import Plant
from app.models.project import Project

__all__ = [
    "Service",
    "User",
    "Category",
    "Gravite",
    "Question",
    "question_services",
    "Audit",
    "Reponse",
    "ActionCorrective",
    "Plant",
    "Project",
]
