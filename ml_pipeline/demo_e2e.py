#!/usr/bin/env python3
"""
End-to-End Demo for Insider Threat ML Pipeline

This script demonstrates the complete workflow:
1. Generate synthetic training data
2. Load data to MongoDB
3. Train ML models
4. Start scoring server
5. Send test events and get predictions

Usage:
    python demo_e2e.py
"""

import os
import sys
import json
import time
import subprocess
from datetime import datetime, timedelta
import random
import string
import numpy as np
from pathlib import Path

# Ensure we're in the right directory
SCRIPT_DIR = Path(__file__).parent
os.chdir(SCRIPT_DIR)

# Create necessary directories
os.makedirs('data', exist_ok=True)
os.makedirs('models', exist_ok=True)
os.makedirs('logs', exist_ok=True)

print("=" * 80)
print("Insider Threat ML Pipeline - End-to-End Demo")
print("=" * 80)
print()

# ============================================================================
# Step 1: Generate Synthetic Training Data
# ============================================================================

print("[Step 1/6] Generating synthetic training data...")
print("-" * 80)

def generate_synthetic_events(n_events=1000, anomaly_rate=0.05):
    """Generate synthetic insider threat events"""

    events = []

    # Sample users
    users = [f"user_{i}" for i in range(1, 21)]  # 20 users
    devices = [f"laptop_{i}" for i in range(1, 11)]  # 10 devices

    event_types = [
        "login", "logout", "file_access", "file_write", "file_delete",
        "network_activity", "command_execution", "sudo_usage",
        "authentication", "privilege_escalation"
    ]

    severities = ["low", "medium", "high"]

    start_time = datetime.now() - timedelta(days=30)

    n_anomalous = int(n_events * anomaly_rate)
    n_normal = n_events - n_anomalous

    # Generate normal events
    for i in range(n_normal):
        user = random.choice(users)
        device = random.choice(devices)
        event_type = random.choice(event_types)

        # Normal events during business hours
        timestamp = start_time + timedelta(
            days=random.randint(0, 29),
            hours=random.randint(9, 17),
            minutes=random.randint(0, 59)
        )

        event = {
            "_id": f"event_{i}",
            "username": user,
            "event_type": event_type,
            "timestamp": timestamp.isoformat(),
            "severity": random.choice(["low", "low", "low", "medium"]),  # Mostly low
            "details": f"Normal {event_type} event",
            "device_name": device,
            "status": "allowed",
            "raw": {
                "process_id": random.randint(1000, 9999),
                "bytes_transferred": random.randint(0, 10000) if event_type == "network_activity" else 0
            },
            "label": 0  # Normal
        }

        events.append(event)

    # Generate anomalous events
    for i in range(n_anomalous):
        user = random.choice(users[:5])  # Anomalies from subset of users
        device = random.choice(devices)

        # Anomalous patterns
        anomaly_type = random.choice([
            "off_hours", "failed_auth", "privilege_escalation",
            "data_exfiltration", "suspicious_file_access"
        ])

        if anomaly_type == "off_hours":
            # Activity at 2am
            timestamp = start_time + timedelta(
                days=random.randint(0, 29),
                hours=random.randint(0, 5),
                minutes=random.randint(0, 59)
            )
            event_type = random.choice(["file_access", "network_activity"])
            severity = "high"
            details = f"Off-hours {event_type} at unusual time"

        elif anomaly_type == "failed_auth":
            timestamp = start_time + timedelta(
                days=random.randint(0, 29),
                hours=random.randint(9, 17),
                minutes=random.randint(0, 59)
            )
            event_type = "authentication"
            severity = "high"
            details = "Failed password attempt (multiple)"

        elif anomaly_type == "privilege_escalation":
            timestamp = start_time + timedelta(
                days=random.randint(0, 29),
                hours=random.randint(9, 17),
                minutes=random.randint(0, 59)
            )
            event_type = "privilege_escalation"
            severity = "high"
            details = "Unauthorized sudo attempt"

        elif anomaly_type == "data_exfiltration":
            timestamp = start_time + timedelta(
                days=random.randint(0, 29),
                hours=random.randint(9, 17),
                minutes=random.randint(0, 59)
            )
            event_type = "network_activity"
            severity = "high"
            details = "Large data transfer to external IP"

        else:  # suspicious_file_access
            timestamp = start_time + timedelta(
                days=random.randint(0, 29),
                hours=random.randint(9, 17),
                minutes=random.randint(0, 59)
            )
            event_type = "file_access"
            severity = "medium"
            details = "Access to sensitive file: /etc/shadow"

        event = {
            "_id": f"event_{n_normal + i}",
            "username": user,
            "event_type": event_type,
            "timestamp": timestamp.isoformat(),
            "severity": severity,
            "details": details,
            "device_name": device,
            "status": random.choice(["blocked", "allowed"]),
            "raw": {
                "process_id": random.randint(1000, 9999),
                "bytes_transferred": random.randint(100000, 10000000) if event_type == "network_activity" else 0
            },
            "label": 1  # Anomaly
        }

        events.append(event)

    # Shuffle
    random.shuffle(events)

    return events

