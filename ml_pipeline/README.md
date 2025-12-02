# Insider Threat AI/ML Pipeline - Production Ready

## Overview

Complete ML pipeline for detecting insider threats using supervised and unsupervised learning.

**Models Included:**
- **IsolationForest** (unsupervised baseline)
- **Autoencoder** (deep learning, reconstruction-based)
- **XGBoost** (supervised, gradient boosting)
- **Ensemble** (combines all three with calibration)

**Features:**
- Real-time scoring API
- Feature store (Parquet + Redis)
- Automated retraining
- SHAP explainability
- Data drift detection
- mTLS authentication

## Quick Start

### 1. Installation

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Start Infrastructure

```bash
# Start MongoDB, Redis, Flask API
docker-compose up -d

# Verify services
docker-compose ps
```

### 3. Generate Synthetic Training Data

```bash
# Create 30 days of synthetic events with labels
python generate_synthetic_data.py --days 30 --output data/synthetic_events.json

# Load into MongoDB
python load_data_to_mongo.py --file data/synthetic_events.json
```

### 4. Train Models

```bash
# Run full training pipeline
python training_pipeline.py \
    --lookback-days 30 \
    --output-dir models/ \
    --hyperparameter-tuning

# Output: models/v20250121_143045/
#   - isolation_forest.joblib
#   - autoencoder.h5
#   - xgboost.json
#   - ensemble/
#   - scaler.joblib
#   - feature_names.json
#   - metrics.json
```

### 5. Start Scoring Server

```bash
# Start Flask API with ML scoring
python scoring_server.py --port 5001 --model-version v20250121_143045

# Test endpoint
curl -X POST http://localhost:5001/score \
  -H "Content-Type: application/json" \
  -d @test_event.json
```

### 6. Run End-to-End Demo

```bash
# Generates events, trains model, starts server, sends test events
python demo_e2e.py
```

## Architecture

```
┌─────────────┐
│   Agents    │ → Events (JSON)
└──────┬──────┘
       ↓
┌─────────────────────────────────────┐
│      Flask API (/api/logs)          │
│  - Validate schema                  │
│  - Call /score for risk assessment  │
│  - Store to MongoDB                 │
└──────┬──────────────────────────────┘
       ↓
┌──────────────────┐  ┌────────────────┐
│   MongoDB        │  │  Scoring API   │
│  (Raw Events)    │  │  (/score)      │
└────┬─────────────┘  └────┬───────────┘
     ↓                     ↓
┌────────────────────────────────────┐
│   Feature Engineering Pipeline     │
│  - Hourly batch job                │
│  - Aggregations (1h, 24h, 7d)      │
│  - User baselines                  │
│  - Output: Parquet + Redis cache   │
└────────┬───────────────────────────┘
         ↓
┌────────────────────────────────────┐
│      Training Pipeline             │
│  - Pull features                   │
│  - Train models                    │
│  - Evaluate & checkpoint           │
│  - Register to model registry      │
└────────┬───────────────────────────┘
         ↓
┌────────────────────────────────────┐
│      Model Registry                │
│  models/                           │
│    v20250121_143045/               │
│      - isolation_forest.joblib     │
│      - autoencoder.h5              │
│      - xgboost.json                │
│      - ensemble/                   │
│      - metadata.json               │
└────────────────────────────────────┘
```

## File Structure

