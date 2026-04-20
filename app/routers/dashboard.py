"""Routes Dashboard Manager - VERSION COMPLÈTE AVEC DONNÉES RÉELLES
Remplace les données mock par des calculs réels depuis la DB.

NOUVEAUX ENDPOINTS :
1. GET /api/dashboard/categories - Scores réels par catégorie (RadarChart)
2. GET /api/dashboard/heatmap - Matrice plant × catégorie (Heatmap)
3. GET /api/nlp/actions/all - Toutes les actions NLP (ActionsPage)
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date
from cachetools import TTLCache

from app.database import get_db
from app.models.audit import Audit
from app.models.user import User
from app.models.reponse import Reponse
from app.models.question import Question, question_services
from app.models.category import Category
from app.models.service import Service
from app.models.gravite import Gravite
from app.models.plant import Plant
from app.models.project import Project
from app.utils.auth import get_current_active_user
from app.services.action_state_service import apply_action_transition
from sqlalchemy import distinct

# Cache dashboard data for 60 seconds
_dashboard_cache = TTLCache(maxsize=32, ttl=60)

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


# ==================== ENDPOINTS EXISTANTS ====================


@router.get("/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)
):
    """Statistiques globales dashboard."""

    # Récupérer plants depuis la table Plant
    plants_query = db.query(distinct(Plant.nom)).order_by(Plant.nom).all()
    plants = [p[0] for p in plants_query] if plants_query else []

    if not plants:
        plants = ["Sousse", "Monastir", "Sfax"]

    # Stats par plant
    plants_stats = []
    current_month = datetime.now().month
    current_year = datetime.now().year

    # Calculate date ranges for index-friendly queries
    start_date = date(current_year, current_month, 1)
    if current_month == 12:
        end_date = date(current_year + 1, 1, 1)
    else:
        end_date = date(current_year, current_month + 1, 1)

    prev_month = current_month - 1 if current_month > 1 else 12
    prev_year = current_year if current_month > 1 else current_year - 1
    prev_start_date = date(prev_year, prev_month, 1)
    if prev_month == 12:
        prev_end_date = date(prev_year + 1, 1, 1)
    else:
        prev_end_date = date(prev_year, prev_month + 1, 1)

    # Pre-load all plants once
    plants_dict = {
        p.nom: p for p in db.query(Plant).filter(Plant.nom.in_(plants)).all()
    }

    for plant in plants:
        plant_obj = plants_dict.get(plant)
        if not plant_obj:
            continue
        plant_id = plant_obj.id

        # Score moyen mois en cours
        score_current = (
            db.query(func.avg(Audit.score_global))
            .filter(
                Audit.plant_id == plant_id,
                Audit.statut == "finalized",
                Audit.date_audit >= start_date,
                Audit.date_audit < end_date,
            )
            .scalar()
        )

        # Nombre audits mois en cours
        audits_count = (
            db.query(func.count(Audit.id))
            .filter(
                Audit.plant_id == plant_id,
                Audit.statut == "finalized",
                Audit.date_audit >= start_date,
                Audit.date_audit < end_date,
            )
            .scalar()
            or 0
        )

        # Score mois précédent
        score_previous = (
            db.query(func.avg(Audit.score_global))
            .filter(
                Audit.plant_id == plant_id,
                Audit.statut == "finalized",
                Audit.date_audit >= prev_start_date,
                Audit.date_audit < prev_end_date,
            )
            .scalar()
        )

        # Calcul trend
        score_percent = round(float(score_current) * 100, 1) if score_current else 0
        score_prev_percent = (
            round(float(score_previous) * 100, 1) if score_previous else score_percent
        )
        trend = round(score_percent - score_prev_percent, 1)

        plants_stats.append(
            {
                "name": plant,
                "score": score_percent,
                "audits_count": audits_count,
                "trend": trend,
                "target": round(float(plant_obj.target) * 100, 1)
                if plant_obj.target
                else 85,
                "st_target": round(float(plant_obj.st_target) * 100, 1)
                if plant_obj.st_target
                else 95,
            }
        )

    plants_stats.sort(key=lambda x: x["name"])

    return {
        "plants": plants_stats,
        "total_audits_month": sum(p["audits_count"] for p in plants_stats),
        "average_score": round(
            sum(p["score"] for p in plants_stats) / len(plants_stats), 1
        )
        if plants_stats
        else 0,
        "last_updated": datetime.now().isoformat(),
    }


@router.get("/charts")
def get_charts_data(
    months: int = Query(6, ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Données pour graphiques évolution scores."""

    plants_query = db.query(distinct(Plant.nom)).order_by(Plant.nom).all()
    plants = [p[0] for p in plants_query] if plants_query else []

    # Pre-load all plants once
    plants_dict = {
        p.nom: p for p in db.query(Plant).filter(Plant.nom.in_(plants)).all()
    }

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

        # Calculate date range for this month
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)

        for plant_name in plants:
            # Resolve plant name to ID using pre-loaded dict
            plant_obj = plants_dict.get(plant_name)
            if not plant_obj:
                month_data[plant_name] = 0
                continue

            score = (
                db.query(func.avg(Audit.score_global))
                .filter(
                    Audit.plant_id == plant_obj.id,
                    Audit.statut == "finalized",
                    Audit.date_audit >= start_date,
                    Audit.date_audit < end_date,
                )
                .scalar()
            )

            month_data[plant_name] = round(float(score) * 100, 1) if score else 0

        charts_data.append(month_data)

    charts_data.reverse()

    return charts_data


