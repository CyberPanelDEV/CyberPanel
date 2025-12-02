# MongoDB-ML Integration Guide

## ✅ Integration Complete!

Your ML models have been successfully integrated with MongoDB. All logs in the database now have:
- **ML-based severity rankings** (low, medium, high)
- **Risk scores** (0-100)
- **Anomaly detection** flags
- **ML prediction metadata**

---

## 📊 Integration Results

### Latest Run Summary:
- **Total logs processed**: 170
- **Logs updated**: 170 (100%)
- **Errors**: 0

### Severity Distribution (ML-Based):
- **Low**: 147 logs (86.5%)
- **Medium**: 2 logs (1.2%)
- **High**: 21 logs (12.4%)

### Anomalies Detected:
- **30 anomalies** flagged by ML models

---

## 🔍 What Was Updated in MongoDB

Each log document now contains:

```json
{
  "_id": "...",
  "username": "user1",
  "event_type": "login",
  "details": "...",
  "severity": "high",              // ← UPDATED based on ML risk score
  "timestamp": "...",
  
  // NEW ML Prediction Fields:
  "ml_risk_score": 85.7,           // Risk score 0-100
  "ml_risk_category": "high",      // low/medium/high
  "ml_is_anomaly": true,            // Anomaly flag
  "ml_anomaly_score": -0.65,       // Anomaly score (lower = more anomalous)
  "ml_anomaly_probability": 0.87,  // Probability of being anomaly (0-1)
  "ml_updated_at": "2025-11-26T..." // When ML prediction was made
}
```

---

## 🎯 Severity Ranking Logic

ML risk scores are mapped to severity levels:

| Risk Score | Severity | Description |
|------------|----------|-------------|
| 0-33 | **Low** | Normal activity, low risk |
| 34-66 | **Medium** | Suspicious activity, moderate risk |
| 67-100 | **High** | Critical threat, high risk |

---

## 🚀 Usage

### Process All Logs

```bash
python ml/integrate_with_mongodb.py
```

### Process Limited Number

```bash
# Process only last 1000 logs
python ml/integrate_with_mongodb.py --limit 1000
```

### Process Only New Logs

```bash
# Only process logs without existing ML predictions
python ml/integrate_with_mongodb.py --no-update-existing
```

### Process Specific Logs

```bash
# Process only high severity logs
python ml/integrate_with_mongodb.py --query '{"severity": "high"}'

# Process logs from specific device
python ml/integrate_with_mongodb.py --query '{"mtls_client_cn": "device1"}'
```

### Custom MongoDB Connection

```bash
python ml/integrate_with_mongodb.py \
    --mongo-uri mongodb://user:pass@host:27017/ \
    --db-name insider_threat_db
```

---

## 🔄 Automated Integration

### Option 1: Run Periodically (Cron/Scheduled Task)

```bash
# Run every hour to process new logs
# Add to crontab (Linux) or Task Scheduler (Windows)
0 * * * * cd /path/to/project && python ml/integrate_with_mongodb.py --no-update-existing
```

### Option 2: Integrate with Flask API (Real-time)

The Flask API can automatically apply ML predictions when new logs arrive. See integration in `server/app.py`.

---

## 📈 Querying ML-Enhanced Logs

### Find High-Risk Logs

```javascript
// MongoDB query
db.logs.find({
  "ml_risk_score": { $gte: 67 }
})
```

### Find Anomalies

```javascript
db.logs.find({
  "ml_is_anomaly": true
})
```

### Find High-Risk Anomalies

```javascript
db.logs.find({
  "ml_is_anomaly": true,
  "ml_risk_score": { $gte: 67 }
})
```

### Sort by Risk Score

```javascript
db.logs.find().sort({ "ml_risk_score": -1 }).limit(10)
```

---

## 🔧 Troubleshooting

### "Not connected to MongoDB"

**Solution**: Check MongoDB connection string and ensure MongoDB is running:
```bash
# Test connection
python -c "from pymongo import MongoClient; MongoClient('mongodb://localhost:27017/').admin.command('ping')"
```

### "No logs found"

**Solution**: Verify logs exist in database:
```bash
# Check log count
python -c "from pymongo import MongoClient; db = MongoClient('mongodb://localhost:27017/')['insider_threat_db']; print(db.logs.count_documents({}))"
```

### "Model not found"

**Solution**: Train models first:
```bash
python ml/train.py --data-source file --data-file ml/dataset/prepared_combined.csv
```

### "Slow processing"

**Solution**: Reduce batch size or process in smaller chunks:
```bash
python ml/integrate_with_mongodb.py --limit 1000 --batch-size 100
```

---

## 📊 Monitoring Integration

### Check Integration Status

```python
from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017/')
db = client['insider_threat_db']

# Count logs with ML predictions
total = db.logs.count_documents({})
with_ml = db.logs.count_documents({"ml_updated_at": {"$exists": True}})

print(f"Total logs: {total}")
print(f"With ML predictions: {with_ml} ({with_ml/total*100:.1f}%)")
```

### View Severity Distribution

```python
# Count by ML-determined severity
pipeline = [
    {"$group": {
        "_id": "$severity",
        "count": {"$sum": 1}
    }}
]

results = list(db.logs.aggregate(pipeline))
for r in results:
    print(f"{r['_id']}: {r['count']}")
```

---

## 🎯 Best Practices

1. **Run regularly**: Process new logs daily or hourly
2. **Monitor performance**: Track how many logs get updated
3. **Review high-risk logs**: Manually review logs with high ML risk scores
4. **Retrain models**: Update models periodically with new data
5. **Backup before bulk updates**: Always backup MongoDB before large updates

---

## 🔄 Next Steps

1. **Set up automated runs**: Schedule regular integration runs
2. **Integrate with API**: Add real-time ML predictions to Flask API
3. **Create dashboards**: Visualize ML predictions in frontend
4. **Alert on anomalies**: Set up alerts for high-risk anomalies
5. **Monitor model drift**: Track if model performance degrades over time

---

## 📝 Example Queries

### Get Top 10 Highest Risk Logs

```python
from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017/')
db = client['insider_threat_db']

top_risks = db.logs.find().sort("ml_risk_score", -1).limit(10)

for log in top_risks:
    print(f"Risk: {log.get('ml_risk_score', 0):.1f}, "
          f"Severity: {log.get('severity')}, "
          f"Event: {log.get('event_type')}")
```

### Get Anomalies by User

```python
pipeline = [
    {"$match": {"ml_is_anomaly": True}},
    {"$group": {
        "_id": "$username",
        "anomaly_count": {"$sum": 1},
        "avg_risk_score": {"$avg": "$ml_risk_score"}
    }},
    {"$sort": {"anomaly_count": -1}}
]

results = list(db.logs.aggregate(pipeline))
for r in results:
    print(f"User: {r['_id']}, Anomalies: {r['anomaly_count']}, "
          f"Avg Risk: {r['avg_risk_score']:.1f}")
```

---

**Your MongoDB logs are now ML-enhanced! 🎉**

