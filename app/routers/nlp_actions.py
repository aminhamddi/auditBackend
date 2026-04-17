"""Routes API NLP pour génération d'actions correctives.

Endpoints disponibles :
- POST /api/nlp/analyze-comment : Tester analyse d'un commentaire
- POST /api/nlp/generate-actions/{audit_id} : Générer actions pour un audit
- GET /api/nlp/actions/{audit_id} : Récupérer actions générées
- GET /api/nlp/stats : Statistiques NLP globales
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Optional
from pydantic import BaseModel

from app.database import get_db
from app.models.audit import Audit
from app.models.reponse import Reponse
from app.models.action_corrective import ActionCorrective
from app.models.user import User
from app.utils.auth import get_current_active_user
from app.services.nlp_service import nlp_service
from app.services.action_templates import action_templates
from app.services.action_state_service import apply_action_transition


router = APIRouter(prefix="/api/nlp", tags=["NLP"])


# ===== SCHEMAS PYDANTIC =====


class CommentAnalysisRequest(BaseModel):
    """Requête d'analyse d'un commentaire."""

    text: str


class CommentAnalysisResponse(BaseModel):
    """Réponse analyse commentaire."""

    text_original: str
    text_clean: str
    keywords: List[str]
    sentiment: Dict
    categories: List[str]
    designation: str
    responsable: str
    confiance: float
    ml_used: bool


class ActionGenerationResponse(BaseModel):
    """Réponse génération d'actions."""

    message: str
    audit_id: int
    commentaires_analysed: int
    actions_generated: int
    actions: List[Dict]


class ActionResponse(BaseModel):
    """Réponse action corrective."""

    id: int
    audit_id: int
    titre: str
    description: Optional[str]
    type: str
    priorite: str
    responsable: Optional[str]
    designation: Optional[str]
    source: str
    ai_confidence: Optional[float]
    statut: str
    created_at: Optional[str]
    updated_at: Optional[str]

    class Config:
        from_attributes = True


# ===== ENDPOINTS =====


@router.post("/analyze-comment", response_model=CommentAnalysisResponse)
def analyze_comment(
    request: CommentAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
):
    """Analyser un commentaire texte (endpoint de test).

    Permet de tester l'analyse NLP d'un commentaire sans créer d'action.
    Utile pour débugger et comprendre le fonctionnement du NLP.

    Args:
        request: Commentaire à analyser
        current_user: Utilisateur authentifié

    Returns:
        Résultat complet de l'analyse NLP

    Example:
        POST /api/nlp/analyze-comment
        {
            "text": "Machine scanner défaillante, câbles usés, besoin formation"
        }

        Response:
        {
            "text_original": "Machine scanner défaillante...",
            "text_clean": "machine scanner défaillante câbles usés...",
            "keywords": ["machine", "scanner", "câbles", "formation"],
            "sentiment": {
                "sentiment": "Négatif",
                "score": -0.6,
                "confiance": 0.6
            },
            "categories": ["Maintenance", "Formation"],
            "designation": "DMI",
            "responsable": "Maintenance"
        }
    """
    if not request.text or len(request.text.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le commentaire doit contenir au moins 10 caractères",
        )

    # Analyser le commentaire
    result = nlp_service.analyze(request.text)

    if not result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Impossible d'analyser ce commentaire",
        )

    return result


@router.post("/generate-actions/{audit_id}", response_model=ActionGenerationResponse)
def generate_actions_for_audit(
    audit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """[DEPRECATED] Génération d'actions manuelle via endpoint NLP.

    Le flux officiel est désormais:
    - finaliser l'audit via /api/audits/{audit_id}/finalize
    - la génération NLP se fait une seule fois de manière idempotente

    Args:
        audit_id: ID de l'audit
        db: Session base de données
        current_user: Utilisateur authentifié

    Returns:
        Résumé de la génération avec liste des actions créées

    Raises:
        404: Audit non trouvé
        400: Aucun commentaire à analyser
    """
    # Vérifier audit existe
    audit = db.query(Audit).filter(Audit.id == audit_id).first()
    if not audit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Audit {audit_id} non trouvé",
        )

    commentaires_analysed = (
        db.query(Reponse)
        .filter(
            Reponse.audit_id == audit_id,
            Reponse.commentaire.isnot(None),
            Reponse.commentaire != "",
        )
        .count()
    )
    all_actions = (
        db.query(ActionCorrective)
        .filter(
            ActionCorrective.audit_id == audit_id,
            ActionCorrective.source == "ai_nlp",
        )
        .all()
    )

    return ActionGenerationResponse(
        message=(
            "Endpoint déprécié: la génération NLP est désormais déclenchée à la finalisation d'audit."
        ),
        audit_id=audit_id,
        commentaires_analysed=commentaires_analysed,
        actions_generated=0,
        actions=[
            {
                "id": action.id,
                "titre": action.titre,
                "type": action.type,
                "priorite": action.priorite,
                "designation": action.designation,
                "confiance": float(action.ai_confidence) if action.ai_confidence else 0.0,
            }
            for action in all_actions
        ],
    )