@router.get("/plants")
def get_plants_list(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)
):
    """Liste de tous les plants actifs."""

    plants_query = db.query(distinct(Plant.nom)).order_by(Plant.nom).all()
    plants = [p[0] for p in plants_query] if plants_query else []

    return {"plants": plants, "total": len(plants)}


# ==================== NOUVEAUX ENDPOINTS (DONNÉES RÉELLES) ====================


@router.get("/categories")
def get_category_scores(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)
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
    plants_query = db.query(distinct(Plant.nom)).order_by(Plant.nom).all()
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
    now = datetime.now()
    start_date = date(now.year, now.month, 1)
    if now.month == 12:
        end_date = date(now.year + 1, 1, 1)
    else:
        end_date = date(now.year, now.month + 1, 1)

    result = (
        db.query(
            func.sum(Reponse.note * Gravite.poids).label("total_score"),
            func.sum(Gravite.poids * 5).label("max_possible"),
        )
        .join(Audit, Reponse.audit_id == Audit.id)
        .join(Question, Reponse.question_id == Question.id)
        .join(Gravite, Question.gravite_id == Gravite.id)
        .join(Plant, Audit.plant_id == Plant.id)
        .filter(
            Plant.nom == plant,
            Question.categorie_id == category_id,
            Audit.statut == "finalized",
            Audit.date_audit >= start_date,
            Audit.date_audit < end_date,
            Reponse.is_na.is_(False),
            Reponse.note.isnot(None),
        )
        .one()
    )

    if result.total_score is None or result.max_possible == 0:
        return 0.0
    return round(float(result.total_score) / float(result.max_possible) * 100, 1)


def _calculate_service_score(db: Session, plant: str, service_id: int) -> float:
    """Calculer score d'un service pour un plant.

    Args:
        db: Session DB
        plant: Nom du plant
        service_id: ID de la service

    Returns:
        Score en pourcentage (0-100)

    Logique :
    1. Récupérer toutes les questions de ce service
    2. Récupérer toutes les réponses pour ces questions (audits finalisés du plant)
    3. Calculer score moyen (en excluant les NA)
    """
    now = datetime.now()
    start_date = date(now.year, now.month, 1)
    if now.month == 12:
        end_date = date(now.year + 1, 1, 1)
    else:
        end_date = date(now.year, now.month + 1, 1)

    result = (
        db.query(
            func.sum(Reponse.note * Gravite.poids).label("total_score"),
            func.sum(Gravite.poids * 5).label("max_possible"),
        )
        .join(Audit, Reponse.audit_id == Audit.id)
        .join(Question, Reponse.question_id == Question.id)
        .join(Gravite, Question.gravite_id == Gravite.id)
        .join(Plant, Audit.plant_id == Plant.id)
        .join(question_services, Question.id == question_services.c.question_id)
        .filter(
            Plant.nom == plant,
            question_services.c.service_id == service_id,
            Audit.statut == "finalized",
            Audit.date_audit >= start_date,
            Audit.date_audit < end_date,
            Reponse.is_na.is_(False),
            Reponse.note.isnot(None),
        )
        .one()
    )

    if result.total_score is None or result.max_possible == 0:
        return 0.0
    return round(float(result.total_score) / float(result.max_possible) * 100, 1)