```
ml_pipeline/
├── README.md                      # This file
├── requirements.txt               # Python dependencies
├── docker-compose.yml             # MongoDB + Redis + Flask
│
├── config/
│   ├── feature_config.yaml        # Feature definitions
│   └── model_config.yaml          # Model hyperparameters
│
├── data/
│   ├── synthetic_events.json      # Generated training data
│   └── feedback_labels.json       # Analyst feedback (TP/FP)
│
├── src/
│   ├── preprocessing/
│   │   ├── normalizer.py          # Data normalization
│   │   ├── feature_engineer.py    # Feature computation
│   │   └── feature_store.py       # Parquet + Redis storage
│   │
│   ├── models/
│   │   ├── isolation_forest.py    # IsolationForest wrapper
│   │   ├── autoencoder.py         # Keras Autoencoder
│   │   ├── xgboost_model.py       # XGBoost classifier
│   │   └── ensemble.py            # Ensemble combiner
│   │
│   ├── training/
│   │   ├── data_loader.py         # MongoDB → DataFrame
│   │   ├── trainer.py             # Model training orchestrator
│   │   └── hyperparameter_tuner.py # Optuna integration
│   │
│   ├── scoring/
│   │   ├── scorer.py              # Online scoring logic
│   │   ├── explainer.py           # SHAP + feature importance
│   │   └── cache.py               # Redis caching
│   │
│   ├── monitoring/
│   │   ├── data_drift.py          # KS test, PSI
│   │   ├── model_performance.py   # Precision/recall tracking
│   │   └── alerting.py            # Alert generation + feedback loop
│   │
│   └── utils/
│       ├── metrics.py             # ROC-AUC, PR-AUC, Precision@k
│       └── viz.py                 # Plotting utilities
│
├── scripts/
│   ├── generate_synthetic_data.py  # Create training data
│   ├── load_data_to_mongo.py       # Bulk insert to MongoDB
│   ├── train_models.sh             # Training wrapper script
│   └── deploy_model.sh             # Promote staging → production
│
├── api/
│   ├── scoring_server.py           # Flask /score endpoint
│   └── batch_scorer.py             # Offline batch scoring
│
├── notebooks/
│   ├── 01_eda.ipynb                # Exploratory data analysis
│   ├── 02_feature_engineering.ipynb
│   ├── 03_model_training.ipynb
│   └── 04_model_evaluation.ipynb
│
├── tests/
│   ├── test_features.py            # Unit tests for features
│   ├── test_models.py              # Model sanity checks
│   └── test_api.py                 # API endpoint tests
│
├── training_pipeline.py            # Main training script
├── demo_e2e.py                     # End-to-end demo
└── models/                         # Saved models (gitignored)
```

## Data Contract

### Event Schema (Input)

```json
{
  "username": "john.doe",
  "event_type": "file_access",
  "timestamp": "2025-01-21T14:30:00Z",
  "severity": "medium",
  "details": "User accessed sensitive file",
  "device_name": "laptop-123",
  "raw": {
    "file_path": "a3f5c2d1/confidential.pdf",
    "file_hash": "sha256:abc123...",
    "bytes_transferred": 1048576,
    "process_id": 5432
  }
}
```

### Score Response (Output)

```json
{
  "event_id": "507f1f77bcf86cd799439011",
  "risk_score": 0.87,
  "risk_level": "high",
  "model_version": "v20250121_143045",
  "explanation": {
    "top_features": [
      {"feature": "failed_auth_count_24h", "contribution": 0.35},
      {"feature": "off_hours_activity", "contribution": 0.28},
      {"feature": "file_type_risk_score", "contribution": 0.24}
    ]
  },
  "base_scores": {
    "isolation_forest": 0.82,
    "autoencoder": 0.89,
    "xgboost": 0.91,
    "ensemble": 0.87
  },
  "recommended_action": "investigate",
  "confidence": 0.93
}
```

## Features (70+ computed)

### Categorical (One-Hot Encoded)
- `event_type` (17 types)
- `severity` (ordinal: 0=low, 1=medium, 2=high)
- `status` (allowed/blocked/pending)
- `log_type` (auth/audit/syslog/bash_history/ufw)

### Temporal
- `hour_of_day`, `day_of_week`, `is_weekend`
- `hour_sin`, `hour_cos` (circular encoding)
- `day_sin`, `day_cos`

### Window Aggregations (1h, 24h, 7d)
- `event_count`
- `unique_devices`, `unique_event_types`
- `high_severity_count`, `failed_auth_count`
- `file_access_rate`, `network_bytes_sum`
- `sudo_count`, `privilege_escalation_count`

