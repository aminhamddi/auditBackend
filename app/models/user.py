"""Modèle User."""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.database import Base
from sqlalchemy.orm import relationship


class User(Base):
    """Modèle utilisateur."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    nom = Column(String(100), nullable=False)
    role = Column(
        String(20), nullable=False
    )  # admin, manager, auditeur, responsable, lecteur
    service_id = Column(Integer, ForeignKey("services.id"), nullable=True)
    plant_id = Column(Integer, ForeignKey("plants.id"), nullable=True)
    actif = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    audits = relationship("Audit", back_populates="auditeur")
    service = relationship("Service", back_populates="users")
    plant_rel = relationship("Plant", back_populates="users")

    @property
    def plant(self):
        return self.plant_rel.nom if self.plant_rel else None

    def __repr__(self):
        return f"<User {self.email}>"
