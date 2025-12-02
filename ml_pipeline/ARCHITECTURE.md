# Insider Threat ML Pipeline - Architecture

## System Architecture Diagram (ASCII)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          ENDPOINT AGENTS                                     │
│  Kali VM, Windows, macOS                                                    │
│  - Log collectors (auth, audit, syslog, bash_history, ufw)                 │
│  - mTLS authenticated                                                        │
└──────────────────────────────┬──────────────────────────────────────────────┘
                               │ HTTPS + mTLS
                               │ JSON Events (100-10K/sec)
                               ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                       INGESTION API (Flask)                                  │
│  POST /api/logs                                                             │
│  ┌─────────────────────────────────────────────────────────────────┐        │
│  │ 1. Validate schema (JSON Schema)                                │        │
│  │ 2. Normalize (timestamps, PII redaction)                        │        │
│  │ 3. Enrich (server_timestamp, geo_ip)                            │        │
│  │ 4. Score (call ML scoring API)                                  │        │
│  │ 5. Store (MongoDB)                                              │        │
│  │ 6. Alert if risk_score > threshold                              │        │
│  └─────────────────────────────────────────────────────────────────┘        │
└──────────┬──────────────────────────────────┬───────────────────────────────┘
           │                                  │
           │ Write                            │ Call /score
           ▼                                  ▼
┌─────────────────────┐          ┌───────────────────────────────────────────┐
│   MongoDB           │          │     ML SCORING API (Flask)                │
│                     │          │  POST /score                              │
│  Collections:       │          │  ┌─────────────────────────────────────┐  │
│  - events (90d TTL) │          │  │ 1. Fetch context (Redis/MongoDB)    │  │
│  - alerts           │          │  │ 2. Engineer features                │  │
│  - feedback         │          │  │ 3. Load model (cached)              │  │
│  - users            │          │  │ 4. Predict risk_score               │  │
│                     │          │  │ 5. Explain (SHAP/feature importance)│  │
│  Indexes:           │          │  │ 6. Return JSON                      │  │
│  - timestamp DESC   │          │  └─────────────────────────────────────┘  │
│  - username + ts    │          │                                           │
│  - device_name + ts │          │  GET /health, /metrics                    │
│  - ml_score DESC    │          └────────┬──────────────────────────────────┘
└──────────┬──────────┘                   │
           │                              │ Read model
           │                              ▼
           │                   ┌──────────────────────────────┐
           │                   │    MODEL REGISTRY            │
           │                   │  models/                     │
           │                   │    latest/ → v20250121/      │
           │                   │    v20250121/                │
           │                   │      isolation_forest.joblib │
           │                   │      autoencoder.h5          │
           │                   │      xgboost.json            │
           │                   │      ensemble/               │
           │                   │      scaler.joblib           │
           │                   │      feature_names.json      │
           │                   │      metadata.json           │
           │                   └──────────────────────────────┘
           │
           │ Read events
           ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│              FEATURE ENGINEERING PIPELINE (Batch Job)                        │
│  Runs: Hourly (streaming) OR Daily (batch)                                  │
│  ┌───────────────────────────────────────────────────────────────┐          │
│  │ 1. Pull events from MongoDB (last 7 days)                     │          │
│  │ 2. Group by user                                               │          │
│  │ 3. Compute aggregations:                                       │          │
│  │    - Window features (1h, 24h, 7d): count, unique, sum, avg   │          │
│  │    - Baselines (30d): mean, std, typical_hours                │          │
│  │    - Derived: session_length, usb_to_network_correlation      │          │
│  │ 4. Write to Feature Store                                      │          │
│  │    - Batch: Parquet (partitioned by date)                     │          │
│  │    - Online: Redis (user baselines, TTL=24h)                  │          │
│  └───────────────────────────────────────────────────────────────┘          │
└──────────────────────────────┬──────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         FEATURE STORE                                        │
│  ┌──────────────────────────┐  ┌──────────────────────────────┐            │
│  │ BATCH (Parquet)          │  │ ONLINE (Redis)               │            │
│  │  feature_store/          │  │  Keys: user_features:{user}  │            │
│  │    date=2025-01-20/      │  │  Value: JSON {feature: val}  │            │
│  │      features.parquet    │  │  TTL: 24 hours               │            │
│  │    date=2025-01-21/      │  │                              │            │
│  │      features.parquet    │  │  Cache hit rate: 95%+        │            │
│  │  Partitioned by date     │  │  Latency: <5ms               │            │
│  │  Compressed (snappy)     │  │                              │            │
│  └──────────────────────────┘  └──────────────────────────────┘            │
└──────────────────────────────┬──────────────────────────────────────────────┘
                               │
                               │ Read features
                               ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                   TRAINING PIPELINE (Offline)                                │
