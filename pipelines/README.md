# FraudShield — Extensions Data Engineering & Streaming (`pipelines/`)

Ce dossier fournit des **extensions optionnelles** pour l'orchestration batch et le traitement streaming sans alourdir la pile principale (`PostgreSQL + Django + React`), optimisée pour un environnement local de **8 Go de RAM (MacBook Pro M2)**.

## 1. Orchestration Batch — Apache Airflow (`pipelines/airflow/`)

- **Fichier** : [`fraudshield_batch_dag.py`](airflow/fraudshield_batch_dag.py)
- **Rôle** :
  - Vérifie l'intégrité des artefacts ML via `artifacts/metadata/model_manifest.json` (SHA-256).
  - Exécute un scoring hybride quotidien sur des lots CSV entrants.
- **Exécution autonome (sans serveur Airflow)** :
  ```python
  from pipelines.airflow.fraudshield_batch_dag import run_batch_scoring_task
  report = run_batch_scoring_task("data/processed/sample.csv", "data/scored/out.csv")
  ```

## 2. Streaming Temps Réel — Apache Kafka (`pipelines/streaming/`)

- **Fichier** : [`transaction_stream_processor.py`](streaming/transaction_stream_processor.py)
- **Topologie logique** :
  - Topic entrée : `transactions.raw`
  - Topic sortie : `transactions.scored`
  - Topic alertes : `fraud.alerts` (avec top contributions SHAP, **sans blocage automatique**)
- **Exécution avec broker Kafka** (nécessite `pip install kafka-python`) :
  ```bash
  KAFKA_BOOTSTRAP_SERVERS=localhost:9092 PYTHONPATH=. python pipelines/streaming/transaction_stream_processor.py
  ```