@router.get("/heatmap")
def get_heatmap_data(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)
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
    plants_query = db.query(distinct(Plant.nom)).order_by(Plant.nom).all()
    plants = [p[0] for p in plants_query] if plants_query else []

    # Récupérer catégories (top 5 pour lisibilité heatmap)
    categories = db.query(Category).order_by(Category.ordre_affichage).limit(8).all()
    result = []

    for plant in plants:
        for category in categories:
            score = _calculate_category_score(db, plant, category.id)
            result.append({"plant": plant, "category": category.nom, "score": score})

    return result


@router.get("/categories/{plant}")
def get_plant_category_scores(
    plant: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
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
        result.append(
            {"nom": category.nom, "score": score, "poids": category.poids_total}
        )

    return {"plant": plant, "categories": result}


@router.get("/heatmapServices")
def get_heatmap_services_data(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)
):
    """Matrice RÉELLE plant × Service pour Heatmap.

    Calcule les scores pour chaque combinaison plant/Service.

    Returns:
        [
            {
                "plant": "Sousse",
                "category": "Production",
                "score": 85.5
            },
            {
                "plant": "Sousse",
                "category": "Formation",
                "score": 78.2
            },
            ...
        ]
    """

    # Récupérer plants
    plants_query = db.query(distinct(Plant.nom)).order_by(Plant.nom).all()
    plants = [p[0] for p in plants_query] if plants_query else []

    # Récupérer catégories (top 5 pour lisibilité heatmap)
    services = db.query(Service).order_by(Service.ordre_affichage).limit(8).all()
    result = []

    for plant in plants:
        for service in services:
            score = _calculate_service_score(db, plant, service.id)
            result.append({"plant": plant, "service": service.nom, "score": score})

    return result


@router.get("/services/{plant}")
def get_plant_service_scores(
    plant: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Scores par service pour un plant spécifique.

    Utile pour affichage détaillé d'un plant.

    Args:
        plant: Nom du plant

    Returns:
        {
            "plant": "Sousse",
            "services": [
                {"nom": "Production", "score": 85.5},
                {"nom": "Formation", "score": 78.2},
                ...
            ]
        }
    """

    services = db.query(Service).order_by(Service.ordre_affichage).all()

    result = []
    for service in services:
        score = _calculate_service_score(db, plant, service.id)
        result.append({"nom": service.nom, "score": score})

    return {"plant": plant, "services": result}


@router.get("/ranking/site")
def get_site_ranking(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Classement des plants par score avec target/st_target.

    Returns:
        [
            {"name": "Sfax", "score": 91.9, "target": 85, "st_target": 95, "rank": 1},
            ...
        ]
    """
    plants = db.query(Plant).filter(Plant.actif).order_by(Plant.ordre_affichage).all()
    current_month = datetime.now().month
    current_year = datetime.now().year

    # Calculate date ranges for index-friendly queries
    start_date = date(current_year, current_month, 1)
    if current_month == 12:
        end_date = date(current_year + 1, 1, 1)
    else:
        end_date = date(current_year, current_month + 1, 1)

    rankings = []
    for plant in plants:
        score = (
            db.query(func.avg(Audit.score_global))
            .filter(
                Audit.plant_id == plant.id,
                Audit.statut == "finalized",
                Audit.date_audit >= start_date,
                Audit.date_audit < end_date,
            )
            .scalar()
        )
        score_pct = round(float(score) * 100, 2) if score else 0
        target = round(float(plant.target) * 100, 1) if plant.target else 85
        st_target = round(float(plant.st_target) * 100, 1) if plant.st_target else 95

        rankings.append(
            {
                "name": plant.nom,
                "score": score_pct,
                "target": target,
                "st_target": st_target,
            }
        )

    # Sort by score descending, assign rank
    rankings.sort(key=lambda x: x["score"], reverse=True)
    for i, r in enumerate(rankings):
        r["rank"] = i + 1

    return rankings


@router.get("/ranking/project")
def get_project_ranking(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Classement des projets par score avec target/st_target.

    Returns:
        [
            {"name": "OEM Sup-Ger", "score": 94.3, "target": 90, "st_target": 95, "rank": 1, "medal": "🥇"},
            ...
        ]
    """
    projects = (
        db.query(Project).filter(Project.actif).order_by(Project.ordre_affichage).all()
    )
    current_month = datetime.now().month
    current_year = datetime.now().year

    # Calculate date ranges for index-friendly queries
    start_date = date(current_year, current_month, 1)
    if current_month == 12:
        end_date = date(current_year + 1, 1, 1)
    else:
        end_date = date(current_year, current_month + 1, 1)

    rankings = []
    for project in projects:
        score = (
            db.query(func.avg(Audit.score_global))
            .filter(
                Audit.project_id == project.id,
                Audit.statut == "finalized",
                Audit.date_audit >= start_date,
                Audit.date_audit < end_date,
            )
            .scalar()
        )
        score_pct = round(float(score) * 100, 2) if score is not None else None

        rankings.append(
            {
                "name": project.nom,
                "score": score_pct,
                "target": 90,
                "st_target": 95,
            }
        )

    # Remove projects with no audits, then sort by score descending
    rankings = [r for r in rankings if r["score"] is not None]
    rankings.sort(key=lambda x: x["score"], reverse=True)
    medals = ["🥇", "🥈", "🥉"]
    for i, r in enumerate(rankings):
        r["rank"] = i + 1
        r["medal"] = medals[i] if i < 3 else ""

    return rankings


@router.get("/plants/{plant_name}/history")
def get_plant_history(
    plant_name: str,
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Historique mensuel des scores pour un plant spécifique.

    Args:
        plant_name: Nom du plant
        months: Nombre de mois à retourner (défaut 6, max 24)

    Returns:
        {
            "plant": "Sousse",
            "target": 85,
            "st_target": 95,
            "months": [
                {"month": "2026-01", "score": 85.2, "audits": 3},
                ...
            ]
        }
    """
    plant = db.query(Plant).filter(Plant.nom == plant_name).first()
    if not plant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Plant '{plant_name}' non trouvé",
        )

    plant_id = plant.id
    history = []

    for i in range(months):
        current = datetime.now()
        month = current.month - i
        year = current.year

        if month <= 0:
            month += 12
            year -= 1

        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)

        month_str = f"{year}-{month:02d}"

        result = (
            db.query(
                func.avg(Audit.score_global).label("avg_score"),
                func.count(Audit.id).label("count"),
            )
            .filter(
                Audit.plant_id == plant_id,
                Audit.statut == "finalized",
                Audit.date_audit >= start_date,
                Audit.date_audit < end_date,
            )
            .first()
        )

        history.append(
            {
                "month": month_str,
                "score": round(float(result.avg_score) * 100, 1)
                if result.avg_score
                else 0.0,
                "audits": result.count or 0,
            }
        )

    history.reverse()

    return {
        "plant": plant_name,
        "target": round(float(plant.target) * 100, 1) if plant.target else 85,
        "st_target": round(float(plant.st_target) * 100, 1) if plant.st_target else 95,
        "months": history,
    }


