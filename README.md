# OEE Audit - Backend API

API REST FastAPI pour la digitalisation des audits OEE (Overall Equipment Effectiveness).

## Architecture

```
Backend/
├── app/
│   ├── main.py              # Point d'entrée FastAPI
│   ├── config.py             # Configuration (env vars)
│   ├── database.py           # Connexion PostgreSQL + SQLAlchemy
│   ├── websocket.py          # Gestionnaire WebSocket temps réel
│   ├── models/               # Modèles SQLAlchemy
│   │   ├── audit.py          # Audit, score, statut
│   │   ├── user.py           # Utilisateur (admin, auditeur, manager...)
│   │   ├── plant.py          # Usines (Sousse, Sfax, Monastir...)
│   │   ├── project.py        # Projets par usine
│   │   ├── service.py        # Services (Production, Maintenance...)
│   │   ├── question.py       # 46 questions checklist + gravité
│   │   ├── reponse.py        # Réponses avec support NA + photos
│   │   ├── category.py       # 11 catégories de questions
│   │   ├── gravite.py        # 4 niveaux de gravité
│   │   └── action_corrective.py  # Actions NLP auto-générées
│   ├── schemas/              # Schémas Pydantic (validation API)
│   ├── routers/              # Endpoints API
│   │   ├── auth.py           # Login / Register / Token JWT
│   │   ├── audits.py         # CRUD audits + finalisation
│   │   ├── questions.py      # Questions + catégories + gravités
│   │   ├── reponses.py       # CRUD réponses
│   │   ├── dashboard.py      # Stats, heatmap, ranking, matrices
│   │   ├── admin.py          # CRUD plants, projects, users
│   │   ├── services.py       # CRUD services
│   │   ├── upload.py         # Upload photos
│   │   └── websocket_router.py
│   ├── services/
│   │   ├── nlp_service.py    # Analyse NLP commentaires
│   │   └── action_templates.py  # Templates actions correctives
│   └── utils/
│       └── auth.py           # Hash mots de passe + JWT
├── create_tables.py          # Création des 11 tables
├── create_database.py        # Création de la base PostgreSQL
├── seed_from_excel.py        # Seed plants, services, questions, gravités
├── seed_audits.py            # Seed audits de test (36 audits)
├── diagrams/                 # Diagrammes UML PlantUML
├── docs/                     # Documentation PFE (chapitres)
├── requirements.txt
└── .env
```

## Prérequis

- **Python** 3.11+
- **PostgreSQL** 14+ (port 5432)
- Base de données : `oee_audit_dbs`
- Utilisateur : `admin` / mot de passe : `admin`

## Installation

```bash
cd Backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/Mac
pip install -r requirements.txt
```

## Configuration

Le fichier `.env` contient :

```env
DATABASE_URL=postgresql://admin:admin@localhost:5432/oee_audit_dbs
SECRET_KEY=<votre_cle_jwt>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480
```

## Initialisation de la base

```bash
# 1. Créer la base de données PostgreSQL
python create_database.py

# 2. Créer les tables (11 tables)
python create_tables.py

# 3. Seed depuis l'Excel (plants, services, questions, gravités, admin)
python seed_from_excel.py

# 4. Seed audits de test (36 audits finalisés)
python seed_audits.py
```

## Lancement

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

API accessible sur : `http://localhost:8000`
Documentation Swagger : `http://localhost:8000/docs`

## Endpoints principaux

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/api/auth/login` | Authentification JWT |
| GET | `/api/auth/me` | Utilisateur courant |
| GET | `/api/audits` | Liste des audits |
| POST | `/api/audits` | Créer un audit |
| PATCH | `/api/audits/{id}/finalize` | Finaliser un audit |
| GET | `/api/questions` | Toutes les questions |
| POST | `/api/reponses` | Créer une réponse |
| GET | `/api/dashboard/stats` | Statistiques globales |
| GET | `/api/dashboard/ranking/site` | Classement par usine |
| GET | `/api/dashboard/ranking/project` | Classement par projet |
| GET | `/api/dashboard/service-matrix` | Matrice service × site |
| GET | `/api/plants` | Liste des usines |
| GET | `/api/services/with-questions` | Services + questions |

## Base de données

11 tables PostgreSQL :

```
plants → audits → reponses
         ↑           ↓
    projects    questions → question_services → services
                     ↓
               categories, gravites
```

## Compte par défaut

| Email | Mot de passe | Rôle |
|-------|-------------|------|
| admin@oee.tn | admin123 | admin |