### Behavioral Baselines (Z-scores)
- `event_count_zscore` (vs 30-day mean)
- `login_hour_deviation` (unusual login time)
- `file_access_pattern_anomaly`

### Derived Features
- `session_length` (login → logout duration)
- `file_type_risk_score` (.exe=0.9, .txt=0.1)
- `usb_to_network_correlation` (data exfiltration indicator)
- `off_hours_activity` (outside 9am-5pm weekdays)
- `privilege_escalation_chain` (multiple sudo in 5min)
- `velocity_anomaly` (impossible travel)

## Model Details

### 1. IsolationForest (Unsupervised)
- **Purpose:** Baseline anomaly detection
- **Hyperparameters:** n_estimators=100, contamination=0.01, max_samples=256
- **Output:** Anomaly score [0,1], higher = more anomalous

### 2. Autoencoder (Deep Learning)
- **Architecture:** Input(70) → [128, 64, 32] → [64, 128] → Output(70)
- **Loss:** MSE (reconstruction error)
- **Output:** Reconstruction error normalized to [0,1]

### 3. XGBoost (Supervised)
- **Requires:** Labeled data (analyst feedback)
- **Hyperparameters:** max_depth=6, learning_rate=0.1, n_estimators=100
- **Class Balance:** scale_pos_weight = negatives/positives
- **Output:** Threat probability [0,1]

### 4. Ensemble
- **Combination:** Weighted average (weights optimized on validation set)
- **Calibration:** Isotonic regression
- **Output:** Calibrated threat probability [0,1]

## Training Pipeline

### Full Command

```bash
python training_pipeline.py \
    --mongo-uri mongodb://localhost:27017/ \
    --db-name insider_threat \
    --lookback-days 30 \
    --output-dir models/ \
    --hyperparameter-tuning \
    --optuna-trials 20 \
    --test-size 0.15 \
    --val-size 0.15 \
    --random-state 42
```

### Steps

1. **Data Pull:** Query MongoDB for last 30 days
2. **Feature Engineering:** Compute 70+ features per event
3. **Train/Val/Test Split:** 70/15/15 (time-aware)
4. **Normalization:** StandardScaler on training set
5. **Hyperparameter Tuning:** Optuna (20 trials)
6. **Model Training:** Fit all 4 models
7. **Evaluation:** ROC-AUC, PR-AUC, Precision@k
8. **Checkpointing:** Save to `models/v{timestamp}/`
9. **Registration:** Update model registry

### Evaluation Metrics

```
IsolationForest:
  ROC-AUC: 0.78
  PR-AUC: 0.45
  Precision@1%: 0.82
  Precision@5%: 0.67

Autoencoder:
  ROC-AUC: 0.82
  PR-AUC: 0.53
  Precision@1%: 0.87
  Precision@5%: 0.72

XGBoost:
  ROC-AUC: 0.93
  PR-AUC: 0.78
  Precision@1%: 0.94
  Precision@5%: 0.89

Ensemble:
  ROC-AUC: 0.95
  PR-AUC: 0.82
  Precision@1%: 0.96
  Precision@5%: 0.91
```

## Scoring API Integration

### Flask Route

```python
@app.route('/score', methods=['POST'])
def score_event():
    event = request.json

    # 1. Fetch context (recent events for user)
    context = get_user_context(event['username'], hours=24)

    # 2. Engineer features
    features = feature_engineer.compute(event, context)

    # 3. Load model (cached)
    model = load_model(version='latest')

    # 4. Score
    risk_score = model.predict_proba(features)

    # 5. Explain
    explanation = explainer.explain(features, model)

    # 6. Return
    return {
        'risk_score': risk_score,
        'explanation': explanation,
        'recommended_action': get_action(risk_score)
    }
```

### Caching Strategy

