# Machine Learning Expert Guide: Insider Threat Detection

## 🎯 Overview

This guide provides a **professional, production-ready** approach to building and deploying ML models for insider threat detection. It follows industry best practices and ML engineering principles.

---

## 📊 Dataset Preparation

### Step 1: Understand Your Data

You have datasets in `/ml/dataset/`:
- **`insider_threat_dataset.csv`**: Employee behavior data (print, burn, access, travel)
- **`Linux_2k.log_structured.csv`**: Linux system authentication logs
- **`Linux_2k.log`**: Raw log file

### Step 2: Prepare Datasets

Use the automated preparation script:

```bash
# Prepare insider threat dataset
python ml/prepare_dataset.py \
    -i ml/dataset/insider_threat_dataset.csv \
    -o ml/dataset/prepared_insider_threat.csv \
    -t insider_threat

# Prepare Linux log dataset
python ml/prepare_dataset.py \
    -i ml/dataset/Linux_2k.log_structured.csv \
    -o ml/dataset/prepared_linux_log.csv \
    -t linux_log

# Combine multiple datasets (optional)
python -c "
import pandas as pd
df1 = pd.read_csv('ml/dataset/prepared_insider_threat.csv')
df2 = pd.read_csv('ml/dataset/prepared_linux_log.csv')
combined = pd.concat([df1, df2], ignore_index=True)
combined.to_csv('ml/dataset/prepared_combined.csv', index=False)
print(f'Combined dataset: {len(combined)} records')
"
```

### Step 3: Validate Data Quality

```bash
# The preparation script automatically validates, but you can check manually:
python ml/prepare_dataset.py \
    -i ml/dataset/prepared_combined.csv \
    -o ml/dataset/validated.csv \
    -t custom
```

**Data Quality Checklist:**
- ✅ No missing timestamps
- ✅ Username field populated
- ✅ Event types are meaningful
- ✅ Severity values are valid (low/medium/high)
- ✅ Date range is reasonable
- ✅ No duplicate records (or intentional duplicates)

---

## 🔬 Feature Engineering Strategy

### Current Features (31 total)

#### Time-Based Features (7)
- `hour`, `day_of_week`, `day_of_month`, `month`
- `is_weekend`, `is_business_hours`, `is_night`

#### Behavioral Features (16)
- **Login**: count, failed count, unique sources, frequency
- **File**: operations, creates, deletes, modifies, rate
- **Network**: connections, unique destinations, rate
- **Commands**: executed, unique, sudo, diversity

#### Categorical Encodings (8)
- `event_type_encoded`, `severity_numeric`
- `username_encoded`, `device_encoded`
- `has_details`, `details_length`

### Advanced Feature Engineering (Optional)

For better performance, consider adding:

1. **Temporal Patterns**:
   - Time since last login
   - Activity frequency (events per hour)
   - Burst detection (sudden activity spikes)

2. **User Behavior Baselines**:
   - Deviation from user's normal activity pattern
   - First-time event types for user
   - Unusual time-of-day activity

3. **Sequence Features**:
   - Event sequence patterns (e.g., login → file_access → network)
   - Command chain analysis
   - Privilege escalation patterns

4. **Statistical Features**:
   - Z-scores for activity counts
   - Percentile ranks
   - Moving averages

---

## 🎓 Training Best Practices

### Step 1: Data Splitting

**Critical**: Always split data before any preprocessing to avoid data leakage!

```python
from sklearn.model_selection import train_test_split

# Time-based split (recommended for time series)
df_sorted = df.sort_values('timestamp')
split_idx = int(len(df_sorted) * 0.8)
train_df = df_sorted[:split_idx]
test_df = df_sorted[split_idx:]

# Or random split (if time doesn't matter)
train_df, test_df = train_test_split(df, test_size=0.2, random_state=42)
```

### Step 2: Train Models

```bash
# Train from prepared dataset
python ml/train.py \
    --data-source file \
    --data-file ml/dataset/prepared_combined.csv \
    --output-dir ml/models \
    --use-synthetic  # Use if you have < 1000 records
```

### Step 3: Model Selection & Hyperparameter Tuning

**Current Models:**
- **Anomaly Detection**: Isolation Forest (unsupervised)
- **Risk Scoring**: Random Forest Regressor (supervised)

**Hyperparameter Tuning** (for better performance):

