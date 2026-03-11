"""Routes Dashboard Manager - VERSION COMPLÈTE AVEC DONNÉES RÉELLES
Remplace les données mock par des calculs réels depuis la DB.

NOUVEAUX ENDPOINTS :
1. GET /api/dashboard/categories - Scores réels par catégorie (RadarChart)
2. GET /api/dashboard/heatmap - Matrice plant × catégorie (Heatmap)
3. GET /api/nlp/actions/all - Toutes les actions NLP (ActionsPage)
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract, and_
from datetime import datetime
from typing import Optional, List, Dict

from app.database import get_db
from app.models.audit import Audit
from app.models.user import User
from app.models.reponse import Reponse
from app.models.question import Question
from app.models.category import Category
from app.models.gravite import Gravite
from app.models.action_corrective import ActionCorrective
from app.utils.auth import get_current_active_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


# ==================== ENDPOINTS EXISTANTS ====================

@router.get("/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Statistiques globales dashboard."""
    
    # Récupérer plants depuis audits
    plants_query = db.query(User.plant).distinct().all()
    plants = [p[0] for p in plants_query] if plants_query else []
    
    if not plants:
        plants = ["Sousse", "Monastir", "Sfax"]
    
    # Stats par plant
    plants_stats = []
    current_month = datetime.now().month
    current_year = datetime.now().year
    
    for plant in plants:
        # Score moyen mois en cours
        score_current = db.query(func.avg(Audit.score_global)).filter(
            Audit.plant == plant,
            Audit.statut == "finalise",
            extract('month', Audit.date_audit) == current_month,
            extract('year', Audit.date_audit) == current_year
        ).scalar()
        
        # Nombre audits mois en cours
        audits_count = db.query(func.count(Audit.id)).filter(
            Audit.plant == plant,
            Audit.statut == "finalise",
            extract('month', Audit.date_audit) == current_month,
            extract('year', Audit.date_audit) == current_year
        ).scalar() or 0
        
        # Score mois précédent
        prev_month = current_month - 1 if current_month > 1 else 12
        prev_year = current_year if current_month > 1 else current_year - 1
        
        score_previous = db.query(func.avg(Audit.score_global)).filter(
            Audit.plant == plant,
            Audit.statut == "finalise",
            extract('month', Audit.date_audit) == prev_month,
            extract('year', Audit.date_audit) == prev_year
        ).scalar()
        
        # Calcul trend
        score_percent = round(float(score_current) * 100, 1) if score_current else 0
        score_prev_percent = round(float(score_previous) * 100, 1) if score_previous else score_percent
        trend = round(score_percent - score_prev_percent, 1)
        
        plants_stats.append({
            "name": plant,
            "score": score_percent,
            "audits_count": audits_count,
            "trend": trend
        })
    
    plants_stats.sort(key=lambda x: x['name'])
    
    return {
        "plants": plants_stats,
        "total_audits_month": sum(p["audits_count"] for p in plants_stats),
        "average_score": round(
            sum(p["score"] for p in plants_stats) / len(plants_stats), 1
        ) if plants_stats else 0,
        "last_updated": datetime.now().isoformat()
    }