@router.get("/plants/all-history")
def get_all_plants_history(
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Historique mensuel pour tous les plants.

    Args:
        months: Nombre de mois à retourner (défaut 6)

    Returns:
        {
            "plants": [
                {
                    "name": "Sousse",
                    "target": 85,
                    "st_target": 95,
                    "months": [...]
                },
                ...
            ]
        }
    """
    plants = db.query(Plant).filter(Plant.actif).order_by(Plant.ordre_affichage).all()
    plants_data = []

    for plant in plants:
        plant_id = plant.id
        history = []

        for i in range(months):
            current = datetime.now()
            month = current.month - i
            year = current.year

            if month <= 0:
                month += 12
                year -= 1

            start_date = date(year, month, 1)
            if month == 12:
                end_date = date(year + 1, 1, 1)
            else:
                end_date = date(year, month + 1, 1)

            month_str = f"{year}-{month:02d}"

            result = (
                db.query(
                    func.avg(Audit.score_global).label("avg_score"),
                    func.count(Audit.id).label("count"),
                )
                .filter(
                    Audit.plant_id == plant_id,
                    Audit.statut == "finalized",
                    Audit.date_audit >= start_date,
                    Audit.date_audit < end_date,
                )
                .first()
            )

            history.append(
                {
                    "month": month_str,
                    "score": round(float(result.avg_score) * 100, 1)
                    if result.avg_score
                    else 0.0,
                    "audits": result.count or 0,
                }
            )

        history.reverse()

        plants_data.append(
            {
                "name": plant.nom,
                "target": round(float(plant.target) * 100, 1) if plant.target else 85,
                "st_target": round(float(plant.st_target) * 100, 1)
                if plant.st_target
                else 95,
                "months": history,
            }
        )

    return {"plants": plants_data}


@router.get("/projects/all-history")
def get_all_projects_history(
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Historique mensuel pour tous les projets.

    Args:
        months: Nombre de mois à retourner (défaut 6)

    Returns:
        {
            "projects": [
                {
                    "id": 1,
                    "name": "OEM Sup-Ger",
                    "target": 90,
                    "months": [...]
                },
                ...
            ]
        }
    """
    projects = (
        db.query(Project).filter(Project.actif).order_by(Project.ordre_affichage).all()
    )
    projects_data = []

    for project in projects:
        project_id = project.id
        history = []

        for i in range(months):
            current = datetime.now()
            month = current.month - i
            year = current.year

            if month <= 0:
                month += 12
                year -= 1

            start_date = date(year, month, 1)
            if month == 12:
                end_date = date(year + 1, 1, 1)
            else:
                end_date = date(year, month + 1, 1)

            month_str = f"{year}-{month:02d}"

            result = (
                db.query(
                    func.avg(Audit.score_global).label("avg_score"),
                    func.count(Audit.id).label("count"),
                )
                .filter(
                    Audit.project_id == project_id,
                    Audit.statut == "finalized",
                    Audit.date_audit >= start_date,
                    Audit.date_audit < end_date,
                )
                .first()
            )

            history.append(
                {
                    "month": month_str,
                    "score": round(float(result.avg_score) * 100, 1)
                    if result.avg_score
                    else 0.0,
                    "audits": result.count or 0,
                }
            )

        history.reverse()

        projects_data.append(
            {
                "id": project.id,
                "name": project.nom,
                "target": round(float(project.target_percentage) * 100, 1)
                if project.target_percentage
                else 90,
                "months": history,
            }
        )

    return {"projects": projects_data}


@router.get("/projects/{project_id}/history")
def get_project_history(
    project_id: int,
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Historique mensuel pour un projet spécifique.

    Args:
        project_id: ID du projet
        months: Nombre de mois à retourner (défaut 6)

    Returns:
        {
            "project": "OEM Sup-Ger",
            "target": 90,
            "months": [
                {"month": "2026-01", "score": 90.2, "audits": 2},
                ...
            ]
        }
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Projet {project_id} non trouvé",
        )

    project_id = project.id
    history = []

    for i in range(months):
        current = datetime.now()
        month = current.month - i
        year = current.year

        if month <= 0:
            month += 12
            year -= 1

        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)

        month_str = f"{year}-{month:02d}"

        result = (
            db.query(
                func.avg(Audit.score_global).label("avg_score"),
                func.count(Audit.id).label("count"),
            )
            .filter(
                Audit.project_id == project_id,
                Audit.statut == "finalized",
                Audit.date_audit >= start_date,
                Audit.date_audit < end_date,
            )
            .first()
        )

        history.append(
            {
                "month": month_str,
                "score": round(float(result.avg_score) * 100, 1)
                if result.avg_score
                else 0.0,
                "audits": result.count or 0,
            }
        )

    history.reverse()

    return {
        "project": project.nom,
        "target": round(float(project.target_percentage) * 100, 1)
        if project.target_percentage
        else 90,
        "months": history,
    }