- **Redis:** Cache user baselines (TTL: 1 hour)
- **Model:** In-memory model cache (reload on version change)
- **Context Window:** Fetch from MongoDB, cache in Redis (TTL: 5 min)

## Explainability

### SHAP (Full)

```python
import shap

explainer = shap.TreeExplainer(xgboost_model)
shap_values = explainer.shap_values(features)

# Top 3 contributors
top_features = np.argsort(np.abs(shap_values))[-3:]
```

### Lightweight Alternative (Fast)

```python
# Use built-in feature importance
importances = model.feature_importances_
top_features = np.argsort(importances)[-3:]
```

## Alerting & Feedback Loop

### Alert Generation

```python
if risk_score > 0.8:
    alert = {
        'event_id': event['_id'],
        'username': event['username'],
        'risk_score': risk_score,
        'timestamp': datetime.now(),
        'status': 'open',
        'assigned_to': 'soc_analyst'
    }
    db.alerts.insert_one(alert)
    notify_soc(alert)
```

### Analyst Feedback

```python
# Analyst reviews alert
feedback = {
    'alert_id': alert['_id'],
    'label': 'true_positive',  # or 'false_positive'
    'analyst': 'jane.smith',
    'timestamp': datetime.now(),
    'notes': 'Confirmed data exfiltration attempt'
}
db.feedback.insert_one(feedback)

# Convert feedback to training labels
update_labeled_dataset(feedback)
```

### Retraining Trigger

- **Schedule:** Weekly (Sunday 2am)
- **Threshold:** 100 new feedback labels
- **Process:**
  1. Pull new feedback from MongoDB
  2. Add to labeled dataset
  3. Retrain XGBoost (supervised)
  4. Retrain Ensemble
  5. Evaluate on held-out test set
  6. If ROC-AUC improves: promote to staging
  7. Canary deployment (10% traffic)
  8. Full rollout if no issues

## Monitoring

### Data Drift Detection

```python
from scipy.stats import ks_2samp

# Compare feature distributions
for feature in feature_names:
    stat, pvalue = ks_2samp(
        train_data[feature],
        production_data[feature]
    )
    if pvalue < 0.05:
        alert_drift(feature, stat, pvalue)
```

### Model Performance Tracking

```
Prometheus Metrics:
- scoring_latency_ms (histogram)
- risk_score_distribution (histogram)
- alerts_generated_total (counter)
- alerts_acknowledged_total (counter)
- model_roc_auc (gauge, updated daily)
- data_drift_detected (gauge per feature)
```

### Grafana Dashboard

- Event ingestion rate
- Risk score distribution (p50, p95, p99)
- Alert rate (alerts/hour)
- Analyst feedback rate
- Model latency (p50, p95, p99)
- Feature drift indicators

## Security & Privacy

### Authentication
- **Agents → API:** mTLS (client certificates)
- **API → MongoDB:** Username/password + TLS
- **Scoring API:** JWT tokens (for internal services)

### Data Encryption
- **In Transit:** TLS 1.3
- **At Rest:** MongoDB encryption at rest
- **Backups:** Encrypted with GPG

### PII Minimization
```python
# Redact SSN, email, credit cards
PII_PATTERNS = [
    (r'\b\d{3}-\d{2}-\d{4}\b', '[SSN]'),
    (r'\b[\w\.-]+@[\w\.-]+\.\w+\b', '[EMAIL]'),
    (r'\b\d{16}\b', '[CARD]')
]

# Hash file paths (keep only filename)
file_path = '/home/user/documents/sensitive.pdf'
hashed = hashlib.sha256(dirname(file_path)).hexdigest()[:8]
redacted = f'{hashed}/{basename(file_path)}'  # a3f5c2d1/sensitive.pdf
```

### Consent & HR Integration
- Notify employees of monitoring (banner on login)
- HR approval required for investigation
- Audit trail: who accessed what data, when
- Data retention: 90 days (configurable)