@router.get("/charts")
def get_charts_data(
    months: int = Query(6, ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Données pour graphiques évolution scores."""
    
    plants_query = db.query(User.plant).distinct().all()
    plants = [p[0] for p in plants_query] if plants_query else []

    charts_data = []
    
    for i in range(months):
        current = datetime.now()
        month = current.month - i
        year = current.year
        
        if month <= 0:
            month += 12
            year -= 1
        
        month_str = f"{year}-{month:02d}"
        month_data = {"date": month_str}
        
        for plant in plants:
            score = db.query(func.avg(Audit.score_global)).filter(
                Audit.plant == plant,
                Audit.statut == "finalise",
                extract('month', Audit.date_audit) == month,
                extract('year', Audit.date_audit) == year
            ).scalar()
            
            month_data[plant] = round(float(score) * 100, 1) if score else 0
        
        charts_data.append(month_data)
    
    charts_data.reverse()
    
    return charts_data


@router.get("/plants")
def get_plants_list(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Liste de tous les plants actifs."""
    
    plants_query = db.query(User.plant).distinct().all()
    plants = [p[0] for p in plants_query] if plants_query else []
    
    return {
        "plants": plants,
        "total": len(plants)
    }


# ==================== NOUVEAUX ENDPOINTS (DONNÉES RÉELLES) ====================

@router.get("/categories")
def get_category_scores(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Scores RÉELS par catégorie pour RadarChart.
    
    Calcule les scores par catégorie depuis les réponses réelles.
    
    Logique :
    1. Pour chaque catégorie
    2. Pour chaque plant
    3. Calculer score moyen des questions de cette catégorie
    
    Returns:
        [
            {
                "category": "Objectif OEE",
                "Sousse": 85.5,
                "Monastir": 78.2,
                "Sfax": 82.0
            },
            ...
        ]
    """
    
    # Récupérer plants
    plants_query = db.query(User.plant).distinct().all()
    plants = [p[0] for p in plants_query] if plants_query else []

    # Récupérer catégories
    categories = db.query(Category).order_by(Category.ordre_affichage).all()
    
    if not categories:
        return []
    
    result = []
    
    for category in categories:
        cat_data = {"category": category.nom}
        
        for plant in plants:
            # Calculer score réel pour ce plant × catégorie
            score = _calculate_category_score(db, plant, category.id)
            cat_data[plant] = score
        
        result.append(cat_data)
    
    return result


def _calculate_category_score(db: Session, plant: str, category_id: int) -> float:
    """Calculer score d'une catégorie pour un plant.
    
    Args:
        db: Session DB
        plant: Nom du plant
        category_id: ID de la catégorie
    
    Returns:
        Score en pourcentage (0-100)
    
    Logique :
    1. Récupérer toutes les questions de cette catégorie
    2. Récupérer toutes les réponses pour ces questions (audits finalisés du plant)
    3. Calculer score moyen (en excluant les NA)
    """
    
    # Questions de cette catégorie
    questions = db.query(Question.id).filter(
        Question.categorie_id == category_id
    ).all()
    question_ids = [q[0] for q in questions]
    
    if not question_ids:
        return 0.0
    
    # Audits finalisés de ce plant (mois en cours)
    current_month = datetime.now().month
    current_year = datetime.now().year
    
    audits = db.query(Audit.id).filter(
        Audit.plant == plant,
        Audit.statut == "finalise",
        extract('month', Audit.date_audit) == current_month,
        extract('year', Audit.date_audit) == current_year
    ).all()
    audit_ids = [a[0] for a in audits]
    
    if not audit_ids:
        return 0.0
    
    # Réponses pour ces questions et audits (exclure NA)
    reponses = db.query(Reponse).filter(
        Reponse.audit_id.in_(audit_ids),
        Reponse.question_id.in_(question_ids),
        Reponse.is_na == False,  # Exclure NA
        Reponse.note.isnot(None)
    ).all()
    
    if not reponses:
        return 0.0
    
    # Calculer score moyen
    # Note sur 5 → convertir en pourcentage
    total_score = 0
    total_questions = 0
    
    for reponse in reponses:
        # Récupérer gravité de la question
        question = db.query(Question).filter(Question.id == reponse.question_id).first()
        if not question:
            continue
        
        gravite = db.query(Gravite).filter(Gravite.id == question.gravite_id).first()
        if not gravite:
            continue
        
        # Score : (note / 5) * 100 * poids_gravité
        note_percent = (reponse.note / 5.0) * 100
        score_pondere = note_percent * gravite.poids
        
        total_score += score_pondere
        total_questions += gravite.poids
    
    if total_questions == 0:
        return 0.0
    
    score_final = total_score / total_questions
    
    return round(score_final, 1)


@router.get("/heatmap")
def get_heatmap_data(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Matrice RÉELLE plant × catégorie pour Heatmap.
    
    Calcule les scores pour chaque combinaison plant/catégorie.
    
    Returns:
        [
            {
                "plant": "Sousse",
                "category": "Objectif OEE",
                "score": 85.5
            },
            {
                "plant": "Sousse",
                "category": "Réunion journalière",
                "score": 78.2
            },
            ...
        ]
    """
    
    # Récupérer plants
    plants_query = db.query(User.plant).distinct().all()
    plants = [p[0] for p in plants_query] if plants_query else []
    
    # Récupérer catégories (top 5 pour lisibilité heatmap)
    categories = db.query(Category).order_by(Category.ordre_affichage).limit(8).all()
    print(f"DEBUG: Plants = {plants}")
    print(f"DEBUG: Categories = {[c.nom for c in categories]}")
    result = []
    
    for plant in plants:
        for category in categories:
            score = _calculate_category_score(db, plant, category.id)
            result.append({
                "plant": plant,
                "category": category.nom,
                "score": score
            })
    
    return result


@router.get("/categories/{plant}")
def get_plant_category_scores(
    plant: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Scores par catégorie pour un plant spécifique.
    
    Utile pour affichage détaillé d'un plant.
    
    Args:
        plant: Nom du plant
    
    Returns:
        {
            "plant": "Sousse",
            "categories": [
                {"nom": "Objectif OEE", "score": 85.5},
                {"nom": "Réunion", "score": 78.2},
                ...
            ]
        }
    """
    
    categories = db.query(Category).order_by(Category.ordre_affichage).all()
    
    result = []
    for category in categories:
        score = _calculate_category_score(db, plant, category.id)
        result.append({
            "nom": category.nom,
            "score": score,
            "poids": category.poids_total
        })
    
    return {
        "plant": plant,
        "categories": result
    }