│  Trigger: Weekly OR on-demand OR 100 new labels                             │
│  ┌───────────────────────────────────────────────────────────────┐          │
│  │ 1. Data Pull                                                   │          │
│  │    - Events: MongoDB (last 30-90 days)                        │          │
│  │    - Features: Feature Store (Parquet)                        │          │
│  │    - Labels: Feedback collection (analyst TP/FP)              │          │
│  │                                                                 │          │
│  │ 2. Preprocessing                                               │          │
│  │    - Handle missing values (fillna(0))                        │          │
│  │    - Encode categoricals (one-hot)                            │          │
│  │    - Normalize (StandardScaler)                               │          │
│  │                                                                 │          │
│  │ 3. Train/Val/Test Split (time-aware)                          │          │
│  │    - Train: 70% (oldest)                                       │          │
│  │    - Val: 15%                                                  │          │
│  │    - Test: 15% (newest)                                        │          │
│  │                                                                 │          │
│  │ 4. Hyperparameter Tuning (Optuna, 20 trials)                  │          │
│  │    - IsolationForest: n_estimators, contamination             │          │
│  │    - Autoencoder: layer_dims, learning_rate                   │          │
│  │    - XGBoost: max_depth, learning_rate, n_estimators          │          │
│  │                                                                 │          │
│  │ 5. Model Training                                              │          │
│  │    a) IsolationForest (unsupervised)                          │          │
│  │    b) Autoencoder (reconstruction error)                      │          │
│  │    c) XGBoost (supervised, if labels available)               │          │
│  │    d) Ensemble (weighted average + calibration)               │          │
│  │                                                                 │          │
│  │ 6. Evaluation                                                  │          │
│  │    - ROC-AUC, PR-AUC                                          │          │
│  │    - Precision@k (k=1%, 5%, 10%)                              │          │
│  │    - Confusion matrix                                          │          │
│  │    - Detection latency (time to alert)                        │          │
│  │                                                                 │          │
│  │ 7. Checkpointing                                               │          │
│  │    - Save models to disk                                       │          │
│  │    - Register in model registry                                │          │
│  │    - Generate training report (metrics.json)                   │          │
│  └───────────────────────────────────────────────────────────────┘          │
└──────────────────────────────┬──────────────────────────────────────────────┘
                               │
                               │ Save models
                               ▼
                    (Model Registry - see above)
                               │
                               │ Promote staging → production
                               ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                  MODEL DEPLOYMENT & CANARY                                   │
│  ┌───────────────────────────────────────────────────────────────┐          │
│  │ 1. Staging validation                                          │          │
│  │    - Test on held-out test set                                │          │
│  │    - Check ROC-AUC > baseline                                 │          │
│  │                                                                 │          │
│  │ 2. Canary deployment (10% traffic)                            │          │
│  │    - Route 10% of /score requests to new model                │          │
│  │    - Monitor: latency, score distribution, alerts              │          │
│  │                                                                 │          │
│  │ 3. Gradual rollout (if canary succeeds)                       │          │
│  │    - 10% → 50% → 100%                                         │          │
│  │                                                                 │          │
│  │ 4. Rollback (if issues detected)                              │          │
│  │    - Revert to previous version                                │          │
│  │    - Alert ML ops team                                         │          │
│  └───────────────────────────────────────────────────────────────┘          │
└─────────────────────────────────────────────────────────────────────────────┘