@router.get("/service-matrix")
def get_service_matrix(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Matrice service × plant avec scores par service.

    Returns:
        [
            {"service": "OEE", "plants": {"Sousse": 90.8, "Sfax": 96.9, ...}, "total": 95.1},
            ...
        ]
    """
    plants = db.query(Plant).filter(Plant.actif).order_by(Plant.ordre_affichage).all()
    services = db.query(Service).order_by(Service.ordre_affichage).all()

    rows = []
    plant_totals = {p.nom: {"score": 0, "count": 0} for p in plants}

    for service in services:
        row = {"service": service.nom, "plants": {}}
        total_score = 0
        total_count = 0

        for plant in plants:
            score = _calculate_service_score(db, plant.nom, service.id)
            row["plants"][plant.nom] = score
            total_score += score
            total_count += 1
            if score > 0:
                plant_totals[plant.nom]["score"] += score
                plant_totals[plant.nom]["count"] += 1

        row["total"] = round(total_score / total_count, 1) if total_count > 0 else 0
        rows.append(row)

    # Add total row
    total_row = {"service": "Résultat Total", "plants": {}, "total": 0}
    grand_total = 0
    grand_count = 0
    for pname, vals in plant_totals.items():
        avg = round(vals["score"] / vals["count"], 1) if vals["count"] > 0 else 0
        total_row["plants"][pname] = avg
        grand_total += avg
        grand_count += 1
    total_row["total"] = round(grand_total / grand_count, 1) if grand_count > 0 else 0

    return {
        "services": rows,
        "total_row": total_row,
        "plant_names": [p.nom for p in plants],
    }


@router.get("/actions/stats")
def get_actions_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Statistiques globales des actions correctives."""
    from app.models.action_corrective import ActionCorrective

    total = db.query(ActionCorrective).count()
    total_nlp = (
        db.query(ActionCorrective).filter(ActionCorrective.source == "ai_nlp").count()
    )

    # Par statut - single query with GROUP BY
    par_statut_rows = (
        db.query(ActionCorrective.statut, func.count().label("cnt"))
        .group_by(ActionCorrective.statut)
        .all()
    )
    par_statut = {row.statut: row.cnt for row in par_statut_rows}
    # Ensure all expected statuses are present
    for statut in ["ouverte", "en_cours", "fermee", "rejetee"]:
        par_statut.setdefault(statut, 0)

    # Par type - single query with GROUP BY
    par_type_rows = (
        db.query(ActionCorrective.type, func.count().label("cnt"))
        .group_by(ActionCorrective.type)
        .all()
    )
    par_type = {row.type: row.cnt for row in par_type_rows}
    # Ensure all expected types are present
    for type_name in [
        "Maintenance",
        "Qualité",
        "Sécurité",
        "Formation",
        "Organisation",
    ]:
        par_type.setdefault(type_name, 0)

    # Par priorité - single query with GROUP BY
    par_priorite_rows = (
        db.query(ActionCorrective.priorite, func.count().label("cnt"))
        .group_by(ActionCorrective.priorite)
        .all()
    )
    par_priorite = {row.priorite: row.cnt for row in par_priorite_rows}
    # Ensure all expected priorities are present
    for prio in ["Critique", "Haute", "Moyenne", "Basse"]:
        par_priorite.setdefault(prio, 0)

    return {
        "total": total,
        "total_nlp": total_nlp,
        "par_statut": par_statut,
        "par_type": par_type,
        "par_priorite": par_priorite,
    }


@router.get("/actions/all")
def get_all_actions_list(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    date_from: str = Query(None, description="Date debut (YYYY-MM-DD)"),
    date_to: str = Query(None, description="Date fin (YYYY-MM-DD)"),
    plant_id: int = Query(None, description="Filtrer par plant"),
    auditeur_id: int = Query(None, description="Filtrer par auditeur"),
    statut: str = Query(None, description="Filtrer par statut"),
    type: str = Query(None, description="Filtrer par type"),
    priorite: str = Query(None, description="Filtrer par priorite"),
    audit_id: int = Query(None, description="Filtrer par audit ID"),
    source: str = Query(None, description="Filtrer par source (ai_nlp, manual)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Liste toutes les actions correctives (paginee, avec filtres)."""
    from app.models.action_corrective import ActionCorrective

    query = (
        db.query(ActionCorrective, Audit, Plant, User)
        .join(Audit, ActionCorrective.audit_id == Audit.id)
        .join(Plant, Audit.plant_id == Plant.id)
        .join(User, Audit.auditeur_id == User.id)
    )

    if date_from:
        query = query.filter(ActionCorrective.created_at >= date_from)
    if date_to:
        query = query.filter(ActionCorrective.created_at <= date_to + " 23:59:59")
    if plant_id:
        query = query.filter(Audit.plant_id == plant_id)
    if auditeur_id:
        query = query.filter(Audit.auditeur_id == auditeur_id)
    if statut:
        query = query.filter(ActionCorrective.statut == statut)
    if type:
        query = query.filter(ActionCorrective.type == type)
    if priorite:
        query = query.filter(ActionCorrective.priorite == priorite)
    if audit_id:
        query = query.filter(ActionCorrective.audit_id == audit_id)
    if source:
        query = query.filter(ActionCorrective.source == source)

    results = (
        query.order_by(ActionCorrective.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return [
        {
            "id": action.id,
            "audit_id": action.audit_id,
            "reponse_id": action.reponse_id,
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
            "created_at": action.created_at.isoformat() if action.created_at else None,
            "plant_id": plant.id,
            "plant_name": plant.nom,
            "auditeur_id": user.id,
            "auditeur_name": user.nom,
        }
        for action, audit, plant, user in results
    ]


@router.get("/actions/filters")
def get_actions_filters(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retourne les filtres disponibles (plants, auditeurs, types, priorites) pour les actions correctives."""

    # Return ALL plants so the filter always has options
    plant_rows = (
        db.query(Plant.id, Plant.nom).filter(Plant.actif).order_by(Plant.nom).all()
    )

    # Return ALL auditeurs (users who have created at least one audit)
    auditeur_rows = (
        db.query(User.id, User.nom)
        .join(Audit, Audit.auditeur_id == User.id)
        .filter(User.actif)
        .distinct()
        .order_by(User.nom)
        .all()
    )

    return {
        "plants": [{"id": r.id, "nom": r.nom} for r in plant_rows],
        "auditeurs": [{"id": r.id, "nom": r.nom} for r in auditeur_rows],
        "types": ["Maintenance", "Qualité", "Sécurité", "Formation", "Organisation"],
        "priorites": ["Critique", "Haute", "Moyenne", "Basse"],
    }


@router.patch("/actions/{action_id}/accept")
def accept_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Accepter une action corrective (ouverte -> en_cours)."""
    from app.models.action_corrective import ActionCorrective

    action = db.query(ActionCorrective).filter(ActionCorrective.id == action_id).first()
    if not action:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Action not found"
        )

    ok, error = apply_action_transition(action, "accept")
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    db.commit()
    db.refresh(action)
    return {"message": "Action acceptee", "id": action.id, "statut": action.statut}


@router.patch("/actions/{action_id}/close")
def close_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Cloturer une action corrective (en_cours -> fermee)."""
    from app.models.action_corrective import ActionCorrective

    action = db.query(ActionCorrective).filter(ActionCorrective.id == action_id).first()
    if not action:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Action not found"
        )

    ok, error = apply_action_transition(action, "close")
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    db.commit()
    db.refresh(action)
    return {"message": "Action cloturee", "id": action.id, "statut": action.statut}


@router.patch("/actions/{action_id}/reject")
def reject_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Rejeter une action corrective (any -> rejetee)."""
    from app.models.action_corrective import ActionCorrective

    action = db.query(ActionCorrective).filter(ActionCorrective.id == action_id).first()
    if not action:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Action not found"
        )

    ok, error = apply_action_transition(action, "reject")
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    db.commit()
    db.refresh(action)
    return {"message": "Action rejetee", "id": action.id, "statut": action.statut}


@router.get("/deviations/by-service")
def get_deviations_by_service(
    plant: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Nombre de déviations par service (AA, DMI, DMA).

    Args:
        plant: Nom du plant (optionnel, sinon tous les plants)

    Returns:
        {
            "services": [{"service": "Production", "total": 2, "AA": 0, "DMI": 1, "DMA": 1}, ...],
            "total": 12,
            "plant": "Sousse"
        }
    """
    from app.models.reponse import Reponse
    from app.models.audit import Audit
    from app.models.plant import Plant
    from app.models.service import Service
    from app.models.question import Question

    services = db.query(Service).order_by(Service.ordre_affichage).all()

    result = []
    for service in services:
        # Use SQL aggregation instead of loading all rows
        query = (
            db.query(
                Reponse.designation,
                func.count().label("cnt"),
            )
            .join(Audit, Reponse.audit_id == Audit.id)
            .join(Question, Reponse.question_id == Question.id)
            .join(question_services, Question.id == question_services.c.question_id)
            .filter(
                Reponse.deviation,
                Audit.statut == "finalized",
                question_services.c.service_id == service.id,
            )
        )

        if plant:
            query = query.join(Plant, Audit.plant_id == Plant.id).filter(
                Plant.nom == plant
            )

        rows = query.group_by(Reponse.designation).all()

        par_designation = {"AA": 0, "DMI": 0, "DMA": 0}
        count = 0
        for row in rows:
            if row.designation in par_designation:
                par_designation[row.designation] = row.cnt
                count += row.cnt

        result.append(
            {
                "service": service.nom,
                "total": count,
                "AA": par_designation["AA"],
                "DMI": par_designation["DMI"],
                "DMA": par_designation["DMA"],
            }
        )

    total_all = sum(r["total"] for r in result)

    return {
        "services": result,
        "total": total_all,
        "plant": plant or "Tous",
    }


@router.get("/services/by-plant/history")
def get_services_by_plant_history(
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Historique mensuel des scores par service pour chaque plant.

    Returns:
        {
            "plants": [
                {
                    "name": "Sousse",
                    "services": [
                        {
                            "name": "Production",
                            "months": [{"month": "2026-01", "score": 85.2}, ...]
                        },
                        ...
                    ]
                },
                ...
            ]
        }
    """
    plants = db.query(Plant).filter(Plant.actif).order_by(Plant.ordre_affichage).all()
    services = db.query(Service).order_by(Service.ordre_affichage).all()

    plants_data = []

    for plant in plants:
        plant_id = plant.id
        services_data = []

        for service in services:
            service_id = service.id
            months_data = []

            for i in range(months):
                current = datetime.now()
                month = current.month - i
                year = current.year

                if month <= 0:
                    month += 12
                    year -= 1

                start_date = date(year, month, 1)
                if month == 12:
                    end_date = date(year + 1, 1, 1)
                else:
                    end_date = date(year, month + 1, 1)

                month_str = f"{year}-{month:02d}"

                result = (
                    db.query(
                        func.sum(Reponse.note * Gravite.poids).label("total_score"),
                        func.sum(Gravite.poids * 5).label("max_possible"),
                    )
                    .join(Audit, Reponse.audit_id == Audit.id)
                    .join(Question, Reponse.question_id == Question.id)
                    .join(Gravite, Question.gravite_id == Gravite.id)
                    .join(
                        question_services,
                        Question.id == question_services.c.question_id,
                    )
                    .filter(
                        Audit.plant_id == plant_id,
                        Audit.statut == "finalized",
                        Audit.date_audit >= start_date,
                        Audit.date_audit < end_date,
                        Reponse.is_na.is_(False),
                        Reponse.note.isnot(None),
                        question_services.c.service_id == service_id,
                    )
                    .first()
                )

                score = 0.0
                if result.total_score is not None and result.max_possible > 0:
                    score = round(
                        float(result.total_score) / float(result.max_possible) * 100, 1
                    )

                months_data.append(
                    {
                        "month": month_str,
                        "score": score,
                    }
                )

            months_data.reverse()
            services_data.append(
                {
                    "name": service.nom,
                    "months": months_data,
                }
            )

        plants_data.append(
            {
                "name": plant.nom,
                "services": services_data,
            }
        )

    return {"plants": plants_data}


@router.get("/services/by-project/history")
def get_services_by_project_history(
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Historique mensuel des scores par service pour chaque projet.

    Returns:
        {
            "projects": [
                {
                    "name": "OEM Sup-Ger",
                    "services": [
                        {
                            "name": "Production",
                            "months": [{"month": "2026-01", "score": 85.2}, ...]
                        },
                        ...
                    ]
                },
                ...
            ]
        }
    """
    projects = (
        db.query(Project).filter(Project.actif).order_by(Project.ordre_affichage).all()
    )
    services = db.query(Service).order_by(Service.ordre_affichage).all()

    projects_data = []

    for project in projects:
        project_id = project.id
        services_data = []

        for service in services:
            service_id = service.id
            months_data = []

            for i in range(months):
                current = datetime.now()
                month = current.month - i
                year = current.year

                if month <= 0:
                    month += 12
                    year -= 1

                start_date = date(year, month, 1)
                if month == 12:
                    end_date = date(year + 1, 1, 1)
                else:
                    end_date = date(year, month + 1, 1)

                month_str = f"{year}-{month:02d}"

                result = (
                    db.query(
                        func.sum(Reponse.note * Gravite.poids).label("total_score"),
                        func.sum(Gravite.poids * 5).label("max_possible"),
                    )
                    .join(Audit, Reponse.audit_id == Audit.id)
                    .join(Question, Reponse.question_id == Question.id)
                    .join(Gravite, Question.gravite_id == Gravite.id)
                    .join(
                        question_services,
                        Question.id == question_services.c.question_id,
                    )
                    .filter(
                        Audit.project_id == project_id,
                        Audit.statut == "finalized",
                        Audit.date_audit >= start_date,
                        Audit.date_audit < end_date,
                        Reponse.is_na.is_(False),
                        Reponse.note.isnot(None),
                        question_services.c.service_id == service_id,
                    )
                    .first()
                )

                score = 0.0
                if result.total_score is not None and result.max_possible > 0:
                    score = round(
                        float(result.total_score) / float(result.max_possible) * 100, 1
                    )

                months_data.append(
                    {
                        "month": month_str,
                        "score": score,
                    }
                )

            months_data.reverse()
            services_data.append(
                {
                    "name": service.nom,
                    "months": months_data,
                }
            )

        projects_data.append(
            {
                "name": project.nom,
                "services": services_data,
            }
        )

    return {"projects": projects_data}