# Generate data
print("Generating 1000 events (5% anomalous)...")
events = generate_synthetic_events(n_events=1000, anomaly_rate=0.05)

# Save to file
output_file = 'data/synthetic_events.json'
with open(output_file, 'w') as f:
    json.dump(events, f, indent=2)

print(f"✓ Generated {len(events)} events")
print(f"  - Normal: {sum(1 for e in events if e['label'] == 0)}")
print(f"  - Anomalous: {sum(1 for e in events if e['label'] == 1)}")
print(f"  - Saved to: {output_file}")
print()

# ============================================================================
# Step 2: Check MongoDB Connection
# ============================================================================

print("[Step 2/6] Checking MongoDB connection...")
print("-" * 80)

try:
    from pymongo import MongoClient

    client = MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=2000)
    client.server_info()  # Will throw exception if cannot connect

    db = client['insider_threat']

    print("✓ MongoDB connection successful")
    print(f"  - Database: insider_threat")
    print(f"  - Collections: {db.list_collection_names()}")

    # Load synthetic data
    print("\nLoading synthetic events to MongoDB...")

    # Clear existing events for demo
    db.events.delete_many({})

    # Insert events
    db.events.insert_many(events)

    print(f"✓ Loaded {len(events)} events to MongoDB")
    print()

except Exception as e:
    print(f"✗ MongoDB connection failed: {e}")
    print("\nPlease ensure MongoDB is running:")
    print("  docker-compose up -d mongo")
    sys.exit(1)

# ============================================================================
# Step 3: Simple Feature Engineering & Model Training
# ============================================================================

print("[Step 3/6] Training ML models (simplified demo)...")
print("-" * 80)

try:
    import pandas as pd
    import numpy as np
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import roc_auc_score, classification_report
    import joblib

    # Convert events to DataFrame
    df = pd.DataFrame(events)
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    print(f"Dataset: {len(df)} events")
    print(f"  - Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    print()

    # Simple feature engineering
    print("Engineering features...")

    features_list = []

    for idx, row in df.iterrows():
        # Time features
        hour = row['timestamp'].hour
        day_of_week = row['timestamp'].dayofweek

        # Event type encoding (simplified)
        event_type_map = {t: i for i, t in enumerate(df['event_type'].unique())}

        # Severity encoding
        severity_map = {'low': 0, 'medium': 1, 'high': 2}

        features = {
            'hour_of_day': hour,
            'day_of_week': day_of_week,
            'is_weekend': int(day_of_week >= 5),
            'event_type_encoded': event_type_map.get(row['event_type'], 0),
            'severity_encoded': severity_map.get(row['severity'], 0),
            'bytes_transferred': np.log1p(row['raw'].get('bytes_transferred', 0)),
            'label': row['label']
        }

        features_list.append(features)

    features_df = pd.DataFrame(features_list)

    print(f"✓ Engineered {len(features_df.columns) - 1} features")
    print(f"  Features: {[c for c in features_df.columns if c != 'label']}")
    print()

    # Split data (time-aware)
    train_size = int(len(features_df) * 0.7)
    val_size = int(len(features_df) * 0.15)

    train_df = features_df.iloc[:train_size]
    val_df = features_df.iloc[train_size:train_size + val_size]
    test_df = features_df.iloc[train_size + val_size:]

    print(f"Data split:")
    print(f"  - Train: {len(train_df)} ({len(train_df)/len(features_df)*100:.1f}%)")
    print(f"  - Val:   {len(val_df)} ({len(val_df)/len(features_df)*100:.1f}%)")
    print(f"  - Test:  {len(test_df)} ({len(test_df)/len(features_df)*100:.1f}%)")
    print()

    # Prepare features and labels
    feature_cols = [c for c in features_df.columns if c != 'label']

    X_train = train_df[feature_cols]
    X_test = test_df[feature_cols]
    y_test = test_df['label'].values

    # Normalize
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Train IsolationForest
    print("Training IsolationForest...")

    model = IsolationForest(
        n_estimators=100,
        contamination=0.05,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train_scaled)

    print("✓ Model trained")
    print()

    # Evaluate
    print("Evaluating on test set...")

    # Get anomaly scores
    test_scores = model.score_samples(X_test_scaled)

    # Convert to 0-1 range (higher = more anomalous)
    test_scores_normalized = 1 / (1 + np.exp(test_scores * 2))

    # Compute metrics
    if y_test.sum() > 0:  # If we have any positives
        roc_auc = roc_auc_score(y_test, test_scores_normalized)
        print(f"  ROC-AUC: {roc_auc:.4f}")

    # Predictions at threshold 0.5
    predictions = (test_scores_normalized > 0.5).astype(int)

    print("\nClassification Report:")
    print(classification_report(y_test, predictions, target_names=['Normal', 'Anomaly']))

    # Save model
    model_dir = Path('models/demo_model')
    model_dir.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, model_dir / 'isolation_forest.joblib')
    joblib.dump(scaler, model_dir / 'scaler.joblib')

    with open(model_dir / 'feature_names.json', 'w') as f:
        json.dump(feature_cols, f)

    print(f"\n✓ Model saved to {model_dir}/")
    print()

