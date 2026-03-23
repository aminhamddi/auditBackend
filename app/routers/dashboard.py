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
from app.models.service import Service
from app.models.gravite import Gravite
from app.models.action_corrective import ActionCorrective
from app.models.plant import Plant
from app.models.project import Project
from app.utils.auth import get_current_active_user
from sqlalchemy import distinct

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

    print("plants debug")
    print(plants)

    if not plants:
        plants = ["Sousse", "Monastir", "Sfax"]

    # Stats par plant
    plants_stats = []
    current_month = datetime.now().month
    current_year = datetime.now().year

    for plant in plants:
        print("plant in boucle : ")
        print(plant)

        # Get plant ID from plant name
        plant_obj = db.query(Plant).filter(Plant.nom == plant).first()
        if not plant_obj:
            continue
        plant_id = plant_obj.id

        # Score moyen mois en cours
        score_current = (
            db.query(func.avg(Audit.score_global))
            .filter(
                Audit.plant_id == plant_id,
                Audit.statut == "finalized",
                extract("month", Audit.date_audit) == current_month,
                extract("year", Audit.date_audit) == current_year,
            )
            .scalar()
        )
        print("score_current")
        score_current

        # Nombre audits mois en cours
        audits_count = (
            db.query(func.count(Audit.id))
            .filter(
                Audit.plant_id == plant_id,
                Audit.statut == "finalized",
                extract("month", Audit.date_audit) == current_month,
                extract("year", Audit.date_audit) == current_year,
            )
            .scalar()
            or 0
        )
        print("audits counts : ")
        print(audits_count)

        # Score mois précédent
        prev_month = current_month - 1 if current_month > 1 else 12
        prev_year = current_year if current_month > 1 else current_year - 1

        score_previous = (
            db.query(func.avg(Audit.score_global))
            .filter(
                Audit.plant_id == plant_id,
                Audit.statut == "finalized",
                extract("month", Audit.date_audit) == prev_month,
                extract("year", Audit.date_audit) == prev_year,
            )
            .scalar()
        )

        print("score previous : ")
        print(score_previous)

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

    print("plant score")
    print(plants_stats)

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

        for plant_name in plants:
            # Resolve plant name to ID
            plant_obj = db.query(Plant).filter(Plant.nom == plant_name).first()
            if not plant_obj:
                month_data[plant_name] = 0
                continue

            score = (
                db.query(func.avg(Audit.score_global))
                .filter(
                    Audit.plant_id == plant_obj.id,
                    Audit.statut == "finalized",
                    extract("month", Audit.date_audit) == month,
                    extract("year", Audit.date_audit) == year,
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

    # Questions de cette catégorie
    questions = db.query(Question.id).filter(Question.categorie_id == category_id).all()
    question_ids = [q[0] for q in questions]

    if not question_ids:
        return 0.0

    # Audits finalisés de ce plant (mois en cours)
    current_month = datetime.now().month
    current_year = datetime.now().year

    # Get plant ID from plant name

    plant_obj = db.query(Plant).filter(Plant.nom == plant).first()

    if not plant_obj:
        return 0.0

    plant_id = plant_obj.id

    audits = (
        db.query(Audit.id)
        .filter(
            Audit.plant_id == plant_id,
            Audit.statut == "finalized",
            extract("month", Audit.date_audit) == current_month,
            extract("year", Audit.date_audit) == current_year,
        )
        .all()
    )
    audit_ids = [a[0] for a in audits]

    if not audit_ids:
        return 0.0

    # Réponses pour ces questions et audits (exclure NA)
    reponses = (
        db.query(Reponse)
        .filter(
            Reponse.audit_id.in_(audit_ids),
            Reponse.question_id.in_(question_ids),
            Reponse.is_na == False,  # Exclure NA
            Reponse.note.isnot(None),
        )
        .all()
    )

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

    # Questions de ce service (via la relation many-to-many)
    questions = (
        db.query(Question.id)
        .filter(Question.services.any(Service.id == service_id))
        .all()
    )
    question_ids = [q[0] for q in questions]

    if not question_ids:
        return 0.0

    # Audits finalisés de ce plant (mois en cours)
    current_month = datetime.now().month
    current_year = datetime.now().year

    # Get plant ID from plant name

    plant_obj = db.query(Plant).filter(Plant.nom == plant).first()

    if not plant_obj:
        return 0.0

    plant_id = plant_obj.id

    audits = (
        db.query(Audit.id)
        .filter(
            Audit.plant_id == plant_id,
            Audit.statut == "finalized",
            extract("month", Audit.date_audit) == current_month,
            extract("year", Audit.date_audit) == current_year,
        )
        .all()
    )
    audit_ids = [a[0] for a in audits]

    if not audit_ids:
        return 0.0

    # Réponses pour ces questions et audits (exclure NA)
    reponses = (
        db.query(Reponse)
        .filter(
            Reponse.audit_id.in_(audit_ids),
            Reponse.question_id.in_(question_ids),
            Reponse.is_na == False,  # Exclure NA
            Reponse.note.isnot(None),
        )
        .all()
    )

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
    print(f"DEBUG: Plants = {plants}")
    print(f"DEBUG: Categories = {[c.nom for c in categories]}")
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
def get_heatmap_data(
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
    print(f"DEBUG: Plants = {plants}")
    print(f"DEBUG: Services = {[c.nom for c in services]}")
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
    plants = (
        db.query(Plant)
        .filter(Plant.actif == True)
        .order_by(Plant.ordre_affichage)
        .all()
    )
    current_month = datetime.now().month
    current_year = datetime.now().year

    rankings = []
    for plant in plants:
        score = (
            db.query(func.avg(Audit.score_global))
            .filter(
                Audit.plant_id == plant.id,
                Audit.statut == "finalized",
                extract("month", Audit.date_audit) == current_month,
                extract("year", Audit.date_audit) == current_year,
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
        db.query(Project)
        .filter(Project.actif == True)
        .order_by(Project.ordre_affichage)
        .all()
    )
    current_month = datetime.now().month
    current_year = datetime.now().year

    rankings = []
    for project in projects:
        score = (
            db.query(func.avg(Audit.score_global))
            .filter(
                Audit.project_id == project.id,
                Audit.statut == "finalized",
                extract("month", Audit.date_audit) == current_month,
                extract("year", Audit.date_audit) == current_year,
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
    plants = (
        db.query(Plant)
        .filter(Plant.actif == True)
        .order_by(Plant.ordre_affichage)
        .all()
    )
    services = db.query(Service).order_by(Service.ordre_affichage).all()
    current_month = datetime.now().month
    current_year = datetime.now().year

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