┌─────────────────────────────────────────────────────────────────────────────┐
│                    ALERTING & FEEDBACK LOOP                                  │
│  ┌───────────────────────────────────────────────────────────────┐          │
│  │ Alert Generation (real-time)                                  │          │
│  │  IF risk_score > 0.8:                                         │          │
│  │    - Create alert in MongoDB                                   │          │
│  │    - Notify SOC (email, Slack, PagerDuty)                     │          │
│  │    - Assign to analyst                                         │          │
│  │                                                                 │          │
│  │ Analyst Triage (UI)                                            │          │
│  │  - Review alert context (user, device, events)                │          │
│  │  - Investigate (view logs, query SIEM)                        │          │
│  │  - Label: True Positive OR False Positive                     │          │
│  │  - Add notes, escalate if needed                              │          │
│  │                                                                 │          │
│  │ Feedback Collection                                            │          │
│  │  - Store feedback in MongoDB (feedback collection)            │          │
│  │  - Convert to training labels                                  │          │
│  │  - Trigger retraining when threshold reached (100 labels)     │          │
│  └───────────────────────────────────────────────────────────────┘          │
└─────────────────────────────────────────────────────────────────────────────┘


┌─────────────────────────────────────────────────────────────────────────────┐
│                  MONITORING & OBSERVABILITY                                  │
│  ┌───────────────────────────────────────────────────────────────┐          │
│  │ Prometheus Metrics                                             │          │
│  │  - event_ingestion_rate (events/sec)                          │          │
│  │  - scoring_latency_ms (p50, p95, p99)                         │          │
│  │  - risk_score_distribution (histogram)                         │          │
│  │  - alerts_generated_total (counter)                            │          │
│  │  - alerts_acknowledged_total (counter)                         │          │
│  │  - model_roc_auc (gauge, updated daily)                       │          │
│  │  - feature_drift_score (gauge per feature)                    │          │
│  │                                                                 │          │
│  │ Grafana Dashboards                                             │          │
│  │  - Event pipeline health                                       │          │
│  │  - Model performance trends                                    │          │
│  │  - Alert queue status                                          │          │
│  │  - Feature drift alerts                                        │          │
│  │                                                                 │          │
│  │ Data Drift Detection (daily job)                              │          │
│  │  - KS test on feature distributions                           │          │
│  │  - PSI (Population Stability Index)                           │          │
│  │  - Alert if p-value < 0.05                                    │          │
│  └───────────────────────────────────────────────────────────────┘          │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Data Flow

```
┌─────────┐
│  Agent  │ → Event (JSON)
└────┬────┘
     │
     ▼
┌──────────────────────┐
│  Normalize & Enrich  │
└─────────┬────────────┘
          │
          ├──────────────────┐
          │                  │
          ▼                  ▼
    ┌──────────┐      ┌──────────────┐
    │ MongoDB  │      │ Score (/API) │
    └──────────┘      └──────┬───────┘
          │                  │
          │                  ▼
          │           ┌────────────────────┐
          │           │ Fetch Context:     │
          │           │  - Recent events   │
          │           │  - User baseline   │
          │           └─────────┬──────────┘
          │                     │
          │                     ▼
          │              ┌─────────────────┐
          │              │ Engineer        │
          │              │ Features (70+)  │
          │              └─────────┬───────┘
          │                        │
          │                        ▼
          │                 ┌──────────────┐
          │                 │ Load Model   │
          │                 │ (cached)     │
          │                 └──────┬───────┘
          │                        │
          │                        ▼
          │                 ┌──────────────┐
          │                 │ Predict      │
          │                 │ risk_score   │
          │                 └──────┬───────┘
          │                        │
          │                        ▼
          │                 ┌──────────────┐
          │                 │ Explain      │
          │                 │ (SHAP/FI)    │
          │                 └──────┬───────┘
          │                        │
          │◄───────────────────────┘
          │ (Update event.ml_score)
          │
          ▼
    ┌───────────────┐
    │ Alert Logic   │
    └───────┬───────┘
            │
            ▼ (if score > threshold)
    ┌───────────────┐
    │ Create Alert  │
    │ Notify SOC    │
    └───────┬───────┘
            │
            ▼
    ┌───────────────┐
    │ Analyst       │
    │ Triage UI     │
    └───────┬───────┘
            │
            ▼
    ┌───────────────┐
    │ Feedback:     │
    │ TP / FP       │
    └───────┬───────┘
            │
            ▼
    ┌───────────────┐
    │ Retrain       │
    │ (weekly or    │
    │  100 labels)  │
    └───────────────┘
```

