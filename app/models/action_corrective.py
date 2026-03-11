"""Modèle Action Corrective pour Sprint 4 NLP."""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, DECIMAL
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class ActionCorrective(Base):
    """Modèle action corrective générée manuellement ou par IA.

    Une action corrective peut être :
    - Créée manuellement par un manager
    - Générée automatiquement par le module NLP (source='ai_nlp')

    Types d'actions :
    - Maintenance : Réparations, entretien machines
    - Qualité : Non-conformités, contrôle qualité
    - Sécurité : Risques HSE, EPI, zones dangereuses
    - Formation : Compétences, procédures
    - Organisation : Process, communication

    Désignations possibles :
    - AA : Amélioration (non urgent)
    - DMI : Demande d'Intervention (problème à corriger)
    - DMA : Demande d'Approvisionnement (matériel manquant)

    Priorités :
    - Critique : Sécurité, arrêt production
    - Haute : Impact important
    - Moyenne : À traiter rapidement
    - Basse : Amélioration continue
    """

    __tablename__ = "actions_correctives"

    # ===== IDENTIFIANTS =====
    id = Column(Integer, primary_key=True, index=True)
    audit_id = Column(Integer, ForeignKey("audits.id"), nullable=False, index=True)
    reponse_id = Column(Integer, ForeignKey("reponses.id"), nullable=True)

    # ===== CONTENU =====
    titre = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    type = Column(
        String(50), nullable=False, index=True
    )  # Maintenance, Qualité, Sécurité, Formation, Organisation

    # ===== GESTION =====
    priorite = Column(
        String(20), nullable=False, index=True
    )  # Critique, Haute, Moyenne, Basse
    responsable = Column(String(100), nullable=True)  # Service responsable
    designation = Column(String(10), nullable=True)  # AA, DMI, DMA
    statut = Column(
        String(20), default="ouverte", index=True
    )  # ouverte, en_cours, fermee, rejetee

    # ===== IA / SOURCE =====
    source = Column(
        String(20), default="manual", index=True
    )  # manual, ai_nlp, ai_yolo, ai_ml
    ai_confidence = Column(
        DECIMAL(3, 2), nullable=True
    )  # Confiance IA (0.00 - 1.00)

    # ===== DATES =====
    date_echeance = Column(DateTime(timezone=True), nullable=True)
    date_cloture = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # ===== RELATIONS =====
    # audit = relationship("Audit", back_populates="actions")
    # reponse = relationship("Reponse", back_populates="actions")

    def __repr__(self):
        return f"<ActionCorrective {self.id} - {self.titre[:30]}... ({self.source})>"

    @property
    def is_ai_generated(self) -> bool:
        """Vérifier si l'action a été générée par IA."""
        return self.source in ["ai_nlp", "ai_yolo", "ai_ml"]

    @property
    def is_urgent(self) -> bool:
        """Vérifier si l'action est urgente."""
        return self.priorite in ["Critique", "Haute"]

    @property
    def is_closed(self) -> bool:
        """Vérifier si l'action est fermée."""
        return self.statut in ["fermee", "rejetee"]