@router.get("/actions/all")
def get_all_actions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Toutes les actions (NLP + manuelles), paginées."""
    actions = (
        db.query(ActionCorrective)
        .order_by(ActionCorrective.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    result = []
    for action in actions:
        result.append(
            {
                "id": action.id,
                "audit_id": action.audit_id,
                "titre": action.titre,
                "description": action.description,
                "type": action.type,
                "priorite": action.priorite,
                "responsable": action.responsable,
                "designation": action.designation,
                "statut": action.statut,
                "source": action.source,
                "ai_confidence": float(action.ai_confidence)
                if action.ai_confidence
                else None,
                "date_echeance": action.date_echeance.isoformat()
                if action.date_echeance
                else None,
                "created_at": action.created_at.isoformat()
                if action.created_at
                else None,
            }
        )

    return result


@router.get("/actions/{audit_id}", response_model=List[ActionResponse])
def get_generated_actions(
    audit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Récupérer toutes les actions générées par NLP pour un audit.

    Permet de consulter les actions qui ont été générées automatiquement
    par le système NLP lors de la finalisation de l'audit.

    Args:
        audit_id: ID de l'audit
        db: Session base de données
        current_user: Utilisateur authentifié

    Returns:
        Liste des actions générées par IA

    Example:
        GET /api/nlp/actions/123

        Response:
        [
            {
                "id": 1,
                "audit_id": 123,
                "titre": "Réparation scanner",
                "type": "Maintenance",
                "priorite": "Haute",
                "source": "ai_nlp",
                "ai_confidence": 0.85,
                "statut": "ouverte"
            }
        ]
    """
    actions = (
        db.query(ActionCorrective)
        .filter(
            ActionCorrective.audit_id == audit_id,
            ActionCorrective.source == "ai_nlp",
        )
        .all()
    )

    return [
        ActionResponse(
            id=action.id,
            audit_id=action.audit_id,
            titre=action.titre,
            description=action.description,
            type=action.type,
            priorite=action.priorite,
            responsable=action.responsable,
            designation=action.designation,
            source=action.source,
            ai_confidence=float(action.ai_confidence) if action.ai_confidence else None,
            statut=action.statut,
            created_at=action.created_at.isoformat() if action.created_at else None,
            updated_at=action.updated_at.isoformat() if action.updated_at else None,
        )
        for action in actions
    ]


