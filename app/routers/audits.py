"""Routes CRUD Audits avec NLP intégré."""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.sql import func
from typing import List, Optional
from datetime import datetime
from decimal import Decimal
from app.database import get_db
from app.models.audit import Audit
from app.models.user import User
from app.models.reponse import Reponse
from app.models.question import Question
from app.models.gravite import Gravite
from app.models.category import Category
from app.models.plant import Plant
from app.models.service import Service
from app.schemas.audit import AuditCreate, AuditUpdate, AuditResponse
from app.schemas.reponse import ReponseBatchUpdate, ReponseResponse
from app.utils.auth import get_current_active_user
from app.websocket import manager


router = APIRouter(prefix="/api/audits", tags=["Audits"])


@router.post("", response_model=AuditResponse, status_code=status.HTTP_201_CREATED)
def create_audit(
    audit_data: AuditCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Créer un nouvel audit."""
    db_audit = Audit(
        plant_id=audit_data.plant_id,
        project_id=audit_data.project_id,
        auditeur_id=current_user.id,
        service_id=audit_data.service_id,
        date_audit=audit_data.date_audit,
        heure_debut=audit_data.heure_debut,
        heure_fin=audit_data.heure_fin,
        commentaire_global=audit_data.commentaire_global,
        statut="draft",
    )

    db.add(db_audit)
    db.commit()
    db.refresh(db_audit)

    return db_audit


@router.get("", response_model=List[AuditResponse])
def get_audits(
    plant: Optional[str] = Query(None),
    statut: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Récupérer liste des audits avec filtres."""
    query = db.query(Audit).options(
        joinedload(Audit.plant_rel),
        joinedload(Audit.project_rel),
        joinedload(Audit.auditeur),
    )

    # Filtres
    if plant:
        query = query.join(Plant, Audit.plant_id == Plant.id).filter(Plant.nom == plant)
    if statut:
        query = query.filter(Audit.statut == statut)
    if date_from:
        query = query.filter(Audit.date_audit >= date_from)
    if date_to:
        query = query.filter(Audit.date_audit <= date_to)

    # Auditeurs ne voient que leurs propres audits (pas les archives)
    if current_user.role not in ("admin", "manager"):
        query = query.filter(Audit.auditeur_id == current_user.id)
        if not statut:
            query = query.filter(Audit.statut != "archived")

    # Pagination
    audits = query.order_by(Audit.date_audit.desc()).offset(offset).limit(limit).all()

    return audits


@router.get("/{audit_id}", response_model=AuditResponse)
def get_audit(
    audit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Récupérer un audit par ID."""
    audit = (
        db.query(Audit)
        .options(
            joinedload(Audit.plant_rel),
            joinedload(Audit.project_rel),
        )
        .filter(Audit.id == audit_id)
        .first()
    )

    if not audit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Audit {audit_id} not found"
        )

    return audit


@router.put("/{audit_id}", response_model=AuditResponse)
def update_audit(
    audit_id: int,
    audit_update: AuditUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Mettre à jour un audit."""
    audit = db.query(Audit).filter(Audit.id == audit_id).first()

    if not audit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Audit {audit_id} not found"
        )

    # Vérifier que l'utilisateur est l'auditeur ou admin
    if audit.auditeur_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this audit",
        )

    # Mettre à jour les champs
    for field, value in audit_update.model_dump(exclude_unset=True).items():
        setattr(audit, field, value)

    db.commit()
    db.refresh(audit)

    return audit


@router.put("/{audit_id}/responses", response_model=List[ReponseResponse])
def update_audit_responses(
    audit_id: int,
    data: ReponseBatchUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Mettre à jour en lot les réponses d'un audit (brouillon)."""
    # 1. Vérifier existence audit
    audit = db.query(Audit).filter(Audit.id == audit_id).first()
    if not audit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Audit {audit_id} not found"
        )

    # 2. Vérifier autorisation
    if audit.auditeur_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this audit",
        )

    # 3. Upsert réponses
    saved_reponses = []
    for reponse_data in data.responses:
        # Chercher réponse existante
        reponse = (
            db.query(Reponse)
            .filter(
                Reponse.audit_id == audit_id,
                Reponse.question_id == reponse_data.question_id,
            )
            .first()
        )

        if reponse:
            # Update
            for field, value in reponse_data.model_dump(exclude_unset=True).items():
                setattr(reponse, field, value)
            saved_reponses.append(reponse)
        else:
            # Create
            new_reponse = Reponse(**reponse_data.model_dump())
            db.add(new_reponse)
            saved_reponses.append(new_reponse)

    db.commit()
    # Refresh is needed for returning responses
    for r in saved_reponses:
        db.refresh(r)

    return saved_reponses