except ImportError as e:
    print(f"✗ Missing dependencies: {e}")
    print("\nPlease install required packages:")
    print("  pip install pandas numpy scikit-learn joblib")
    sys.exit(1)
except Exception as e:
    print(f"✗ Training failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ============================================================================
# Step 4: Create Simple Scoring Server
# ============================================================================

print("[Step 4/6] Creating scoring server...")
print("-" * 80)

scoring_server_code = '''#!/usr/bin/env python3
"""
Simple scoring server for demo
"""

from flask import Flask, request, jsonify
import joblib
import json
import numpy as np
from datetime import datetime
from pathlib import Path

app = Flask(__name__)

# Load model
MODEL_DIR = Path('models/demo_model')
model = joblib.load(MODEL_DIR / 'isolation_forest.joblib')
scaler = joblib.load(MODEL_DIR / 'scaler.joblib')

with open(MODEL_DIR / 'feature_names.json') as f:
    feature_names = json.load(f)

print(f"Model loaded from {MODEL_DIR}")
print(f"Features: {feature_names}")

def extract_features(event):
    """Extract features from event"""
    timestamp = datetime.fromisoformat(event['timestamp'].replace('Z', '+00:00'))

    hour = timestamp.hour
    day_of_week = timestamp.weekday()

    # Event type encoding (must match training)
    event_type_map = {
        'login': 0, 'logout': 1, 'file_access': 2, 'file_write': 3,
        'file_delete': 4, 'network_activity': 5, 'command_execution': 6,
        'sudo_usage': 7, 'authentication': 8, 'privilege_escalation': 9
    }

    severity_map = {'low': 0, 'medium': 1, 'high': 2}

    features = {
        'hour_of_day': hour,
        'day_of_week': day_of_week,
        'is_weekend': int(day_of_week >= 5),
        'event_type_encoded': event_type_map.get(event.get('event_type', 'login'), 0),
        'severity_encoded': severity_map.get(event.get('severity', 'low'), 0),
        'bytes_transferred': np.log1p(event.get('raw', {}).get('bytes_transferred', 0))
    }

    # Convert to array in correct order
    feature_array = np.array([[features[name] for name in feature_names]])

    return feature_array

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy", "model": "isolation_forest"})

@app.route('/score', methods=['POST'])
def score():
    try:
        event = request.json

        # Extract features
        features = extract_features(event)

        # Normalize
        features_scaled = scaler.transform(features)

        # Score
        anomaly_score = model.score_samples(features_scaled)[0]

        # Normalize to 0-1
        risk_score = float(1 / (1 + np.exp(anomaly_score * 2)))

        # Determine risk level
        if risk_score > 0.8:
            risk_level = "high"
            action = "investigate"
        elif risk_score > 0.5:
            risk_level = "medium"
            action = "monitor"
        else:
            risk_level = "low"
            action = "log"

        response = {
            "event_id": event.get('_id', 'unknown'),
            "risk_score": round(risk_score, 4),
            "risk_level": risk_level,
            "recommended_action": action,
            "model": "isolation_forest_demo",
            "timestamp": datetime.now().isoformat()
        }

        return jsonify(response)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=False)
'''

with open('scoring_server.py', 'w') as f:
    f.write(scoring_server_code)

print("✓ Created scoring_server.py")
print()

# ============================================================================
# Step 5: Start Scoring Server (in background)
# ============================================================================

print("[Step 5/6] Starting scoring server...")
print("-" * 80)

# Start server in background
print("Starting Flask server on port 5001...")

if sys.platform == 'win32':
    # Windows
    server_process = subprocess.Popen(
        ['python', 'scoring_server.py'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
    )
else:
    # Linux/Mac
    server_process = subprocess.Popen(
        ['python3', 'scoring_server.py'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True
    )

# Wait for server to start
time.sleep(3)

# Check if server is running
try:
    import requests
    response = requests.get('http://localhost:5001/health', timeout=2)
    if response.status_code == 200:
        print("✓ Scoring server started successfully")
        print(f"  - URL: http://localhost:5001")
        print(f"  - Health: {response.json()}")
        print()
    else:
        raise Exception(f"Server returned status {response.status_code}")
except Exception as e:
    print(f"✗ Server failed to start: {e}")
    server_process.kill()
    sys.exit(1)

# ============================================================================
# Step 6: Send Test Events
# ============================================================================

print("[Step 6/6] Sending test events to scoring server...")
print("-" * 80)

# Test events
test_events = [
    {
        "_id": "test_1",
        "username": "john.doe",
        "event_type": "login",
        "timestamp": datetime.now().isoformat(),
        "severity": "low",
        "details": "Normal login during business hours",
        "device_name": "laptop_1",
        "raw": {"bytes_transferred": 0}
    },
    {
        "_id": "test_2",
        "username": "jane.smith",
        "event_type": "file_access",
        "timestamp": datetime(2025, 1, 21, 2, 30, 0).isoformat(),  # 2:30 AM
        "severity": "high",
        "details": "Off-hours file access to sensitive data",
        "device_name": "laptop_2",
        "raw": {"bytes_transferred": 0}
    },
    {
        "_id": "test_3",
        "username": "bob.jones",
        "event_type": "network_activity",
        "timestamp": datetime.now().isoformat(),
        "severity": "high",
        "details": "Large data transfer",
        "device_name": "laptop_3",
        "raw": {"bytes_transferred": 10000000}  # 10 MB
    }
]

print(f"Sending {len(test_events)} test events...\n")

for i, event in enumerate(test_events, 1):
    try:
        response = requests.post(
            'http://localhost:5001/score',
            json=event,
            timeout=5
        )

        if response.status_code == 200:
            result = response.json()

            print(f"Event {i}: {event['details']}")
            print(f"  Risk Score: {result['risk_score']} ({result['risk_level']})")
            print(f"  Action: {result['recommended_action']}")
            print()
        else:
            print(f"✗ Event {i} failed: {response.status_code}")
            print(f"  Response: {response.text}")
            print()

    except Exception as e:
        print(f"✗ Event {i} error: {e}")
        print()

# ============================================================================
# Summary
# ============================================================================

print("=" * 80)
print("Demo Complete!")
print("=" * 80)
print()

print("Summary:")
print(f"  ✓ Generated {len(events)} synthetic events")
print(f"  ✓ Loaded events to MongoDB")
print(f"  ✓ Trained IsolationForest model")
print(f"  ✓ Started scoring server on port 5001")
print(f"  ✓ Scored {len(test_events)} test events")
print()

print("Next Steps:")
print("  1. View logs in MongoDB:")
print("     docker exec -it insider-threat-mongo mongosh insider_threat")
print("     db.events.find().limit(5)")
print()
print("  2. Query scoring server:")
print("     curl http://localhost:5001/health")
print("     curl -X POST http://localhost:5001/score -H 'Content-Type: application/json' -d @test_event.json")
print()
print("  3. Stop scoring server:")
print(f"     PID: {server_process.pid}")
if sys.platform == 'win32':
    print(f"     taskkill /F /PID {server_process.pid}")
else:
    print(f"     kill {server_process.pid}")
print()

print("Files created:")
print("  - data/synthetic_events.json")
print("  - models/demo_model/isolation_forest.joblib")
print("  - models/demo_model/scaler.joblib")
print("  - scoring_server.py")
print()

# Keep server running
print("Scoring server is running. Press Ctrl+C to stop...")

try:
    server_process.wait()
except KeyboardInterrupt:
    print("\n\nShutting down...")
    server_process.terminate()
    server_process.wait(timeout=5)
    print("Server stopped.")