@router.get("/actions/{audit_id}/by-type")
def get_actions_by_type(
    audit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Récupérer actions groupées par type (Maintenance, Qualité, etc.).

    Args:
        audit_id: ID de l'audit
        db: Session base de données
        current_user: Utilisateur authentifié

    Returns:
        Dict avec actions groupées par type
    """
    actions = (
        db.query(ActionCorrective)
        .filter(
            ActionCorrective.audit_id == audit_id,
            ActionCorrective.source == "ai_nlp",
        )
        .all()
    )

    # Grouper par type
    grouped = {}
    for action in actions:
        if action.type not in grouped:
            grouped[action.type] = []
        grouped[action.type].append(
            {
                "id": action.id,
                "titre": action.titre,
                "priorite": action.priorite,
                "responsable": action.responsable,
            }
        )

    return {
        "audit_id": audit_id,
        "total_actions": len(actions),
        "actions_by_type": grouped,
    }


@router.get("/stats")
def get_nlp_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Statistiques globales NLP.

    Retourne des statistiques sur l'utilisation du module NLP :
    - Nombre total d'actions générées
    - Répartition par type
    - Répartition par priorité
    - Taux d'acceptation (actions non rejetées)

    Returns:
        Statistiques complètes NLP
    """
    # Total actions NLP
    total_actions = (
        db.query(ActionCorrective).filter(ActionCorrective.source == "ai_nlp").count()
    )

    # Par type
    actions_by_type = {}
    types = ["Maintenance", "Qualité", "Sécurité", "Formation", "Organisation"]
    for type_name in types:
        count = (
            db.query(ActionCorrective)
            .filter(
                ActionCorrective.source == "ai_nlp",
                ActionCorrective.type == type_name,
            )
            .count()
        )
        actions_by_type[type_name] = count

    # Par priorité
    actions_by_priority = {}
    priorities = ["Critique", "Haute", "Moyenne", "Basse"]
    for priority in priorities:
        count = (
            db.query(ActionCorrective)
            .filter(
                ActionCorrective.source == "ai_nlp",
                ActionCorrective.priorite == priority,
            )
            .count()
        )
        actions_by_priority[priority] = count

    # Taux acceptation (non rejetées)
    total_non_rejetees = (
        db.query(ActionCorrective)
        .filter(
            ActionCorrective.source == "ai_nlp",
            ActionCorrective.statut != "rejetee",
        )
        .count()
    )

    taux_acceptation = (
        (total_non_rejetees / total_actions * 100) if total_actions > 0 else 0
    )

    # Confiance moyenne réelle depuis la DB
    from sqlalchemy import func as sql_func

    avg_confidence = (
        db.query(sql_func.avg(ActionCorrective.ai_confidence))
        .filter(
            ActionCorrective.source == "ai_nlp",
            ActionCorrective.ai_confidence.isnot(None),
        )
        .scalar()
    )
    confiance_moyenne = round(float(avg_confidence), 2) if avg_confidence else 0.0

    return {
        "total_actions_nlp": total_actions,
        "actions_by_type": actions_by_type,
        "actions_by_priority": actions_by_priority,
        "taux_acceptation": round(taux_acceptation, 2),
        "confiance_moyenne": confiance_moyenne,
    }


@router.get("/templates")
def get_all_templates(current_user: User = Depends(get_current_active_user)):
    """Récupérer tous les templates disponibles.

    Utile pour la documentation et le debugging.

    Returns:
        Tous les templates par catégorie
    """
    templates = action_templates.get_all_templates()

    # Compter templates
    total = sum(len(t) for t in templates.values())

    return {
        "total_templates": total,
        "total_categories": len(templates),
        "templates": templates,
    }


@router.get("/templates/{category}")
def get_templates_by_category(
    category: str,
    current_user: User = Depends(get_current_active_user),
):
    """Récupérer templates d'une catégorie spécifique.

    Args:
        category: Nom de la catégorie (Maintenance, Qualité, etc.)

    Returns:
        Liste des templates de cette catégorie
    """
    templates = action_templates.get_templates_by_category(category)

    if not templates:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Catégorie '{category}' non trouvée",
        )

    return {
        "category": category,
        "total": len(templates),
        "templates": templates,
    }


@router.delete("/actions/{action_id}")
def delete_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Supprimer une action générée par NLP.

    Permet aux managers de rejeter une action non pertinente.

    Args:
        action_id: ID de l'action
        db: Session base de données
        current_user: Utilisateur authentifié

    Returns:
        Message de confirmation
    """
    action = db.query(ActionCorrective).filter(ActionCorrective.id == action_id).first()

    if not action:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Action {action_id} non trouvée",
        )

    # Vérifier que c'est une action NLP
    if action.source != "ai_nlp":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Seules les actions générées par IA peuvent être supprimées via cette route",
        )

    ok, error = apply_action_transition(action, "reject")
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    db.commit()

    return {
        "message": "Action rejetée avec succès",
        "action_id": action_id,
    }


@router.patch("/actions/{action_id}/accept")
def accept_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Accepter une action générée par NLP.

    Marque l'action comme acceptée et peut l'assigner.

    Args:
        action_id: ID de l'action
        db: Session base de données
        current_user: Utilisateur authentifié

    Returns:
        Action mise à jour
    """
    action = db.query(ActionCorrective).filter(ActionCorrective.id == action_id).first()

    if not action:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Action {action_id} non trouvée",
        )

    ok, error = apply_action_transition(action, "accept")
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    db.commit()

    return {
        "message": "Action acceptée",
        "action_id": action_id,
        "statut": action.statut,
    }