@router.delete("/{audit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_audit(
    audit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Supprimer un audit (soft delete)."""
    audit = db.query(Audit).filter(Audit.id == audit_id).first()

    if not audit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Audit {audit_id} not found"
        )

    # Seul admin peut supprimer
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can delete audits",
        )

    # Soft delete
    audit.statut = "archived"
    db.commit()

    return None


@router.patch("/{audit_id}/finalize", response_model=AuditResponse)
async def finalize_audit(
    audit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Finaliser un audit, calculer scores et générer actions NLP."""
    audit = db.query(Audit).filter(Audit.id == audit_id).first()

    if not audit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Audit {audit_id} not found"
        )

    # Vérifier que l'utilisateur est l'auditeur ou admin
    if audit.auditeur_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to finalize this audit",
        )

    # Récupérer les réponses avec question et gravité associées
    reponses = (
        db.query(Reponse, Question, Gravite, Category)
        .join(Question, Reponse.question_id == Question.id)
        .join(Gravite, Question.gravite_id == Gravite.id)
        .join(Category, Question.categorie_id == Category.id)
        .filter(Reponse.audit_id == audit_id)
        .all()
    )

    if not reponses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot finalize audit without responses",
        )

    # Calculer scores pondérés par gravité, en excluant les NA
    scores = _calculate_scores(reponses)

    # Mettre à jour l'audit
    audit.statut = "finalized"
    audit.finalized_at = datetime.utcnow()
    audit.score_global = scores["score_global"]
    audit.score_par_categorie = scores["score_par_categorie"]
    audit.score_par_service = scores["score_par_service"]
    audit.nb_deviations = scores["nb_deviations"]

    db.commit()

    # ⚡ NOUVEAU : GÉNÉRATION AUTOMATIQUE ACTIONS NLP (SPRINT 4)
    nb_actions_generees = 0
    try:
        # Pass project target percentage if available
        target_percentage = (
            audit.project_rel.target_percentage
            if audit.project_rel and audit.project_rel.target_percentage
            else Decimal("0.85")
        )

        # In a real system, you might pass target_percentage to _generate_nlp_actions
        # or use it to filter/prioritize actions.
        # For now, we continue generating all qualified actions.
        nb_actions_generees = _generate_nlp_actions(audit_id, db)

        audit.nb_actions_generees = nb_actions_generees
        db.commit()
    except Exception as e:
        # Ne pas bloquer la finalisation si NLP échoue
        db.rollback()
        print(f"⚠️ Erreur NLP (non bloquant): {e}")

        import traceback

        traceback.print_exc()

    db.refresh(audit)

    # WebSocket broadcast temps réel
    plant_name = audit.plant_rel.nom if audit.plant_rel else "Unknown"
    await manager.broadcast_to_plant(
        {
            "type": "AUDIT_FINALIZED",
            "data": {
                "audit_id": audit.id,
                "score": float(audit.score_global),
                "plant": plant_name,
                "auditeur": current_user.nom,
                "nb_actions": nb_actions_generees,
                "date": audit.date_audit.isoformat() if audit.date_audit else None,
            },
        },
        plant_name,
    )

    return audit


