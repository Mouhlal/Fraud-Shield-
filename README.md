# 🛡️ FraudShield

**Plateforme intelligente de détection des fraudes financières par Machine Learning, détection d'anomalies et Explainable AI.**

[![CI/CD](https://github.com/Mouhlal/Fraud-Shield-/actions/workflows/ci.yml/badge.svg)](https://github.com/Mouhlal/Fraud-Shield-/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.13-blue)
![Django](https://img.shields.io/badge/Django-6.1-green)
![React](https://img.shields.io/badge/React-18-61dafb)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

> **Projet de Fin d'Année (PFA)** — Ingénierie Informatique, spécialité Data & Intelligence Artificielle.

---

## 📋 Table des matières

- [Aperçu](#aperçu)
- [Architecture](#architecture)
- [Technologies](#technologies)
- [Performances du modèle](#performances-du-modèle)
- [Démarrage rapide (développement local)](#démarrage-rapide-développement-local)
- [Démarrage avec Docker](#démarrage-avec-docker)
- [Extensions Data Engineering (Airflow & Kafka)](#extensions-data-engineering-airflow--kafka)
- [Entraînement du pipeline ML](#entraînement-du-pipeline-ml)
- [Tests](#tests)
- [API Reference](#api-reference)
- [Structure du projet](#structure-du-projet)
- [Gouvernance et limitations connues](#gouvernance-et-limitations-connues)

---

## Aperçu

FraudShield est un système d'aide à la décision destiné aux analystes financiers. Il permet de :

| Fonctionnalité | Description |
|---|---|
| 📤 **Import CSV** | Upload de fichiers de transactions (≤ 5 Mo, ≤ 500 lignes par batch) |
| 🤖 **Détection ML hybride** | Random Forest (90 %) + Isolation Forest (10 %) |
| 🎯 **Score de risque 0–100** | Indice opérationnel, pas une probabilité calibrée |
| 🧠 **Explainable AI (SHAP)** | Contributions individuelles des features par transaction |
| 📊 **Dashboard analytique** | KPIs temps réel, tendances, répartition des risques |
| 🚨 **Gestion des alertes** | Flux d'investigation : `OPEN` → `UNDER_REVIEW` → `CONFIRMED` / `DISMISSED` |
| 👤 **RBAC** | Rôles `ADMIN` et `ANALYST` via JWT |
| 🐳 **Containerisé** | Backend + Frontend + PostgreSQL via Docker Compose |

> ⚠️ **Le système ne bloque jamais automatiquement une transaction.** Il s'agit exclusivement d'un outil d'aide à la décision (*Human-in-the-Loop*).

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     React 18 + Vite SPA                     │
│         (Tailwind CSS · Chart.js · React Router v6)         │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP / JSON (Axios)
                           │ JWT Bearer token
┌──────────────────────────▼──────────────────────────────────┐
│              Django REST Framework (DRF)                     │
│    accounts · transactions · predictions · alerts           │
│    dashboard · config (settings · urls · exceptions)        │
│                     OpenAPI / Swagger                       │
└──────┬──────────────────────────────────────┬───────────────┘
       │                                      │
┌──────▼──────┐                   ┌───────────▼───────────────┐
│ PostgreSQL  │                   │     ML Service Layer       │
│  (Docker)   │                   │  ml/risk_engine.py         │
└─────────────┘                   │  ml/explainability.py      │
                                  │  ml/feature_engineering.py │
                                  │  ml/config.py              │
                                  └────────────────────────────┘
                                       ↑ Joblib artifacts
                                  Random Forest · Isolation Forest
                                  SHAP TreeExplainer · Scaler
```

---

## Technologies

| Couche | Stack |
|---|---|
| **ML** | Python 3.13, Scikit-learn 1.9, XGBoost 3.4, SHAP 0.54, Joblib, Pandas, NumPy |
| **Backend** | Django 6.1, DRF 3.18, SimpleJWT 5.5, DRF-Spectacular, django-cors-headers |
| **Base de données** | PostgreSQL 16 (Docker / prod) · SQLite in-memory (tests CI/locaux rapides) |
| **Frontend** | React 18, Vite 5, Tailwind CSS, React Router, Axios, Chart.js, Lucide React |
| **DevOps** | Docker, Docker Compose, GitHub Actions |
| **Extensions** | Apache Airflow DAG (`pipelines/airflow/`), Apache Kafka processor (`pipelines/streaming/`) |
| **Tests** | Django `unittest`, Vitest + Testing Library, `unittest` ML |

---

## Performances du modèle

Modèle principal : **Random Forest** (seuil sélectionné sur la validation = `0.47619426714789537`)

Évaluation sur le jeu de test (*hold-out*, jamais vu pendant l'entraînement) :

| Métrique | Valeur |
|---|---|
| Precision | **82.35 %** |
| Recall | **78.87 %** |
| F1-score | **80.58 %** |
| ROC-AUC | **97.29 %** |
| Average Precision | **80.25 %** |
| True Positives | 56 |
| False Positives | 12 |
| False Negatives | 15 |
| True Negatives | 42 476 |

Niveaux de risque (Risk Score 0–100) :

| Niveau | Plage approximative |
|---|---|
| 🟢 LOW | `< 23.81` |
| 🟡 MEDIUM | `23.81 – 47.62` |
| 🟠 HIGH | `47.62 – 73.81` |
| 🔴 CRITICAL | `≥ 73.81` |

Dataset : [Credit Card Fraud Detection](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) — 284 807 transactions, 492 fraudes (0.172 %).

---

## Démarrage rapide (développement local)

### Prérequis

- Python 3.11+ avec `venv`
- Node.js 20+ et `npm`
- Docker Desktop (pour PostgreSQL 16) ou instance PostgreSQL locale
- Git

### 1. Cloner le dépôt

```bash
git clone https://github.com/Mouhlal/Fraud-Shield-.git
cd Fraud-Shield-
```

### 2. Configuration de l'environnement

```bash
cp .env.example .env
# Éditer .env avec vos valeurs (aligné avec docker-compose.yml)
```

Variables requises dans `.env` (voir [`.env.example`](.env.example)) :

```env
DJANGO_SECRET_KEY=change-me-in-local-or-production
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

DB_NAME=fraudshield
DB_USER=fraudshield
DB_PASSWORD=change-me-db-password
DB_HOST=localhost
DB_PORT=5433
```

### 3. Démarrer PostgreSQL & Backend Django

```bash
# Démarrer PostgreSQL seul (optimisé pour 8 Go de RAM)
docker compose up -d postgres

# Créer et activer l'environnement virtuel
python -m venv .venv
source .venv/bin/activate        # macOS / Linux

# Installer les dépendances
pip install -r backend/requirements-prod.txt

# Appliquer les migrations
python backend/manage.py migrate

# Créer un utilisateur admin (rôle ADMIN)
python backend/manage.py createsuperuser

# Lancer le serveur de développement
python backend/manage.py runserver
```

Le backend est accessible sur `http://127.0.0.1:8000`.

### 4. Frontend React

```bash
cd frontend
npm install
npm run dev
```

Le frontend est accessible sur `http://localhost:5173` (proxy Vite `/api/*` → `http://127.0.0.1:8000`).

### 5. Modèles ML (artefacts)

Les fichiers `.joblib` ne sont pas versionnés dans Git. Deux options :

**Option A — Réentraîner un candidat depuis le dataset original :**
```bash
# Placer creditcard.csv dans data/raw/creditcard.csv
PYTHONPATH=. python ml/train_pipeline.py --raw-csv data/raw/creditcard.csv --output-dir data/candidate_models
```

**Option B — Générer des artefacts légers pour développement/CI :**
```bash
PYTHONPATH=. python tests/generate_ci_artifacts.py
```
> ⚠️ Les artefacts CI sont entraînés sur 120 transactions synthétiques et sont destinés uniquement aux tests automatisés et au développement sans dataset Kaggle.

---

## Démarrage avec Docker

```bash
# Copier et configurer .env
cp .env.example .env

# Construire et lancer PostgreSQL + Backend + Frontend
docker compose up -d --build
```

Services exposés :

| Service | URL |
|---|---|
| Frontend (`nginx`) | `http://localhost:5173` |
| Backend (`Django + Gunicorn`) | `http://localhost:8000` |
| PostgreSQL 16 | `127.0.0.1:5433` |

Commandes utiles :

```bash
docker compose exec backend python manage.py createsuperuser
docker compose logs -f backend frontend
docker compose down
```

---

## Extensions Data Engineering (Airflow & Kafka)

Les extensions sont regroupées dans [`pipelines/`](pipelines/README.md) et restent volontairement découplées pour préserver la mémoire sur MacBook Pro M2 (8 Go de RAM) :

- **Apache Airflow** : [`pipelines/airflow/fraudshield_batch_dag.py`](pipelines/airflow/fraudshield_batch_dag.py) — vérification SHA-256 du manifeste + scoring batch planifié.
- **Apache Kafka** : [`pipelines/streaming/transaction_stream_processor.py`](pipelines/streaming/transaction_stream_processor.py) — consommation `transactions.raw`, scoring hybride + SHAP, publication vers `transactions.scored` et `fraud.alerts` sans blocage automatique.

---

## Entraînement du pipeline ML

```bash
source .venv/bin/activate
PYTHONPATH=. python ml/train_pipeline.py --raw-csv data/raw/creditcard.csv --output-dir data/candidate_models
```

Le script compare le modèle candidat avec `artifacts/metrics/final_test_metrics.json`, génère `candidate_report.json` et ne modifie jamais arbitrairement les artefacts de production ni les pondérations (`0.9` / `0.1`) ou le seuil (`0.47619426714789537`).

---

## Tests

### Backend Django (36 tests)

```bash
DJANGO_USE_SQLITE_FOR_TESTS=1 MPLCONFIGDIR=/tmp/mpl PYTHONPATH=. \
  .venv/bin/python backend/manage.py test accounts predictions transactions alerts dashboard -v 2
```

### Pipeline ML & Extensions (8 tests)

```bash
MPLCONFIGDIR=/tmp/mpl PYTHONPATH=. .venv/bin/python -m unittest tests/test_ml_pipeline.py tests/test_pipelines.py -v
```

### Frontend Vitest (17 tests) + Lint + Build

```bash
cd frontend
npm run lint
npm test
npm run build
```

---

## API Reference

Documentation interactive (backend démarré) :

| Interface | URL |
|---|---|
| **Swagger UI** | `http://127.0.0.1:8000/api/docs/` |
| **OpenAPI Schema** | `http://127.0.0.1:8000/api/schema/` |
| **Health Check** | `http://127.0.0.1:8000/api/health/` |

### Endpoints principaux

| Méthode | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/token/` | Obtenir une paire JWT (`access` / `refresh`) |
| `POST` | `/api/auth/token/refresh/` | Rafraîchir le token `access` |
| `GET` | `/api/auth/me/` | Profil utilisateur courant |
| `GET` / `POST` | `/api/auth/users/` | Liste / création utilisateurs (`ADMIN`) |
| `GET` | `/api/transactions/` | Lister / filtrer / rechercher les transactions |
| `POST` | `/api/transactions/import/` | Importer un fichier CSV (≤ 5 Mo, ≤ 500 lignes) |
| `GET` | `/api/transactions/imports/` | Historique des lots d'import CSV |
| `GET` | `/api/transactions/export/` | Exporter les transactions filtrées en CSV |
| `POST` | `/api/predictions/predict/` | Scorer une transaction individuelle |
| `GET` | `/api/predictions/{id}/` | Détail d'une prédiction (inclut l'explication SHAP) |
| `GET` | `/api/alerts/` | Lister les alertes avec filtres |
| `PATCH` | `/api/alerts/{id}/review/` | Décision analyste (`UNDER_REVIEW`, `CONFIRMED`, `DISMISSED`) |
| `GET` | `/api/alerts/{id}/history/` | Journal d'audit des transitions d'une alerte |
| `GET` | `/api/dashboard/overview/` | KPIs opérationnels, distributions et top SHAP |
| `GET` | `/api/dashboard/model-metrics/` | Métriques ML du jeu de test & manifeste |

---

## Structure du projet

```
FraudShield/
├── .github/workflows/        # CI/CD GitHub Actions
│   └── ci.yml
├── data/                     # Datasets bruts/traités (non versionnés)
├── notebooks/                # Jupyter Notebooks EDA → Explainability
├── ml/                       # Config, feature engineering, RiskEngine, SHAP, manifest
├── artifacts/                # Modèles (.joblib non versionnés), métriques, manifeste
├── backend/                  # API Django REST + Dockerfile
├── frontend/                 # React 18 + Vite + Tailwind + Nginx Dockerfile
├── pipelines/                # Extensions optionnelles Airflow & Kafka
├── tests/                    # Tests ML, pipelines et générateur CI
├── docs/
│   └── PROJECT_STATUS.md
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

---

## Gouvernance et limitations connues

1. **Features anonymisées** — Les composantes `V1`..`V28` sont issues d'une PCA et n'ont pas de sémantique métier directe.
2. **Déséquilibre extrême** — ~0.172 % de fraudes dans le dataset original.
3. **Split aléatoire stratifié** — Une mise en production bancaire nécessite une validation temporelle (*out-of-time*) et un suivi de dérive (*drift*).
4. **Score de risque non calibré** — Le score 0–100 est un indice opérationnel composite, pas une probabilité calibrée.
5. **SHAP ≠ causalité** — Les contributions SHAP expliquent le comportement du modèle sur une observation donnée sans établir de causalité métier.
6. **Human-in-the-Loop obligatoire** — FraudShield ne bloque jamais automatiquement une transaction bancaire.
