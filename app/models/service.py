from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.database import Base
from sqlalchemy.orm import relationship


class Service(Base):
    """Modèle Service."""

    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String, unique=True, nullable=False)
    responsable_defaut = Column(String, nullable=True)
    actif = Column(Boolean, default=True)
    ordre_affichage = Column(Integer, nullable=True)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    # Relationships
    users = relationship("User", back_populates="service")
    questions = relationship(
        "Question", secondary="question_services", back_populates="services"
    )
    audits = relationship("Audit", back_populates="service")
