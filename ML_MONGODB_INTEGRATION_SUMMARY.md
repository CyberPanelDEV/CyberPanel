# ML-MongoDB Integration Summary

## ✅ Integration Complete!

Your ML models are now fully integrated with MongoDB. All logs automatically get:
- **ML-based severity rankings** (low, medium, high)
- **Risk scores** (0-100)
- **Anomaly detection** flags
- **ML prediction metadata**

---

## 🎯 What Was Done

### 1. ✅ Processed All Existing Logs
- **170 logs** in MongoDB were processed
- **All logs updated** with ML predictions
- **Severity rankings updated** based on ML risk scores:
  - Low: 147 logs (86.5%)
  - Medium: 2 logs (1.2%)
  - High: 21 logs (12.4%)
- **30 anomalies** detected

### 2. ✅ Integrated with Flask API
- **Real-time ML predictions** for new logs
- Automatic severity ranking when logs arrive
- ML predictions stored in MongoDB documents
- Graceful error handling (ML failures don't break log insertion)

---

## 📊 MongoDB Document Structure

Each log now contains:

```json
{
  "_id": "507f1f77bcf86cd799439011",
  "username": "user1",
  "event_type": "authentication_failure",
  "details": "Failed login attempt",
  "severity": "high",                    // ← ML-determined severity
  "timestamp": "2025-11-26T00:00:00Z",
  "mtls_client_cn": "device1",
  
  // ML Prediction Fields (automatically added):
  "ml_risk_score": 85.7,                // Risk score 0-100
  "ml_risk_category": "high",           // low/medium/high
  "ml_is_anomaly": true,                // Anomaly flag
  "ml_anomaly_score": -0.65,            // Anomaly score
  "ml_anomaly_probability": 0.87,       // Probability 0-1
  "ml_updated_at": "2025-11-26T00:00:00Z"
}
```

---

## 🚀 How It Works

### For New Logs (Automatic)

When a new log arrives via `/api/logs` endpoint:

1. **Log is received** by Flask API
2. **ML prediction is made** automatically
3. **Severity is updated** based on ML risk score:
   - Risk 0-33 → `severity: "low"`
   - Risk 34-66 → `severity: "medium"`
   - Risk 67-100 → `severity: "high"`
4. **ML metadata is stored** in the document
5. **Log is inserted** into MongoDB

**No action needed** - it happens automatically!

### For Existing Logs (Manual)

To update existing logs in MongoDB:

```bash
# Process all logs
python ml/integrate_with_mongodb.py

# Process only logs without ML predictions
python ml/integrate_with_mongodb.py --no-update-existing

# Process specific logs
python ml/integrate_with_mongodb.py --query '{"severity": "high"}'
```

---

## 🔍 Querying ML-Enhanced Logs

### Find High-Risk Logs

```python
from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017/')
db = client['insider_threat_db']

# High-risk logs (ML risk score >= 67)
high_risk = db.logs.find({"ml_risk_score": {"$gte": 67}})
```

### Find Anomalies

```python
# All anomalies
anomalies = db.logs.find({"ml_is_anomaly": True})

# High-risk anomalies
critical = db.logs.find({
    "ml_is_anomaly": True,
    "ml_risk_score": {"$gte": 67}
})
```

### Sort by Risk Score

```python
# Top 10 highest risk logs
top_risks = db.logs.find().sort("ml_risk_score", -1).limit(10)
```

### Get Severity Distribution

```python
# Count by ML-determined severity
pipeline = [
    {"$group": {
        "_id": "$severity",
        "count": {"$sum": 1},
        "avg_risk": {"$avg": "$ml_risk_score"}
    }}
]

results = list(db.logs.aggregate(pipeline))
for r in results:
    print(f"{r['_id']}: {r['count']} logs, avg risk: {r['avg_risk']:.1f}")
```

---

## ⚙️ Configuration

### Enable/Disable ML Predictions

Set environment variable:

```bash
# Enable ML (default)
export ML_ENABLED=true

# Disable ML
export ML_ENABLED=false
```

Or in `docker-compose.yml`:

```yaml
environment:
  ML_ENABLED: "true"  # or "false" to disable
```

---

## 📈 Current Status

### Integration Results:
- ✅ **170 logs** processed and updated
- ✅ **100% success rate** (0 errors)
- ✅ **Real-time ML** enabled in Flask API
- ✅ **Automatic severity ranking** active

### Severity Distribution:
- **Low**: 147 logs (86.5%)
- **Medium**: 2 logs (1.2%)
- **High**: 21 logs (12.4%)

### Anomalies:
- **30 anomalies** detected and flagged

---

## 🔄 Maintenance

### Update Existing Logs Periodically

Run this regularly to update logs with latest ML models:

```bash
# Daily update (add to cron/scheduler)
python ml/integrate_with_mongodb.py --no-update-existing
```

### After Retraining Models

After retraining ML models, update all logs:

```bash
# Retrain models
python ml/train.py --data-source file --data-file ml/dataset/prepared_combined.csv

# Update all logs with new models
python ml/integrate_with_mongodb.py
```

---

## 🎯 Use Cases

### 1. Dashboard Filtering

Filter logs by ML-determined severity in your frontend:

```javascript
// Get high-risk logs
fetch('/api/logs?severity=high')

// Get anomalies
fetch('/api/logs?ml_is_anomaly=true')
```

### 2. Alerting

Set up alerts for high-risk anomalies:

```python
# Check for critical threats
critical = db.logs.find({
    "ml_is_anomaly": True,
    "ml_risk_score": {"$gte": 80}
})

if critical.count() > 0:
    send_alert("Critical threats detected!")
```

### 3. Reporting

Generate reports based on ML predictions:

```python
# Risk score distribution
pipeline = [
    {"$group": {
        "_id": "$ml_risk_category",
        "count": {"$sum": 1}
    }}
]
```

---

## 📝 Files Created

1. **`ml/integrate_with_mongodb.py`** - Integration script
2. **`ml/MONGODB_INTEGRATION_GUIDE.md`** - Detailed guide
3. **`ML_MONGODB_INTEGRATION_SUMMARY.md`** - This file
4. **Updated `server/app.py`** - Real-time ML integration

---

## ✅ Verification

### Check if ML is Working

```python
from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017/')
db = client['insider_threat_db']

# Check recent logs for ML predictions
recent = db.logs.find().sort("timestamp", -1).limit(5)

for log in recent:
    if 'ml_risk_score' in log:
        print(f"✓ ML enabled: Risk={log['ml_risk_score']:.1f}, Severity={log['severity']}")
    else:
        print("✗ ML not applied to this log")
```

### Test Real-time Integration

Send a test log and check if ML predictions are applied:

```bash
curl -X POST http://localhost:5000/api/logs \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "event_type": "authentication_failure",
    "details": "Failed login attempt",
    "severity": "low"
  }'

# Check MongoDB - severity should be updated by ML
```

---

## 🎉 Success!

Your MongoDB logs are now:
- ✅ **Ranked by ML risk scores**
- ✅ **Automatically updated** with new predictions
- ✅ **Anomaly detection** active
- ✅ **Real-time integration** with Flask API

**All future logs will automatically get ML-based severity rankings!**

---

## 📚 Related Documentation

- **Integration Guide**: `ml/MONGODB_INTEGRATION_GUIDE.md`
- **ML Expert Guide**: `ml/ML_EXPERT_GUIDE.md`
- **Quick Start**: `ml/QUICK_START.md`