## Component Interactions

```
┌─────────────────┐
│   Agent (Kali)  │
└────────┬────────┘
         │ HTTPS + mTLS
         │ POST /api/logs
         ▼
┌──────────────────────────────────┐
│  Flask API (app.py)              │
│  @app.route('/api/logs')         │
│  ┌────────────────────────────┐  │
│  │ 1. request.json            │  │
│  │ 2. validate_schema()       │  │
│  │ 3. normalize_event()       │  │
│  │ 4. score = scorer.score()  ├──┼──┐
│  │ 5. db.events.insert_one()  │  │  │
│  │ 6. if score>0.8: alert()   │  │  │
│  └────────────────────────────┘  │  │
└─────────────┬────────────────────┘  │
              │                       │
              ▼                       │
      ┌───────────────┐               │
      │   MongoDB     │               │
      │  .events      │               │
      └───────────────┘               │
                                      │ HTTP POST /score
                                      ▼
                          ┌─────────────────────────────┐
                          │  Scoring API                │
                          │  (scoring_server.py)        │
                          │  @app.route('/score')       │
                          │  ┌───────────────────────┐  │
                          │  │ 1. event = request.json│  │
                          │  │ 2. context = fetch()  ◄──┼─── MongoDB
                          │  │ 3. features = eng()    │  │
                          │  │ 4. model = load()     ◄──┼─── Model Registry
                          │  │ 5. score = predict()   │  │
                          │  │ 6. explain = shap()    │  │
                          │  │ 7. return JSON         │  │
                          │  └───────────────────────┘  │
                          └─────────────────────────────┘
```

## Security Architecture

```
┌─────────────────────────────────────────────────────────┐
│                 Security Boundaries                      │
│                                                          │
│  ┌─────────────┐        ┌──────────────┐               │
│  │   Agent     │  mTLS  │  Flask API   │               │
│  │ (external)  ├────────┤  (DMZ)       │               │
│  └─────────────┘        └──────┬───────┘               │
│         ▲                       │                        │
│         │                       │ TLS + JWT              │
│         │                       ▼                        │
│    Client Cert          ┌──────────────┐                │
│    - CN=KaliVM          │  Scoring API │                │
│    - Verified by CA     │  (internal)  │                │
│                         └──────┬───────┘                │
│                                │                         │
│                                │ TLS + Auth             │
│                                ▼                         │
│                         ┌──────────────┐                │
│                         │   MongoDB    │                │
│                         │ (encrypted)  │                │
│                         └──────────────┘                │
│                                                          │
│  Data Encryption:                                        │
│  - In Transit: TLS 1.3                                   │
│  - At Rest: MongoDB encryption at rest                   │
│  - Backups: GPG encrypted                                │
│                                                          │
│  Access Control:                                         │
│  - API: mTLS (agents) + JWT (internal services)         │
│  - MongoDB: RBAC (least privilege)                       │
│  - Model Registry: Filesystem ACLs                       │
│  - Redis: Password auth + network isolation              │
│                                                          │
│  PII Protection:                                         │
│  - Redaction: SSN, email, credit card                    │
│  - Hashing: File paths (keep filename only)             │
│  - Tokenization: User IDs (reversible mapping)          │
│  - Consent: Employee notification banner                 │
│                                                          │
│  Audit Logging:                                          │
│  - Who accessed what data, when                          │
│  - Model predictions (for compliance review)             │
│  - Alert investigations (forensic trail)                 │
└─────────────────────────────────────────────────────────┘
```

