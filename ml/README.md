# Machine Learning Pipeline for Insider Threat Detection

This directory contains the ML pipeline for anomaly detection and risk scoring of security events.

## 🚀 Quick Start

**New to ML? Start here:**

```bash
# 1. Prepare your datasets (auto-detect all datasets in ml/dataset/)
python ml/quick_start_ml.py --auto

# 2. Or prepare specific dataset
python ml/prepare_dataset.py -i ml/dataset/insider_threat_dataset.csv -o ml/dataset/prepared.csv -t insider_threat

# 3. Train models
python ml/train.py --data-source file --data-file ml/dataset/prepared.csv --output-dir ml/models

# 4. Make predictions
python ml/predict.py --models-dir ml/models --input-file ml/dataset/prepared.csv
```

**For ML experts and advanced usage, see:** [`ML_EXPERT_GUIDE.md`](ML_EXPERT_GUIDE.md)

## Directory Structure

```
ml/
├── dataset/              # Directory for datasets (CSV files)
├── models/              # Directory for trained models (created after training)
├── preprocessing.py     # Data cleaning and preparation
├── feature_engineering.py # Behavioral feature extraction
├── anomaly_models.py     # Isolation Forest anomaly detection
├── risk_scoring.py       # Risk score prediction (0-100)
├── train.py             # Training pipeline
├── predict.py           # Prediction pipeline
└── README.md            # This file
```

## Features

### 1. Anomaly Detection (Isolation Forest)
- Unsupervised learning for detecting unusual patterns
- No labeled data required
- Identifies outliers in user behavior

### 2. Risk Scoring (Random Forest / Logistic Regression)
- Predicts risk scores from 0-100
- Based on behavioral features and event patterns
- Categorizes risk as: low (0-33), medium (34-66), high (67-100)

### 3. Behavioral Feature Extraction
- **Login Features**: Login frequency, failed logins, unique sources
- **File Activity**: File operations, creates, deletes, modifies
- **Network Activity**: Connection counts, unique destinations
- **Command Features**: Commands executed, sudo usage, command diversity

### 4. Synthetic Dataset Generator
- Generates realistic synthetic data when real data is unavailable
- Useful for testing and development
- Includes realistic patterns (failed logins, high-severity events, etc.)

## Installation

Install required dependencies:

```bash
pip install -r requirements.txt
```

Or install ML-specific dependencies:

```bash
pip install scikit-learn pandas numpy joblib
```

## Usage

### Training Models

#### Train from MongoDB:

```bash
python ml/train.py --data-source mongodb \
                   --mongo-uri mongodb://root:rootpassword@localhost:27017/ \
                   --db-name insider_threat_db \
                   --limit 10000 \
                   --output-dir ml/models
```

#### Train from CSV file:

```bash
python ml/train.py --data-source file \
                   --data-file ml/dataset/logs.csv \
                   --output-dir ml/models
```

#### Train with synthetic data:

```bash
python ml/train.py --data-source synthetic \
                   --output-dir ml/models
```

#### Use synthetic data if real data is insufficient:

```bash
python ml/train.py --data-source mongodb \
                   --use-synthetic \
                   --output-dir ml/models
```

### Making Predictions

#### Predict from MongoDB:

```bash
python ml/predict.py --models-dir ml/models \
                     --mongo-uri mongodb://root:rootpassword@localhost:27017/ \
                     --db-name insider_threat_db \
                     --limit 100
```

#### Predict from CSV file:

```bash
python ml/predict.py --models-dir ml/models \
                     --input-file ml/dataset/logs.csv \
                     --output-file predictions.csv
```

#### Get summary only:

```bash
python ml/predict.py --models-dir ml/models \
                     --summary-only
```

## Model Details

### Anomaly Detection Model

- **Algorithm**: Isolation Forest
- **Type**: Unsupervised
- **Output**: 
  - `is_anomaly`: Binary (0=normal, 1=anomaly)
  - `anomaly_score`: Lower scores = more anomalous
  - `anomaly_probability`: 0-1 probability of being an anomaly

**Parameters**:
- `contamination`: Expected proportion of anomalies (default: 0.1 = 10%)
- `n_estimators`: Number of trees (default: 100)

### Risk Scoring Model

- **Algorithm**: Random Forest Regressor
- **Type**: Supervised (uses generated risk labels)
- **Output**: 
  - `risk_score`: Continuous score from 0-100
  - `risk_category`: Categorical (low, medium, high)

**Risk Score Calculation**:
- Base score from severity (low=20, medium=50, high=80)
- Additional points for:
  - Failed logins (+5 per failure, max +20)
  - File deletions (+3 per delete, max +15)
  - Sudo commands (+2 per command, max +10)
  - Night-time activity (+5)
  - Weekend activity (+3)

## Feature Engineering

### Time-Based Features
- Hour of day
- Day of week
- Day of month
- Month
- Is weekend (binary)
- Is business hours (binary)
- Is night (binary)

### Behavioral Features (24-hour windows)
- Login count
- Failed login count
- Unique login sources
- File operations count
- File creates/deletes/modifies
- Network connections
- Unique destinations
- Commands executed
- Sudo commands
- Command diversity

### Categorical Encodings
- Event type (label encoded)
- Severity (numeric: 0=low, 1=medium, 2=high)
- Username (label encoded)
- Device (label encoded)

## Integration with Server

To integrate ML predictions into the Flask API:

```python
from ml.predict import ThreatPredictor

# Initialize predictor
predictor = ThreatPredictor(models_dir='ml/models')

# Predict for a single log entry
log_entry = {
    'timestamp': '2025-01-01T10:00:00Z',
    'username': 'user1',
    'event_type': 'login',
    'details': 'Successful login',
    'severity': 'low',
    'mtls_client_cn': 'device1'
}

result = predictor.predict_single(log_entry)
print(f"Anomaly: {result['is_anomaly']}, Risk Score: {result['risk_score']}")
```

## Model Files

After training, the following files are created in `ml/models/`:

- `anomaly_detector.pkl`: Trained Isolation Forest model
- `risk_scorer.pkl`: Trained Random Forest model
- `feature_info.json`: Feature names and metadata

## Performance Considerations

- **Training Time**: ~1-5 minutes for 10,000 records
- **Prediction Time**: ~10-50ms per log entry
- **Memory Usage**: ~100-500MB for models
- **Model Size**: ~1-10MB per model file

## Troubleshooting

### "Model not trained" error
- Run `train.py` first to train models
- Check that model files exist in `ml/models/`

### "Missing features" warning
- Ensure feature engineering is applied
- Check that all required columns exist in input data

### Low prediction accuracy
- Train with more data (10,000+ records recommended)
- Adjust model parameters (contamination, n_estimators)
- Check feature quality and relevance

## Example Workflow

1. **Collect Data**: Ensure logs are being collected in MongoDB
2. **Train Models**: Run `train.py` with your data
3. **Validate**: Check model performance and feature importance
4. **Deploy**: Use `predict.py` or integrate into API
5. **Monitor**: Regularly retrain with new data

## Future Enhancements

- [ ] Real-time streaming predictions
- [ ] Model versioning and A/B testing
- [ ] Automated retraining pipeline
- [ ] Advanced feature engineering (time series, sequences)
- [ ] Deep learning models (LSTM, Transformer)
- [ ] Explainability (SHAP values, feature importance)

