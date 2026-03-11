"""Modèle Audit."""
from sqlalchemy import Column, Integer, String, Date, Time, DECIMAL, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Audit(Base):
    """Modèle audit OEE."""
    
    __tablename__ = "audits"
    
    id = Column(Integer, primary_key=True, index=True)
    plant = Column(String(50), nullable=False, index=True)
    auditeur_id = Column(Integer, ForeignKey("users.id"), nullable=False)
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
    
    # Relations
    auditeur = relationship("User", back_populates="audits")
    reponses = relationship("Reponse", back_populates="audit")
    
    def __repr__(self):
        return f"<Audit {self.id} - {self.plant} - {self.date_audit}>"