```python
from sklearn.model_selection import GridSearchCV

# For Isolation Forest
param_grid = {
    'contamination': [0.05, 0.1, 0.15, 0.2],
    'n_estimators': [50, 100, 200],
    'max_samples': ['auto', 0.5, 0.8]
}

# For Random Forest
param_grid = {
    'n_estimators': [100, 200, 300],
    'max_depth': [5, 10, 15, None],
    'min_samples_split': [2, 5, 10]
}
```

### Step 4: Model Evaluation

```bash
# Evaluate models
python ml/evaluate_models.py \
    --models-dir ml/models \
    --test-data ml/dataset/prepared_combined.csv \
    --output-dir ml/evaluation_results
```

**Key Metrics:**
- **Anomaly Detection**: Precision, Recall, F1-score, ROC-AUC
- **Risk Scoring**: MAE, RMSE, R², Correlation with actual risk

---

## 📈 Model Performance Optimization

### 1. Handle Class Imbalance

If you have labeled malicious events:

```python
from imblearn.over_sampling import SMOTE
from imblearn.under_sampling import RandomUnderSampler

# Oversample minority class
smote = SMOTE(random_state=42)
X_resampled, y_resampled = smote.fit_resample(X_train, y_train)
```

### 2. Feature Selection

Remove irrelevant features:

```python
from sklearn.feature_selection import SelectKBest, f_classif

# Select top 20 features
selector = SelectKBest(f_classif, k=20)
X_selected = selector.fit_transform(X_train, y_train)
```

### 3. Ensemble Methods

Combine multiple models:

```python
from sklearn.ensemble import VotingClassifier

# Combine Isolation Forest + Autoencoder + One-Class SVM
ensemble = VotingClassifier([
    ('isolation_forest', isolation_model),
    ('autoencoder', autoencoder_model),
    ('one_class_svm', svm_model)
])
```

### 4. Cross-Validation

```python
from sklearn.model_selection import TimeSeriesSplit

# Time series cross-validation
tscv = TimeSeriesSplit(n_splits=5)
for train_idx, test_idx in tscv.split(X):
    X_train, X_test = X[train_idx], X[test_idx]
    # Train and evaluate
```

---

## 🚀 Production Deployment

### 1. Model Versioning

```python
import joblib
from datetime import datetime

# Save with version
version = datetime.now().strftime('%Y%m%d_%H%M%S')
model_path = f'ml/models/anomaly_detector_v{version}.pkl'
model.save(model_path)

# Track in metadata
metadata = {
    'version': version,
    'trained_at': datetime.now().isoformat(),
    'n_samples': len(train_df),
    'features': feature_names,
    'performance': evaluation_metrics
}
```

### 2. Model Monitoring

Track model performance in production:

```python
# Log predictions
prediction_log = {
    'timestamp': datetime.now(),
    'event_id': event['_id'],
    'prediction': prediction,
    'confidence': confidence,
    'model_version': model_version
}
```

### 3. Retraining Pipeline

```bash
# Automated retraining script
python ml/retrain_pipeline.py \
    --trigger daily \
    --min-new-data 1000 \
    --performance-threshold 0.85
```

---

## 🔍 Model Interpretability

### SHAP Values (Explainability)

```python
import shap

# For tree-based models
explainer = shap.TreeExplainer(model)
shap_values = explainer.shap_values(X_sample)

# Visualize
shap.summary_plot(shap_values, X_sample)
```

### Feature Importance

```python
# Get feature importance
importance = model.get_feature_importance()

# Top 10 most important features
top_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)[:10]
for feature, score in top_features:
    print(f"{feature}: {score:.4f}")
```

---

## 📊 Evaluation Metrics

### Anomaly Detection Metrics

```python
from sklearn.metrics import (
    precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score,
    confusion_matrix
)

# If you have ground truth labels
precision = precision_score(y_true, y_pred)
recall = recall_score(y_true, y_pred)
f1 = f1_score(y_true, y_pred)
roc_auc = roc_auc_score(y_true, y_scores)
pr_auc = average_precision_score(y_true, y_scores)

# Confusion matrix
cm = confusion_matrix(y_true, y_pred)
```

### Risk Scoring Metrics

```python
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

mae = mean_absolute_error(y_true, y_pred)
rmse = np.sqrt(mean_squared_error(y_true, y_pred))
r2 = r2_score(y_true, y_pred)
correlation = np.corrcoef(y_true, y_pred)[0, 1]
```

---

## 🛠️ Complete Training Workflow

### Step-by-Step Process

