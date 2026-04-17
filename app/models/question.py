"""Modèle Question."""

from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, ARRAY, Table
from sqlalchemy.orm import relationship
from app.database import Base


# Association table for many-to-many relationship between Question and Service
question_services = Table(
    "question_services",
    Base.metadata,
    Column("question_id", Integer, ForeignKey("questions.id"), primary_key=True),
    Column("service_id", Integer, ForeignKey("services.id"), primary_key=True),
)


class Question(Base):
    """Modèle question."""

    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(Integer, unique=True, nullable=False, index=True)
    texte = Column(Text, nullable=False)
    categorie_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    gravite_id = Column(Integer, ForeignKey("gravites.id"), nullable=False)
    statut = Column(String(20), default="active")

    # Configuration NLP par question
    ai_nlp_enabled = Column(Boolean, default=True, nullable=False)
    ai_nlp_keywords = Column(ARRAY(String), nullable=True)

    # Many-to-many relationship with Service
    services = relationship(
        "Service", secondary=question_services, back_populates="questions"
    )

    # Relationship with Gravite
    gravite = relationship("Gravite", back_populates="questions")