## Scaling Strategy

```
Current (Single Machine):
┌──────────────────────┐
│  Flask (4 workers)   │ ← 100 events/sec
│  MongoDB (single)    │
│  Redis (single)      │
│  Model (in-memory)   │
└──────────────────────┘

Scale to 1K events/sec:
┌─────────────────────────────────────────┐
│  Load Balancer (Nginx)                  │
└────────┬──────────────────┬─────────────┘
         │                  │
         ▼                  ▼
┌────────────────┐   ┌────────────────┐
│  Flask         │   │  Flask         │
│  (10 workers)  │   │  (10 workers)  │
└────────┬───────┘   └────────┬───────┘
         │                    │
         └──────────┬─────────┘
                    ▼
         ┌─────────────────────┐
         │  MongoDB Replica Set│
         │  (3 nodes)          │
         └─────────────────────┘

Scale to 10K+ events/sec:
┌─────────────────────────────────────────┐
│  Load Balancer (Nginx)                  │
└────────┬──────────────────┬─────────────┘
         │                  │
         ▼                  ▼
┌────────────────┐   ┌────────────────┐
│  Flask         │   │  Flask         │
│  Ingestion     │   │  Ingestion     │
└────────┬───────┘   └────────┬───────┘
         │                    │
         └──────────┬─────────┘
                    ▼
         ┌─────────────────────┐
         │  Kafka Cluster      │
         │  (3 brokers)        │
         │  Topics:            │
         │  - raw_events       │
         │  - scored_events    │
         │  - alerts           │
         └────────┬────────────┘
                  │
         ┌────────┴──────────┐
         │                   │
         ▼                   ▼
┌────────────────┐   ┌───────────────┐
│  Consumer:     │   │  Consumer:    │
│  Scoring       │   │  Storage      │
│  (10 workers)  │   │  (5 workers)  │
└────────────────┘   └───────┬───────┘
                             │
                             ▼
                  ┌─────────────────────┐
                  │  MongoDB Sharded    │
                  │  (6 shards)         │
                  └─────────────────────┘
```

## Technology Stack Summary

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| **Data Ingestion** | Flask + Gunicorn | Simple, Python native, mTLS support |
| **Message Queue** | Kafka (optional) | High throughput, replay capability |
| **Event Store** | MongoDB | JSON-native, flexible schema, TTL indexes |
| **Feature Store** | Parquet + Redis | Fast batch (Parquet), low-latency online (Redis) |
| **ML Framework** | scikit-learn + TensorFlow + XGBoost | Industry standard, mature |
| **Hyperparameter Tuning** | Optuna | Bayesian optimization, parallel trials |
| **Explainability** | SHAP | Model-agnostic, additive feature attribution |
| **Monitoring** | Prometheus + Grafana | Standard observability stack |
| **Deployment** | Docker + Kubernetes (optional) | Containerization, autoscaling |
| **Model Versioning** | Filesystem + metadata.json | Simple, no external dependencies |
| **CI/CD** | GitHub Actions | Free, integrated with GitHub |

## Performance Benchmarks

| Metric | Current | Target |
|--------|---------|--------|
| **Scoring Latency (p95)** | 87ms | <100ms |
| **Feature Computation** | 42ms | <50ms |
| **Model Inference** | 18ms | <20ms |
| **Throughput** | 100 events/sec | 1000 events/sec |
| **Training Time** | 15 min (30 days) | <30 min |
| **Model Size** | 12 MB | <50 MB |
| **Memory per Worker** | 800 MB | <2 GB |

## Next: Implementation Steps

See companion files:
- `training_pipeline.py` - Full training implementation
- `scoring_server.py` - Online scoring API
- `generate_synthetic_data.py` - Data generator
- `demo_e2e.py` - Complete end-to-end demo