```bash
# 1. Prepare datasets
python ml/prepare_dataset.py -i ml/dataset/insider_threat_dataset.csv \
    -o ml/dataset/prepared_insider_threat.csv -t insider_threat

python ml/prepare_dataset.py -i ml/dataset/Linux_2k.log_structured.csv \
    -o ml/dataset/prepared_linux_log.csv -t linux_log

# 2. Combine datasets (optional)
python -c "
import pandas as pd
df1 = pd.read_csv('ml/dataset/prepared_insider_threat.csv')
df2 = pd.read_csv('ml/dataset/prepared_linux_log.csv')
combined = pd.concat([df1, df2], ignore_index=True)
combined.to_csv('ml/dataset/prepared_combined.csv', index=False)
print(f'Combined: {len(combined)} records')
"

# 3. Train models
python ml/train.py \
    --data-source file \
    --data-file ml/dataset/prepared_combined.csv \
    --output-dir ml/models \
    --use-synthetic

# 4. Evaluate models
python ml/evaluate_models.py \
    --models-dir ml/models \
    --test-data ml/dataset/prepared_combined.csv

# 5. Make predictions
python ml/predict.py \
    --models-dir ml/models \
    --input-file ml/dataset/prepared_combined.csv \
    --output-file ml/predictions.csv
```

---

## 🎯 Advanced Techniques

### 1. Deep Learning (Optional)

For complex patterns, consider:

```python
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout

# LSTM for sequence detection
model = Sequential([
    LSTM(64, return_sequences=True, input_shape=(sequence_length, n_features)),
    Dropout(0.2),
    LSTM(32),
    Dropout(0.2),
    Dense(1, activation='sigmoid')
])
```

### 2. Autoencoders for Anomaly Detection

```python
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Dense

# Autoencoder
input_layer = Input(shape=(n_features,))
encoded = Dense(32, activation='relu')(input_layer)
decoded = Dense(n_features, activation='sigmoid')(encoded)
autoencoder = Model(input_layer, decoded)
```

### 3. Time Series Analysis

```python
from statsmodels.tsa.seasonal import seasonal_decompose

# Detect anomalies in time series
decomposition = seasonal_decompose(activity_counts, model='additive')
residuals = decomposition.resid
anomalies = residuals[abs(residuals) > 2 * residuals.std()]
```

---

## 📋 Production Checklist

- [ ] Data quality validated
- [ ] Features engineered and selected
- [ ] Models trained with proper train/test split
- [ ] Models evaluated with appropriate metrics
- [ ] Hyperparameters tuned
- [ ] Model versioning implemented
- [ ] Monitoring and logging set up
- [ ] Retraining pipeline automated
- [ ] Model interpretability (SHAP) implemented
- [ ] Performance benchmarks established
- [ ] Documentation complete

---

## 🐛 Troubleshooting

### Low Model Performance

1. **Check data quality**: Missing values, outliers, class imbalance
2. **Feature engineering**: Add more relevant features
3. **Hyperparameter tuning**: Optimize model parameters
4. **More data**: Collect more training samples
5. **Different algorithms**: Try XGBoost, LightGBM, or neural networks

### Overfitting

1. **Regularization**: Add L1/L2 regularization
2. **Cross-validation**: Use proper CV strategy
3. **Feature selection**: Remove irrelevant features
4. **More data**: Increase training set size
5. **Early stopping**: Stop training when validation loss increases

### Slow Training

1. **Feature reduction**: Use fewer features
2. **Sample reduction**: Use stratified sampling
3. **Parallel processing**: Use `n_jobs=-1`
4. **GPU acceleration**: Use GPU for deep learning
5. **Model simplification**: Use simpler models

---

## 📚 References

- **Scikit-learn Documentation**: https://scikit-learn.org/
- **Isolation Forest Paper**: Liu et al. (2008)
- **Feature Engineering**: "Feature Engineering for Machine Learning" by Alice Zheng
- **Model Interpretability**: "Interpretable Machine Learning" by Christoph Molnar

---

## 🎓 Next Steps

1. **Start with prepared datasets**: Use `prepare_dataset.py`
2. **Train baseline models**: Use existing `train.py`
3. **Evaluate performance**: Use evaluation scripts
4. **Iterate and improve**: Add features, tune hyperparameters
5. **Deploy to production**: Integrate with Flask API
6. **Monitor and retrain**: Set up automated retraining

---

**Remember**: ML is iterative. Start simple, measure, improve, repeat! 🚀

