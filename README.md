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
│   │   ├── nlp_actions.py    # Endpoints NLP (analyse, génération actions)
│   │   └── websocket_router.py
│   ├── services/             # Couche métier / IA
│   │   ├── nlp_service.py    # Pipeline NLP hybride (rule-based + CamemBERT)
│   │   ├── camembert_classifier.py  # Classifieur CamemBERT fine-tuné
│   │   ├── ml_classifier.py  # Classifieur XGBoost (legacy fallback)
│   │   └── action_templates.py  # 76 templates d'actions correctives
│   └── utils/
│       └── auth.py           # Hash mots de passe + JWT
├── scripts/                  # Scripts d'entraînement NLP
│   ├── finetune_camembert.py # Fine-tuning CamemBERT multi-label
│   ├── train_classifier.py   # Entraînement XGBoost (legacy)
│   └── augment_training_data.py  # Augmentation de données
├── data/
│   └── nlp_training/         # Données d'entraînement NLP
│       ├── audit_training_data.json   # 46 échantillons réels (checklist)
│       ├── augmented_data.json        # 230 échantillons augmentés (XGBoost)
│       └── synthetic_data.json        # 320 commentaires synthétiques (CamemBERT)
├── models/                   # Modèles entraînés (binaires)
│   ├── camembert_classifier/ # Modèle CamemBERT fine-tuné
│   ├── xgboost_classifier.pkl
│   ├── tfidf_vectorizer.pkl
│   └── mlb.pkl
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

### Authentification

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/api/auth/login` | Authentification JWT |
| POST | `/api/auth/register` | Inscription |
| GET | `/api/auth/me` | Utilisateur courant |

### Audits

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/audits` | Liste des audits |
| POST | `/api/audits` | Créer un audit |
| PATCH | `/api/audits/{id}/finalize` | Finaliser un audit |
| GET | `/api/questions` | Toutes les questions |
| POST | `/api/reponses` | Créer une réponse |

### Dashboard

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/dashboard/stats` | Statistiques globales |
| GET | `/api/dashboard/ranking/site` | Classement par usine |
| GET | `/api/dashboard/ranking/project` | Classement par projet |
| GET | `/api/dashboard/service-matrix` | Matrice service x site |

### NLP / Actions Correctives

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/api/nlp/analyze-comment` | Analyser un commentaire (test) |
| POST | `/api/nlp/generate-actions/{audit_id}` | Générer actions pour un audit |
| GET | `/api/nlp/actions/all` | Toutes les actions (paginées) |
| GET | `/api/nlp/actions/{audit_id}` | Actions NLP d'un audit |
| GET | `/api/nlp/actions/{audit_id}/by-type` | Actions groupées par type |
| PATCH | `/api/nlp/actions/{action_id}/accept` | Accepter une action IA |
| DELETE | `/api/nlp/actions/{action_id}` | Rejeter une action IA |
| GET | `/api/nlp/stats` | Statistiques NLP globales |
| GET | `/api/nlp/templates` | Tous les templates d'actions |
| GET | `/api/nlp/templates/{category}` | Templates par catégorie |

### Administration

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/plants` | Liste des usines |
| GET | `/api/services/with-questions` | Services + questions |

## Module NLP

Le module NLP analyse les commentaires d'audit et génère automatiquement des actions correctives.

### Architecture du pipeline

```
Commentaire auditeur
        |
        v
+------------------+
|  Prétraitement   |  (lowercase, accents, nettoyage)
+--------+---------+
         |
    +----+----+
    v         v
+--------+ +-----------------------+
| Rule-  | | CamemBERT fine-tuné   |
| Based  | | (classification       |
| Scoring| |  multi-label)         |
+---+----+ +----------+------------+
    |                  |
    v                  v
+------------------------------+
|  Ensemble Voting / Fusion    |
|  Rule-based: 40% / ML: 60%  |
+-------------+----------------+
              |
              v
+------------------------------+
|  Template Matching (76)      |
|  + Action Corrective Gen     |
+------------------------------+
```

### 5 catégories de classification

| Catégorie | Responsable | Exemples |
|-----------|-------------|----------|
| Maintenance | Maintenance | panne, fuite, calibration, LTPM, MTBF |
| Qualité | QM | non-conforme, rebut, stock, CAO, Power BI |
| Sécurité | HSE | EPI, danger, accident, incendie |
| Formation | RH | recyclage, CADU, codes d'arrêt, OEE Live |
| Organisation | Production | réunion, PDCA, suivi, planning |

### Entraînement du modèle CamemBERT

```bash
# Fine-tuner CamemBERT sur les données synthétiques (320+ échantillons)
python scripts/finetune_camembert.py train

# Cross-validation (5 folds)
python scripts/finetune_camembert.py cv
```

### Entraînement XGBoost (legacy)

```bash
# Augmenter les données
python scripts/augment_training_data.py

# Entraîner XGBoost
python scripts/train_classifier.py
```

## Base de données

11 tables PostgreSQL :

```
plants -> audits -> reponses -> actions_correctives
          ^           |
     projects    questions -> question_services -> services
                      |
               categories, gravites
```

## Compte par défaut

| Email | Mot de passe | Rôle |
|-------|-------------|------|
| admin@oee.tn | admin123 | admin |
