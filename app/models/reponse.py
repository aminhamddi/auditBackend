"""Modèle Reponse avec support NA."""
from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, JSON, DateTime, CheckConstraint, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Reponse(Base):
    """Modèle réponse à une question d'audit."""
    
    __tablename__ = "reponses"
    
    id = Column(Integer, primary_key=True, index=True)
    audit_id = Column(Integer, ForeignKey("audits.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False, index=True)
    
    # Note (nullable si NA)
    note = Column(Integer, nullable=True)
    
    # Support NA (NOUVEAU)
    is_na = Column(Boolean, default=False, nullable=False)
    raison_na = Column(Text, nullable=True)
    
    # Déviation
    deviation = Column(Boolean, default=False)
    designation = Column(String(10), nullable=True)  # AA, DMI, DMA
    
    # Commentaire et photos
    commentaire = Column(Text, nullable=True)
    photos = Column(ARRAY(String), nullable=True)  # Array URLs
    
    # Résultats IA (pour Sprint 4-5)
    ai_vision_result = Column(JSON, nullable=True)
    ai_nlp_result = Column(JSON, nullable=True)
    
    # Métadonnées
    temps_reponse_sec = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Contrainte : note OU is_na (pas les deux)
    __table_args__ = (
        CheckConstraint(
            '(note IS NOT NULL AND is_na = FALSE) OR (note IS NULL AND is_na = TRUE)',
            name='check_note_or_na'
        ),
    )
    
    # Relations
    audit = relationship("Audit", back_populates="reponses")
    question = relationship("Question")
    
    def __repr__(self):
        return f"<Reponse audit={self.audit_id} question={self.question_id} note={self.note} is_na={self.is_na}>"