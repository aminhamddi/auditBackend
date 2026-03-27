"""Modèle Audit."""

from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    Time,
    DECIMAL,
    DateTime,
    ForeignKey,
    JSON,
    Index,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Audit(Base):
    """Modèle audit OEE."""

    __tablename__ = "audits"

    id = Column(Integer, primary_key=True, index=True)
    plant_id = Column(Integer, ForeignKey("plants.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    auditeur_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=True)
    date_audit = Column(Date, nullable=False, index=True)
    heure_debut = Column(Time, nullable=True)
    heure_fin = Column(Time, nullable=True)
    score_global = Column(DECIMAL(5, 2), nullable=True)
    score_par_service = Column(JSON, nullable=True)
    score_par_categorie = Column(JSON, nullable=True)
    statut = Column(String(20), nullable=False, default="draft", index=True)
    nb_deviations = Column(Integer, default=0)
    nb_actions_generees = Column(Integer, default=0)
    commentaire_global = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    finalized_at = Column(DateTime(timezone=True), nullable=True)

    # Composite indexes for common dashboard query patterns
    __table_args__ = (
        Index("ix_audits_plant_statut_date", "plant_id", "statut", "date_audit"),
        Index("ix_audits_project_statut_date", "project_id", "statut", "date_audit"),
    )

    # Relations
    auditeur = relationship("User", back_populates="audits")
    reponses = relationship("Reponse", back_populates="audit")
    service = relationship("Service", back_populates="audits")
    plant_rel = relationship("Plant", back_populates="audits")
    project_rel = relationship("Project", back_populates="audits")

    @property
    def plant(self):
        return self.plant_rel

    @property
    def project(self):
        return self.project_rel

    def __repr__(self):
        plant_name = self.plant_rel.nom if self.plant_rel else "Unknown"
        return f"<Audit {self.id} - {plant_name} - {self.date_audit}>"
