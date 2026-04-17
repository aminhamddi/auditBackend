"""Service canonique de generation d'actions NLP pour les audits."""

import hashlib
from typing import Dict
from sqlalchemy.orm import Session, joinedload
from app.models.audit import Audit
from app.models.reponse import Reponse
from app.models.question import Question
from app.models.action_corrective import ActionCorrective
from app.services.nlp_service import nlp_service
from app.services.action_templates import action_templates
from app.config import settings


def build_ai_identity_key(audit_id: int, reponse_id: int, action_type: str, titre: str) -> str:
    """Construire une cle d'identite stable pour deduplication DB."""
    raw = f"{audit_id}:{reponse_id}:{action_type.strip().lower()}:{titre.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _merge_question_keywords(nlp_result: Dict, question: Question, commentaire: str) -> Dict:
    """Enrichir les keywords NLP avec les keywords configures sur la question."""
    result = dict(nlp_result)
    base_keywords = list(result.get("keywords", []))
    question_keywords = question.ai_nlp_keywords or []
    commentaire_lower = commentaire.lower()

    for keyword in question_keywords:
        if keyword and keyword.lower() in commentaire_lower:
            base_keywords.append(keyword)

    result["keywords"] = list(dict.fromkeys(base_keywords))
    return result


def generate_nlp_actions_for_audit(
    audit_id: int,
    db: Session,
    trigger: str = "finalize",
    allow_regeneration: bool = False,
) -> Dict:
    """Generer les actions NLP de maniere idempotente pour un audit.

    Args:
        audit_id: ID audit
        db: Session SQLAlchemy
        trigger: Origine de l'appel (finalize|manual)
        allow_regeneration: Autoriser regeneration si des actions existent deja

    Returns:
        Resume de generation
    """
    audit = (
        db.query(Audit)
        .options(joinedload(Audit.service), joinedload(Audit.plant_rel))
        .filter(Audit.id == audit_id)
        .first()
    )
    if not audit:
        return {
            "audit_found": False,
            "message": f"Audit {audit_id} introuvable",
            "generated_actions": 0,
            "total_actions": 0,
            "commentaires_analysed": 0,
            "skipped_reason": "audit_not_found",
        }

    existing_actions_count = (
        db.query(ActionCorrective)
        .filter(
            ActionCorrective.audit_id == audit_id,
            ActionCorrective.source == "ai_nlp",
        )
        .count()
    )

    # Finalize-only + one-time policy
    if trigger == "finalize" and existing_actions_count > 0 and not allow_regeneration:
        audit.nb_actions_generees = existing_actions_count
        db.commit()
        return {
            "audit_found": True,
            "message": "Actions NLP deja generees, regeneration ignoree",
            "generated_actions": 0,
            "total_actions": existing_actions_count,
            "commentaires_analysed": 0,
            "skipped_reason": "already_generated",
        }

    reponses = (
        db.query(Reponse, Question)
        .join(Question, Reponse.question_id == Question.id)
        .filter(
            Reponse.audit_id == audit_id,
            Reponse.commentaire.isnot(None),
            Reponse.commentaire != "",
            Question.ai_nlp_enabled.is_(True),
        )
        .all()
    )

    if not reponses:
        audit.nb_actions_generees = existing_actions_count
        db.commit()
        return {
            "audit_found": True,
            "message": "Aucun commentaire eligible pour NLP",
            "generated_actions": 0,
            "total_actions": existing_actions_count,
            "commentaires_analysed": 0,
            "skipped_reason": "no_comments",
        }

    generated_actions = 0
    commentaires_analysed = 0

    for reponse, question in reponses:
        nlp_result = nlp_service.analyze(reponse.commentaire)
        if not nlp_result:
            continue

        commentaires_analysed += 1
        nlp_result = _merge_question_keywords(nlp_result, question, reponse.commentaire)

        # Persist trace NLP pour observabilite
        reponse.ai_nlp_result = {
            "categories": nlp_result.get("categories", []),
            "confiance": nlp_result.get("confiance", 0.0),
            "ml_used": nlp_result.get("ml_used", False),
            "keywords": nlp_result.get("keywords", []),
            "config": {
                "sk_threshold": settings.NLP_SK_THRESHOLD,
                "rule_weight": settings.NLP_RULE_WEIGHT,
                "ml_weight": settings.NLP_ML_WEIGHT,
                "agreement_bonus": settings.NLP_AGREEMENT_BONUS,
                "max_categories": settings.NLP_MAX_CATEGORIES,
            },
        }

        context = {
            "machine": "equipement",
            "service": audit.service.nom if audit.service else "production",
            "zone": audit.plant_rel.nom if audit.plant_rel else "atelier",
            "probleme": nlp_result.get("text_clean", "")[:100],
        }

        actions = action_templates.generate_actions(nlp_result, context)

        for action_data in actions:
            identity_key = build_ai_identity_key(
                audit.id, reponse.id, action_data["type"], action_data["titre"]
            )

            existing = (
                db.query(ActionCorrective)
                .filter(
                    ActionCorrective.source == "ai_nlp",
                    ActionCorrective.ai_identity_key == identity_key,
                )
                .first()
            )
            if existing:
                continue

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
                ai_identity_key=identity_key,
                statut="ouverte",
            )
            db.add(action)
            generated_actions += 1

    db.commit()

    total_actions = (
        db.query(ActionCorrective)
        .filter(
            ActionCorrective.audit_id == audit_id,
            ActionCorrective.source == "ai_nlp",
        )
        .count()
    )
    audit.nb_actions_generees = total_actions
    db.commit()

    return {
        "audit_found": True,
        "message": "Actions NLP traitees",
        "generated_actions": generated_actions,
        "total_actions": total_actions,
        "commentaires_analysed": commentaires_analysed,
        "skipped_reason": None,
    }