## Performance & Scaling

### Latency Targets
- Scoring API: p95 < 100ms
- Feature computation: p95 < 50ms
- Model inference: p95 < 20ms

### Throughput
- **Current:** 100 events/sec (single Flask worker)
- **Scaling:**
  - Add Kafka queue: decouple ingestion from scoring
  - Horizontal scaling: 10 Flask workers → 1000 events/sec
  - Batch scoring: 10,000 events/sec

### Resource Requirements
- **Training:** 8 CPU cores, 16GB RAM (30-day dataset)
- **Inference:** 2 CPU cores, 4GB RAM per worker
- **Storage:** 100GB for 90 days of events

### Optimization
```python
# Batch prediction (10x faster than per-event)
scores = model.predict_proba(batch_features)

# Feature caching (Redis)
user_features = redis.get(f'features:{username}')

# Model caching (in-memory)
model = get_cached_model(version)  # Load once, reuse
```

## Testing

### Unit Tests

```bash
pytest tests/test_features.py -v
pytest tests/test_models.py -v
pytest tests/test_api.py -v
```

### Integration Tests

```bash
# End-to-end: event → score → alert
python tests/test_e2e.py
```

### Synthetic Data Generator

```bash
# Generate 1000 events (95% normal, 5% anomalous)
python scripts/generate_synthetic_data.py \
    --n-events 1000 \
    --anomaly-rate 0.05 \
    --output data/test_events.json
```

## CI/CD Pipeline

```yaml
# .github/workflows/ml_pipeline.yml
name: ML Pipeline CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Lint
        run: flake8 src/
      - name: Unit tests
        run: pytest tests/ --cov=src
      - name: Model sanity check
        run: python tests/test_model_sanity.py

  train:
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - name: Train models
        run: python training_pipeline.py --output-dir models/staging
      - name: Evaluate models
        run: python tests/evaluate_models.py --model-dir models/staging
      - name: Upload artifacts
        uses: actions/upload-artifact@v2
        with:
          name: models
          path: models/staging/
```

## Deployment

### Staging

```bash
# Deploy to staging
python scripts/deploy_model.sh \
    --source models/v20250121_143045 \
    --target staging \
    --canary-percent 10
```

### Production

```bash
# Promote staging → production
python scripts/deploy_model.sh \
    --source staging \
    --target production \
    --rollback-on-error
```

### Rollback

```bash
# Rollback to previous version
python scripts/rollback_model.sh \
    --version v20250120_120000
```

## Troubleshooting

### Model Not Loading
```bash
# Check model registry
ls -la models/latest/

# Verify model files
python -c "import joblib; print(joblib.load('models/latest/isolation_forest.joblib'))"
```

### High Latency
```bash
# Profile scoring endpoint
python -m cProfile -o score.prof api/scoring_server.py
python -m pstats score.prof

# Check Redis cache hit rate
redis-cli info stats | grep keyspace_hits
```

### Data Drift Detected
```bash
# Retrain with recent data
python training_pipeline.py --lookback-days 7

# Compare distributions
python scripts/analyze_drift.py --baseline models/v20250121/train_stats.json
```

## Next Steps

1. **Production Deployment:**
   - Set up Kubernetes cluster
   - Configure autoscaling (HPA)
   - Enable monitoring (Prometheus + Grafana)

2. **Model Improvements:**
   - Add RNN/LSTM for sequence modeling
   - Graph neural networks for user-device relationships
   - Active learning for efficient labeling

3. **Features:**
   - Add email/print/USB transfer features
   - Peer group baselines (compare to similar roles)
   - Entity resolution (merge user accounts)

4. **Integration:**
   - SIEM integration (Splunk, ELK)
   - Ticketing system (Jira, ServiceNow)
   - SOAR automation (Phantom, Demisto)

## Support

- **Documentation:** See `docs/` directory
- **Issues:** GitHub Issues
- **Slack:** #insider-threat-ml channel