def _calculate_scores(reponses):
    """Calculer les scores pondérés d'un audit.

    Formule Excel : score = sum(note * gravite.poids) / sum(5 * gravite.poids)
    Les réponses NA sont exclues du calcul.
    Les déviations sont comptées (AA, DMI, DMA).
    """
    # Accumulateurs globaux
    total_score = 0
    total_max = 0
    nb_deviations = 0

    # Accumulateurs par catégorie {cat_nom: {"score": int, "max": int}}
    par_categorie = {}
    # Accumulateurs par service {service: {"score": int, "max": int}}
    par_service = {}

    for reponse, question, gravite, category in reponses:
        # Compter les déviations
        if reponse.deviation:
            nb_deviations += 1

        # Exclure les NA du calcul de score
        if reponse.is_na:
            continue

        # Score pondéré : note * poids_gravite
        poids = gravite.poids
        note = reponse.note if reponse.note is not None else 0
        score = note * poids
        max_score = 5 * poids

        # Global
        total_score += score
        total_max += max_score

        # Par catégorie
        cat_nom = category.nom
        if cat_nom not in par_categorie:
            par_categorie[cat_nom] = {"score": 0, "max": 0}
        par_categorie[cat_nom]["score"] += score
        par_categorie[cat_nom]["max"] += max_score

        # Par service (une question peut avoir plusieurs services)
        for service in question.services:
            service_name = service.nom
            if service_name not in par_service:
                par_service[service_name] = {"score": 0, "max": 0}
            par_service[service_name]["score"] += score
            par_service[service_name]["max"] += max_score

    # Calculer les ratios (0-1)
    score_global = (
        Decimal(str(total_score / total_max)) if total_max > 0 else Decimal("0")
    )

    score_par_categorie = {}
    for cat_nom, vals in par_categorie.items():
        ratio = vals["score"] / vals["max"] if vals["max"] > 0 else 0
        score_par_categorie[cat_nom] = round(ratio, 4)

    score_par_service = {}
    for service, vals in par_service.items():
        ratio = vals["score"] / vals["max"] if vals["max"] > 0 else 0
        score_par_service[service] = round(ratio, 4)

    return {
        "score_global": round(score_global, 4),
        "score_par_categorie": score_par_categorie,
        "score_par_service": score_par_service,
        "nb_deviations": nb_deviations,
    }


def _generate_nlp_actions(audit_id: int, db: Session) -> int:
    """Générer actions correctives via NLP (SPRINT 4).

    Cette fonction :
    1. Récupère tous les commentaires de l'audit
    2. Analyse chaque commentaire avec NLP (sentiment, classification)
    3. Génère des actions correctives automatiquement
    4. Sauvegarde en base de données

    Returns:
        int: Nombre d'actions générées
    """
    # Import des services NLP (Sprint 4)
    try:
        from app.services.nlp_service import nlp_service
        from app.services.action_templates import action_templates
        from app.models.action_corrective import ActionCorrective
    except ImportError:
        print("Services NLP non disponibles (normal si Sprint 3)")
        return 0

    # Récupérer l'audit
    audit = db.query(Audit).filter(Audit.id == audit_id).first()
    if not audit:
        return 0

    # 🛑 SUPPRIMER LES ACTIONS IA EXISTANTES POUR CET AUDIT (Éviter doublons)
    db.query(ActionCorrective).filter(
        ActionCorrective.audit_id == audit_id, ActionCorrective.source == "ai_nlp"
    ).delete()
    db.commit()

    # Récupérer toutes les réponses avec commentaires
    reponses = (
        db.query(Reponse)
        .filter(
            Reponse.audit_id == audit_id,
            Reponse.commentaire.isnot(None),
            Reponse.commentaire != "",
        )
        .all()
    )

    if not reponses:
        print(f"Aucun commentaire à analyser pour audit {audit_id}")
        return 0

    print(f"Analyse NLP de {len(reponses)} commentaires...")

    actions_generees = 0

    for reponse in reponses:
        try:
            # Analyse NLP du commentaire
            nlp_result = nlp_service.analyze(reponse.commentaire)

            if not nlp_result:
                continue

            # Contexte pour génération d'actions
            service_name = audit.service.nom if audit.service else "production"
            plant_name = audit.plant_rel.nom if audit.plant_rel else "usine"
            context = {
                "machine": "équipement",
                "service": service_name,
                "zone": plant_name,
                "probleme": nlp_result.get("text_clean", "")[:100],
            }

            # Générer actions via templates
            actions = action_templates.generate_actions(nlp_result, context)

            # Créer actions en base de données
            for action_data in actions:
                action = ActionCorrective(
                    audit_id=audit.id,
                    reponse_id=reponse.id,
                    titre=action_data["titre"],
                    description=action_data["description"],
                    type=action_data["type"],
                    priorite=action_data["priorite"],
                    responsable=action_data["responsable"],
                    designation=action_data["designation"],
                    source="ai_nlp",
                    ai_confidence=action_data["confiance"],
                    statut="ouverte",
                )

                db.add(action)
                actions_generees += 1

                print(
                    f"Action créée: {action.titre} ({action.type}, {action.priorite})"
                )

        except Exception as e:
            print(f"Erreur analyse commentaire '{reponse.commentaire[:50]}...': {e}")
            continue

    # Commit toutes les actions
    if actions_generees > 0:
        db.commit()
        print(f"{actions_generees} actions correctives générées automatiquement!")

    return actions_generees
