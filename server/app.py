#!/usr/bin/env python3
from flask import Flask, request, jsonify, session, redirect, url_for
from flask_cors import CORS
from pymongo import MongoClient, errors as pymongo_errors
from datetime import datetime, timezone
from bson import ObjectId
import os
import logging
import time
import hashlib
import secrets
import threading
import random
from typing import Any
from flask import render_template
from functools import wraps

# Import device registration module
import sys
import os
# Add scripts directory to path
scripts_dir = os.path.join(os.path.dirname(__file__), '..', 'scripts')
if scripts_dir not in sys.path:
    sys.path.insert(0, scripts_dir)
from device_registration import (
    generate_device_certificate,
    check_device_exists,
    delete_device_certificate,
    DeviceRegistrationError
)

# Import log summarizer utility
from log_summarizer import add_summary_to_logs, add_summary_to_log

# Import ML prediction (optional - fails gracefully if not available)
_ml_predictor = None
_ml_enabled = os.environ.get("ML_ENABLED", "true").lower() == "true"

def _init_ml_predictor():
    """Initialize ML predictor (lazy loading)"""
    global _ml_predictor
    if _ml_predictor is None and _ml_enabled:
        try:
            sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from ml.predict import ThreatPredictor
            models_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'ml', 'models')
            _ml_predictor = ThreatPredictor(models_dir=models_dir)
            log.info("ML predictor initialized successfully")
        except Exception as e:
            log.warning(f"Failed to initialize ML predictor: {e}. ML predictions disabled.")
            _ml_predictor = False  # Mark as failed to avoid retrying
    return _ml_predictor

def _apply_ml_predictions(doc: dict) -> dict:
    """
    Apply ML predictions to a log document and update severity
    
    Args:
        doc: Log document dictionary
        
    Returns:
        Updated document with ML predictions
    """
    if not _ml_enabled:
        return doc
    
    predictor = _init_ml_predictor()
    if not predictor or predictor is False:
        return doc
    
    try:
        # Convert document to format expected by ML predictor
        import pandas as pd
        
        # Create DataFrame with single row
        log_df = pd.DataFrame([{
            'timestamp': doc.get('timestamp', datetime.now(timezone.utc)),
            'username': doc.get('username', 'unknown'),
            'event_type': doc.get('event_type', 'system_event'),
            'details': doc.get('details', ''),
            'severity': doc.get('severity', 'low'),
            'mtls_client_cn': doc.get('mtls_client_cn', 'unknown_device')
        }])
        
        # Make predictions
        predictions_df = predictor.predict_batch(log_df)
        
        if not predictions_df.empty:
            row = predictions_df.iloc[0]
            
            # Get ML predictions
            risk_score = float(row.get('risk_score', 0))
            risk_category = str(row.get('risk_category', 'low'))
            is_anomaly = bool(row.get('is_anomaly', 0))
            anomaly_score = float(row.get('anomaly_score', 0))
            anomaly_probability = float(row.get('anomaly_probability', 0))
            
            # Update severity based on ML risk score
            # Risk score 0-33 = low, 34-66 = medium, 67-100 = high
            if risk_score <= 33:
                ml_severity = 'low'
            elif risk_score <= 66:
                ml_severity = 'medium'
            else:
                ml_severity = 'high'
            
            # Update document with ML predictions
            doc['severity'] = ml_severity  # Override with ML-determined severity
            doc['ml_risk_score'] = risk_score
            doc['ml_risk_category'] = risk_category
            doc['ml_is_anomaly'] = is_anomaly
            doc['ml_anomaly_score'] = anomaly_score
            doc['ml_anomaly_probability'] = anomaly_probability
            doc['ml_updated_at'] = datetime.now(timezone.utc)
            
            log.debug(f"ML predictions applied: risk_score={risk_score:.1f}, severity={ml_severity}, anomaly={is_anomaly}")
        
    except Exception as e:
        # Fail gracefully - don't break log insertion if ML fails
        log.warning(f"ML prediction failed (log will be inserted without ML data): {e}")
    
    return doc


# -------------------------
# Basic logging
# -------------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("insider-api")

# -------------------------
# App + CORS
# -------------------------
# Set template folder relative to server directory
template_dir = os.path.join(os.path.dirname(__file__), '..', 'templates')
static_dir = os.path.join(os.path.dirname(__file__), '..', 'static') if os.path.exists(os.path.join(os.path.dirname(__file__), '..', 'static')) else None

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
CORS(app)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(32))

# -------------------------
# Config (use env var in docker-compose)
# -------------------------
# Default uses a docker network hostname 'mongo' (override MONGO_URI in env for auth)
MONGO_URI = os.environ.get(
    "MONGO_URI",
    "mongodb://mongo:27017/insider_threat_db"  # change to include user:pass@ if you enabled auth
)

# Optional: control how many times to retry connecting to Mongo at startup
MONGO_CONNECT_RETRIES = int(os.environ.get("MONGO_CONNECT_RETRIES", "5"))
MONGO_RETRY_DELAY = float(os.environ.get("MONGO_RETRY_DELAY", "2.0"))  # seconds

# -------------------------
# Helper: recursive serializer to make BSON types JSON-serializable
# -------------------------
def serialize_value(v: Any) -> Any:
    if isinstance(v, ObjectId):
        return str(v)
    if isinstance(v, datetime):
        # ensure ISO string with timezone (UTC)
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc).isoformat()
        return v.isoformat()
    if isinstance(v, dict):
        return {k: serialize_value(val) for k, val in v.items()}
    if isinstance(v, list):
        return [serialize_value(x) for x in v]
    if isinstance(v, bytes):
        try:
            return v.decode("utf-8", errors="ignore")
        except Exception:
            return str(v)
    return v

def serialize_doc(doc: dict) -> dict:
    return serialize_value(doc)

# -------------------------
# Authentication helpers
# -------------------------
def hash_password(password: str) -> str:
    """Hash a password using SHA-256 with salt"""
    salt = secrets.token_hex(16)
    password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
    return f"{salt}:{password_hash}"

def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against its hash"""
    try:
        salt, password_hash = stored_hash.split(':')
        return hashlib.sha256((password + salt).encode()).hexdigest() == password_hash
    except ValueError:
        return False

def generate_session_token() -> str:
    """Generate a secure session token"""
    return secrets.token_urlsafe(32)

def require_auth(f):
    """Decorator to require authentication for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check for session token in Authorization header
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            user = db.users.find_one({"session_token": token})
            if user:
                session['user_id'] = str(user['_id'])
                session['username'] = user['username']
                return f(*args, **kwargs)
        
        # Check for session
        if 'user_id' not in session:
            return jsonify({"error": "Authentication required"}), 401
        
        return f(*args, **kwargs)
    return decorated_function

def require_admin(f):
    """Decorator to require admin role for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check for session token in Authorization header
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            user = db.users.find_one({"session_token": token})
            if user and user.get('role') == 'admin':
                session['user_id'] = str(user['_id'])
                session['username'] = user['username']
                return f(*args, **kwargs)
            elif user and user.get('role') != 'admin':
                return jsonify({"error": "Admin access required"}), 403
            else:
                return jsonify({"error": "Invalid authentication token"}), 401

        # Check for session and admin role
        if 'user_id' not in session:
            return jsonify({"error": "Authentication required"}), 401

        user = db.users.find_one({"_id": ObjectId(session['user_id'])})
        if not user or user.get('role') != 'admin':
            return jsonify({"error": "Admin access required"}), 403

        return f(*args, **kwargs)
    return decorated_function

# -------------------------
# Mongo client with retry at startup
# -------------------------
def connect_mongo(uri: str) -> MongoClient:
    attempt = 0
    last_exc = None
    while attempt < MONGO_CONNECT_RETRIES:
        try:
            client = MongoClient(uri, serverSelectionTimeoutMS=5000)
            # quick ping to validate credentials/connectivity
            client.admin.command("ping")
            log.info("Connected to MongoDB")
            return client
        except Exception as e:
            log.warning("MongoDB connection attempt %d failed: %s", attempt + 1, e)
            last_exc = e
            attempt += 1
            time.sleep(MONGO_RETRY_DELAY)
    # raise final exception if we couldn't connect
    raise last_exc or RuntimeError("Failed to connect to MongoDB")

try:
    client = connect_mongo(MONGO_URI)
    db = client.get_database(os.environ.get("MONGO_DB", "insider_threat_db"))
except Exception as e:
    # If app starts without DB we still want endpoints to give clear error
    log.error("Cannot connect to MongoDB at startup: %s", e)
    log.info("Running in mock mode - providing sample data for testing")
    client = None
    db = None

# -------------------------
# Mock Data for Testing (when MongoDB is not available)
# -------------------------
def get_mock_logs():
    """Return mock log data for testing"""
    return [
        {
            "_id": "mock_log_1",
            "user": "john.doe@company.com",
            "activity": "File Upload",
            "resource": "confidential_report.pdf",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "severity": "high",
            "status": "blocked",
            "device_name": "Workstation-001",
            "ip_address": "192.168.1.100"
        },
        {
            "_id": "mock_log_2",
            "user": "sarah.wilson@company.com",
            "activity": "USB Copy",
            "resource": "project_backup.zip",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "severity": "medium",
            "status": "allowed",
            "device_name": "Laptop-Admin-02",
            "ip_address": "192.168.1.150"
        },
        {
            "_id": "mock_log_3",
            "user": "mike.chen@company.com",
            "activity": "Application Launch",
            "resource": "bittorrent.exe",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "severity": "high",
            "status": "blocked",
            "device_name": "Workstation-Dev-03",
            "ip_address": "192.168.1.120"
        }
    ]

def get_mock_devices():
    """Return mock device data for testing"""
    return [
        {
            "_id": "mock_device_1",
            "name": "Workstation-001",
            "ip": "192.168.1.100",
            "os": "Windows 11",
            "description": "Primary development workstation",
            "last_seen": datetime.now(timezone.utc).isoformat(),
            "status": "online",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "mock_device_2",
            "name": "Server-Web-01",
            "ip": "192.168.1.200",
            "os": "Ubuntu 22.04 LTS",
            "description": "Web server for production",
            "last_seen": datetime.now(timezone.utc).isoformat(),
            "status": "online",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "mock_device_3",
            "name": "Laptop-Admin-02",
            "ip": "192.168.1.150",
            "os": "macOS Ventura",
            "description": "Administrator laptop",
            "last_seen": datetime.now(timezone.utc).isoformat(),
            "status": "offline",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]

def get_mock_dashboard_stats():
    """Return mock dashboard statistics"""
    return {
        "totalAlerts": 156,
        "activeUsers": 89,
        "securityScore": 78,
        "systemUptime": 99.9,
        "threatsBlocked": 42,
        "eventsProcessed": 1234
    }

# -------------------------
# Health endpoint
# -------------------------
@app.route("/health", methods=["GET"])
def health():
    status = {"api": "ok"}
    if client is None:
        status["mongo"] = "disconnected"
        return jsonify(status), 503
    try:
        client.admin.command("ping")
        status["mongo"] = "ok"
        return jsonify(status), 200
    except Exception as e:
        status["mongo"] = "error"
        status["error"] = str(e)
        return jsonify(status), 503

# -------------------------
# Routes
# -------------------------
@app.route("/")
def home():
    return jsonify({"status": "Insider Threat & GRC API running"}), 200

@app.route("/logs")
def logs_dashboard():
    """Serve the logs dashboard HTML page"""
    return render_template("logs.html")

@app.route("/")
def index():
    """Redirect to login or dashboard based on authentication"""
    if 'user_id' in session:
        return redirect(url_for('analytics_dashboard'))
    return redirect(url_for('login_page'))

@app.route("/login")
def login_page():
    """Serve the login page"""
    return render_template("login.html")

@app.route("/admin")
@require_auth
def admin_portal():
    """Serve the admin portal page"""
    # Check if user is admin
    user = db.users.find_one({"_id": ObjectId(session['user_id'])})
    if not user or user.get('role') != 'admin':
        return jsonify({"error": "Admin access required"}), 403
    return render_template("admin.html")

@app.route("/dashboard")
@require_auth
def analytics_dashboard():
    """Serve the analytics dashboard HTML page"""
    return render_template("dashboard.html")

@app.route("/api/logs", methods=["POST"])
def receive_logs():
    if db is None:
        return jsonify({"error": "database unavailable"}), 503

    if not request.is_json:
        return jsonify({"error": "expected application/json"}), 400

    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"error": "invalid or empty JSON payload"}), 400

    # Extract client certificate information from Nginx headers
    client_cert_dn = request.headers.get('X-SSL-Client-S-DN', 'Unknown')
    client_verify = request.headers.get('X-SSL-Client-Verify', 'NONE')
    
    # Parse CN from certificate DN
    client_cn = "Unknown"
    if client_cert_dn != 'Unknown':
        try:
            # Extract CN from DN string like "CN=example-device-001,C=US,ST=CA,..."
            cn_part = [part.strip() for part in client_cert_dn.split(',') if part.strip().startswith('CN=')]
            if cn_part:
                client_cn = cn_part[0].split('=')[1]
        except Exception as e:
            log.warning("Failed to parse client CN from DN: %s", e)
            client_cn = "ParseError"

    # Log mTLS authentication details
    log.info("mTLS Authentication - Client CN: %s, Verify: %s, DN: %s", 
             client_cn, client_verify, client_cert_dn)

    # simple validation - require at least event_type or details
    username = payload.get("username", "unknown")
    event_type = payload.get("event_type", "system_event")
    details = payload.get("details", "")

    # Determine severity from payload or infer from event_type/details
    severity = payload.get("severity", "low")
    if not severity:
        # Infer severity based on keywords in event_type or details
        combined_text = f"{event_type} {details}".lower()
        if any(keyword in combined_text for keyword in ['blocked', 'denied', 'failed', 'critical', 'unauthorized', 'breach']):
            severity = "high"
        elif any(keyword in combined_text for keyword in ['warning', 'suspicious', 'unusual', 'attempted']):
            severity = "medium"
        else:
            severity = "low"

    # build doc with timezone-aware timestamp and mTLS info
    doc = {
        "username": username,
        "event_type": event_type,
        "details": details,
        "severity": severity,
        "agent": payload.get("agent", None),
        "raw": payload.get("raw", None),
        "timestamp": datetime.now(timezone.utc),
        "mtls_client_cn": client_cn,
        "mtls_client_dn": client_cert_dn,
        "mtls_verify_status": client_verify
    }

    # Apply ML predictions to update severity and add ML metadata
    doc = _apply_ml_predictions(doc)

    try:
        result = db.logs.insert_one(doc)
        inserted = db.logs.find_one({"_id": result.inserted_id})
        inserted = serialize_doc(inserted)

        # Add human-readable summary
        try:
            inserted = add_summary_to_log(inserted)
        except Exception as e:
            log.warning(f"Failed to add summary to log: {e}")

        # Log successful log insertion with mTLS context
        log.info("Log inserted successfully - ID: %s, Client: %s, Event: %s",
                 str(result.inserted_id), client_cn, event_type)

        return jsonify({"status": "ok", "doc": inserted}), 201
    except pymongo_errors.OperationFailure as e:
        log.exception("Mongo operation failed (auth/connect): %s", e)
        return jsonify({"error": "database operation failed", "detail": str(e)}), 500
    except Exception as e:
        log.exception("Unexpected error while inserting log: %s", e)
        return jsonify({"error": "unexpected error", "detail": str(e)}), 500

@app.route("/api/alerts", methods=["POST"])
def receive_alerts():
    """
    Receive high-severity alerts from agents (Agent v2.0 feature)
    Similar to /api/logs but specifically for urgent security alerts
    """
    if db is None:
        return jsonify({"error": "database unavailable"}), 503

    if not request.is_json:
        return jsonify({"error": "expected application/json"}), 400

    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"error": "invalid or empty JSON payload"}), 400

    # Extract client certificate information from Nginx headers
    client_cert_dn = request.headers.get('X-SSL-Client-S-DN', 'Unknown')
    client_verify = request.headers.get('X-SSL-Client-Verify', 'NONE')

    # Parse CN from certificate DN
    client_cn = "Unknown"
    if client_cert_dn != 'Unknown':
        try:
            cn_part = [part.strip() for part in client_cert_dn.split(',') if part.strip().startswith('CN=')]
            if cn_part:
                client_cn = cn_part[0].split('=')[1]
        except Exception as e:
            log.warning("Failed to parse client CN from DN: %s", e)
            client_cn = "ParseError"

    # Log mTLS authentication details
    log.info("ALERT - mTLS Authentication - Client CN: %s, Verify: %s",
             client_cn, client_verify)

    # Extract alert details
    username = payload.get("username", "unknown")
    event_type = payload.get("event_type", "security_alert")
    details = payload.get("details", "")
    severity = payload.get("severity", "high")  # Alerts default to high severity

    # Build alert document
    doc = {
        "username": username,
        "event_type": event_type,
        "details": details,
        "severity": severity,
        "agent": payload.get("agent", None),
        "raw": payload.get("raw", None),
        "timestamp": datetime.now(timezone.utc),
        "mtls_client_cn": client_cn,
        "mtls_client_dn": client_cert_dn,
        "mtls_verify_status": client_verify,
        "alert": True  # Flag to distinguish alerts from regular logs
    }

    # Apply ML predictions to update severity and add ML metadata
    doc = _apply_ml_predictions(doc)

    try:
        # Insert into logs collection (can be filtered by alert:true)
        result = db.logs.insert_one(doc)
        inserted = db.logs.find_one({"_id": result.inserted_id})
        inserted = serialize_doc(inserted)

        # Add human-readable summary
        try:
            inserted = add_summary_to_log(inserted)
        except Exception as e:
            log.warning(f"Failed to add summary to alert: {e}")

        # Log successful alert insertion
        log.warning("SECURITY ALERT - ID: %s, Client: %s, Event: %s, Severity: %s",
                    str(result.inserted_id), client_cn, event_type, severity)

        return jsonify({"status": "ok", "doc": inserted}), 201
    except pymongo_errors.OperationFailure as e:
        log.exception("Mongo operation failed for alert: %s", e)
        return jsonify({"error": "database operation failed", "detail": str(e)}), 500
    except Exception as e:
        log.exception("Unexpected error while inserting alert: %s", e)
        return jsonify({"error": "unexpected error", "detail": str(e)}), 500

@app.route("/api/compliance", methods=["POST"])
def receive_compliance():
    if db is None:
        return jsonify({"error": "database unavailable"}), 503
    if not request.is_json:
        return jsonify({"error": "expected application/json"}), 400

    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"error": "invalid or empty JSON payload"}), 400

    # Extract client certificate information from Nginx headers
    client_cert_dn = request.headers.get('X-SSL-Client-S-DN', 'Unknown')
    client_verify = request.headers.get('X-SSL-Client-Verify', 'NONE')
    
    # Parse CN from certificate DN
    client_cn = "Unknown"
    if client_cert_dn != 'Unknown':
        try:
            cn_part = [part.strip() for part in client_cert_dn.split(',') if part.strip().startswith('CN=')]
            if cn_part:
                client_cn = cn_part[0].split('=')[1]
        except Exception as e:
            log.warning("Failed to parse client CN from DN: %s", e)
            client_cn = "ParseError"

    # Log mTLS authentication details for compliance
    log.info("mTLS Compliance Upload - Client CN: %s, Verify: %s, Hostname: %s", 
             client_cn, client_verify, payload.get("hostname", "Unknown"))

    doc = {
        "hostname": payload.get("hostname"),
        "firewall": payload.get("firewall"),
        "antivirus": payload.get("antivirus"),
        "encryption": payload.get("encryption"),
        "patch_age_days": payload.get("patch_age_days"),
        "timestamp": datetime.now(timezone.utc),
        "mtls_client_cn": client_cn,
        "mtls_client_dn": client_cert_dn,
        "mtls_verify_status": client_verify
    }

    try:
        result = db.compliance.insert_one(doc)
        inserted = serialize_doc(db.compliance.find_one({"_id": result.inserted_id}))
        
        # Log successful compliance insertion with mTLS context
        log.info("Compliance data inserted successfully - ID: %s, Client: %s, Hostname: %s", 
                 str(result.inserted_id), client_cn, payload.get("hostname", "Unknown"))
        
        return jsonify({"status": "ok", "doc": inserted}), 201
    except Exception as e:
        log.exception("Error inserting compliance: %s", e)
        return jsonify({"error": "database error", "detail": str(e)}), 500

@app.route("/api/logs", methods=["GET"])
def get_logs():
    if db is None:
        # Return mock data when database is not available
        logs = get_mock_logs()

        # Apply filters to mock data
        device_filter = request.args.get("device", "")
        severity_filter = request.args.get("severity", "")

        if device_filter:
            logs = [log for log in logs if log.get("device_name") == device_filter]
        if severity_filter:
            logs = [log for log in logs if log.get("severity") == severity_filter]

        return jsonify({"logs": logs, "total": len(logs)}), 200

    try:
        # Get query parameters
        search = request.args.get("search", "")
        category = request.args.get("category", "")
        severity_filter = request.args.get("severity", "")
        device = request.args.get("device", "")
        page = int(request.args.get("page", 1))
        limit = int(request.args.get("limit", 20))

        # Build filter (don't filter by severity in query since old logs don't have it)
        filter_dict = {}
        if search:
            # Search in username, event_type, details, and mtls_client_cn
            filter_dict["$or"] = [
                {"username": {"$regex": search, "$options": "i"}},
                {"event_type": {"$regex": search, "$options": "i"}},
                {"details": {"$regex": search, "$options": "i"}},
                {"mtls_client_cn": {"$regex": search, "$options": "i"}}
            ]
        if category:
            filter_dict["category"] = category
        if device:
            # Filter by device name using mtls_client_cn
            filter_dict["mtls_client_cn"] = device

        # Get all logs matching basic filters (we'll filter by severity after transformation)
        # For now, get more than needed if severity filter is applied
        if severity_filter:
            # Get more logs to account for filtering after transformation
            fetch_limit = limit * 5
            fetch_skip = 0
        else:
            fetch_limit = limit
            fetch_skip = (page - 1) * limit

        # Get logs with pagination
        items = list(db.logs.find(filter_dict).sort("timestamp", -1).skip(fetch_skip).limit(fetch_limit))

        # Transform logs to include device field and user-friendly fields
        transformed_items = []
        for item in items:
            doc = serialize_doc(item)
            # Add device field from mtls_client_cn for frontend compatibility
            doc['device'] = doc.get('mtls_client_cn', 'Unknown')
            doc['device_name'] = doc.get('mtls_client_cn', 'Unknown')
            # Ensure user field exists (use username if available)
            if 'user' not in doc and 'username' in doc:
                doc['user'] = doc['username']
            # Ensure activity field exists (use event_type if available)
            if 'activity' not in doc and 'event_type' in doc:
                doc['activity'] = doc['event_type']
            # Ensure resource field exists
            if 'resource' not in doc:
                doc['resource'] = doc.get('details', 'Unknown')
            # Ensure severity field exists (infer if missing)
            if 'severity' not in doc:
                event_text = f"{doc.get('event_type', '')} {doc.get('details', '')}".lower()
                if any(keyword in event_text for keyword in ['blocked', 'denied', 'failed', 'critical', 'unauthorized', 'breach']):
                    doc['severity'] = 'high'
                elif any(keyword in event_text for keyword in ['warning', 'suspicious', 'unusual', 'attempted']):
                    doc['severity'] = 'medium'
                else:
                    doc['severity'] = 'low'
            # Ensure status field exists (infer from severity or event type)
            if 'status' not in doc:
                event_text = f"{doc.get('event_type', '')} {doc.get('details', '')}".lower()
                if any(keyword in event_text for keyword in ['blocked', 'denied']):
                    doc['status'] = 'blocked'
                elif any(keyword in event_text for keyword in ['allowed', 'success', 'approved']):
                    doc['status'] = 'allowed'
                else:
                    doc['status'] = 'pending'
            transformed_items.append(doc)

        # Add human-readable summaries to all logs
        try:
            transformed_items = add_summary_to_logs(transformed_items)
        except Exception as e:
            log.warning(f"Failed to add summaries to some logs: {e}")

        # Apply severity filter after transformation (since old logs don't have severity field)
        if severity_filter:
            # Filter by severity
            filtered_items = [log for log in transformed_items if log.get('severity') == severity_filter]
            # Get total count of filtered items (would need to fetch all for accurate count, but approximate for now)
            total = len(filtered_items)
            # Paginate after filtering
            skip = (page - 1) * limit
            paginated_items = filtered_items[skip:skip + limit]

            return jsonify({
                "total": total,
                "page": page,
                "limit": limit,
                "logs": paginated_items
            }), 200
        else:
            # Get total count for non-severity filters
            total = db.logs.count_documents(filter_dict)

            return jsonify({
                "total": total,
                "page": page,
                "limit": limit,
                "logs": transformed_items
            }), 200
    except Exception as e:
        log.exception("Error fetching logs: %s", e)
        return jsonify({"error": "database error", "detail": str(e)}), 500

@app.route("/api/compliance", methods=["GET"])
def get_compliance():
    if db is None:
        return jsonify({"error": "database unavailable"}), 503
    try:
        items = list(db.compliance.find().sort("timestamp", -1).limit(100))
        items = [serialize_doc(i) for i in items]
        return jsonify(items), 200
    except Exception as e:
        log.exception("Error fetching compliance data: %s", e)
        return jsonify({"error": "database error", "detail": str(e)}), 500

@app.route("/api/notifications", methods=["GET"])
def get_notifications():
    """Get notifications for the current user"""
    if db is None:
        return jsonify({"error": "database unavailable"}), 503
    
    # For now, return mock notifications
    # In a real app, you'd get the user ID from the session/token
    notifications = [
        {
            "id": "1",
            "title": "High Severity Alert",
            "message": "Unauthorized file access detected",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "read": False,
            "type": "security"
        },
        {
            "id": "2", 
            "title": "System Update",
            "message": "Security policies have been updated",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "read": True,
            "type": "system"
        }
    ]
    
    return jsonify(notifications), 200

@app.route("/api/notifications/<notification_id>/read", methods=["POST"])
def mark_notification_read(notification_id):
    """Mark a notification as read"""
    # In a real app, you'd update the database
    return jsonify({"status": "success"}), 200

# -------------------------
# Authentication API routes
# -------------------------
@app.route("/api/auth/login", methods=["POST"])
def api_login():
    """API endpoint for user login"""
    if db is None:
        # Mock authentication when database is not available
        if not request.is_json:
            return jsonify({"error": "expected application/json"}), 400
        
        data = request.get_json()
        username = data.get("username", "").strip()
        password = data.get("password", "")
        
        if not username or not password:
            return jsonify({"error": "username and password are required"}), 400
        
        # Mock authentication - accept any username/password combination
        session_token = generate_session_token()
        
        # Set session
        session['user_id'] = "mock_user_id"
        session['username'] = username
        
        return jsonify({
            "message": "Mock login successful",
            "session_id": session_token,
            "user": {
                "username": username,
                "role": "admin"  # Set as admin to access all features
            }
        }), 200
    
    if not request.is_json:
        return jsonify({"error": "expected application/json"}), 400
    
    data = request.get_json()
    username = data.get("username", "").strip()
    password = data.get("password", "")
    
    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400
    
    try:
        # Find user in database
        user = db.users.find_one({"username": username})
        if not user:
            return jsonify({"error": "Invalid username or password"}), 401
        
        # Verify password
        if not verify_password(password, user["password_hash"]):
            return jsonify({"error": "Invalid username or password"}), 401
        
        # Generate session token
        session_token = generate_session_token()
        
        # Update user with session token
        db.users.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "session_token": session_token,
                    "last_login": datetime.now(timezone.utc)
                }
            }
        )
        
        # Set session
        session['user_id'] = str(user['_id'])
        session['username'] = user['username']
        
        return jsonify({
            "message": "Login successful",
            "session_id": session_token,
            "user": {
                "username": user['username'],
                "role": user.get('role', 'user')
            }
        }), 200
        
    except Exception as e:
        log.exception("Login error: %s", e)
        return jsonify({"error": "internal server error"}), 500

@app.route("/api/auth/logout", methods=["POST"])
@require_auth
def api_logout():
    """API endpoint for user logout"""
    if db is None:
        return jsonify({"error": "database unavailable"}), 503
    
    try:
        # Remove session token from database
        if 'user_id' in session:
            db.users.update_one(
                {"_id": ObjectId(session['user_id'])},
                {"$unset": {"session_token": ""}}
            )
        
        # Clear session
        session.clear()
        
        return jsonify({"message": "Logout successful"}), 200
        
    except Exception as e:
        log.exception("Logout error: %s", e)
        return jsonify({"error": "internal server error"}), 500

@app.route("/api/auth/verify", methods=["GET"])
def api_verify_session():
    """API endpoint to verify session token"""
    if db is None:
        # Mock verification when database is not available
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({"error": "Authorization header required"}), 401
        
        # Accept any token in mock mode
        return jsonify({
            "valid": True,
            "user": {
                "username": "mock_user",
                "role": "admin"
            }
        }), 200
    
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({"error": "Authorization header required"}), 401
    
    token = auth_header.split(' ')[1]
    
    try:
        user = db.users.find_one({"session_token": token})
        if not user:
            return jsonify({"error": "Invalid session"}), 401
        
        return jsonify({
            "valid": True,
            "user": {
                "username": user['username'],
                "role": user.get('role', 'user')
            }
        }), 200
        
    except Exception as e:
        log.exception("Session verification error: %s", e)
        return jsonify({"error": "internal server error"}), 500

@app.route("/api/auth/register", methods=["POST"])
def api_register():
    """API endpoint for user registration"""
    if db is None:
        return jsonify({"error": "database unavailable"}), 503
    
    if not request.is_json:
        return jsonify({"error": "expected application/json"}), 400
    
    data = request.get_json()
    username = data.get("username", "").strip()
    password = data.get("password", "")
    role = data.get("role", "user")
    
    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400
    
    if len(password) < 6:
        return jsonify({"error": "password must be at least 6 characters"}), 400
    
    try:
        # Check if user already exists
        existing_user = db.users.find_one({"username": username})
        if existing_user:
            return jsonify({"error": "username already exists"}), 409
        
        # Create new user
        user_doc = {
            "username": username,
            "password_hash": hash_password(password),
            "role": role,
            "created_at": datetime.now(timezone.utc),
            "last_login": None,
            "session_token": None
        }
        
        result = db.users.insert_one(user_doc)
        
        return jsonify({
            "message": "User created successfully",
            "user_id": str(result.inserted_id)
        }), 201
        
    except Exception as e:
        log.exception("Registration error: %s", e)
        return jsonify({"error": "internal server error"}), 500

# -------------------------
# User API routes
# -------------------------
@app.route("/api/users", methods=["GET"])
@require_auth
def get_users():
    """Get all users (authenticated users only)"""
    if db is None:
        return jsonify({"error": "database unavailable"}), 503
    
    try:
        users = list(db.users.find({}, {"password_hash": 0, "session_token": 0}))
        users = [serialize_doc(user) for user in users]
        return jsonify(users), 200
    except Exception as e:
        log.exception("Error fetching users: %s", e)
        return jsonify({"error": "database error", "detail": str(e)}), 500

# -------------------------
# Admin API routes
# -------------------------
@app.route("/api/admin/users", methods=["GET"])
@require_admin
def get_all_users():
    """Get all users (admin only)"""
    if db is None:
        return jsonify({"error": "database unavailable"}), 503
    
    try:
        users = list(db.users.find({}, {"password_hash": 0, "session_token": 0}))
        users = [serialize_doc(user) for user in users]
        return jsonify(users), 200
    except Exception as e:
        log.exception("Error fetching users: %s", e)
        return jsonify({"error": "database error", "detail": str(e)}), 500

@app.route("/api/admin/users", methods=["POST"])
@require_admin
def create_user():
    """Create a new user (admin only)"""
    if db is None:
        return jsonify({"error": "database unavailable"}), 503
    
    if not request.is_json:
        return jsonify({"error": "expected application/json"}), 400
    
    data = request.get_json()
    username = data.get("username", "").strip()
    password = data.get("password", "")
    role = data.get("role", "user")
    
    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400
    
    if len(password) < 6:
        return jsonify({"error": "password must be at least 6 characters"}), 400
    
    if role not in ["user", "admin"]:
        return jsonify({"error": "invalid role"}), 400
    
    try:
        # Check if user already exists
        existing_user = db.users.find_one({"username": username})
        if existing_user:
            return jsonify({"error": "username already exists"}), 409
        
        # Create new user
        user_doc = {
            "username": username,
            "password_hash": hash_password(password),
            "role": role,
            "created_at": datetime.now(timezone.utc),
            "last_login": None,
            "session_token": None
        }
        
        result = db.users.insert_one(user_doc)
        
        return jsonify({
            "message": "User created successfully",
            "user_id": str(result.inserted_id)
        }), 201
        
    except Exception as e:
        log.exception("Error creating user: %s", e)
        return jsonify({"error": "internal server error"}), 500

@app.route("/api/admin/users/<user_id>", methods=["DELETE"])
@require_admin
def delete_user(user_id):
    """Delete a user (admin only)"""
    if db is None:
        return jsonify({"error": "database unavailable"}), 503
    
    try:
        # Check if user exists
        user = db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            return jsonify({"error": "user not found"}), 404
        
        # Prevent admin from deleting themselves
        if str(user['_id']) == session.get('user_id'):
            return jsonify({"error": "cannot delete your own account"}), 400
        
        # Delete user
        db.users.delete_one({"_id": ObjectId(user_id)})
        
        return jsonify({"message": "User deleted successfully"}), 200
        
    except Exception as e:
        log.exception("Error deleting user: %s", e)
        return jsonify({"error": "internal server error"}), 500

@app.route("/api/admin/users/<user_id>/password", methods=["PUT"])
@require_admin
def reset_user_password(user_id):
    """Reset user password (admin only)"""
    if db is None:
        return jsonify({"error": "database unavailable"}), 503
    
    if not request.is_json:
        return jsonify({"error": "expected application/json"}), 400
    
    data = request.get_json()
    new_password = data.get("password", "")
    
    if not new_password:
        return jsonify({"error": "password is required"}), 400
    
    if len(new_password) < 6:
        return jsonify({"error": "password must be at least 6 characters"}), 400
    
    try:
        # Check if user exists
        user = db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            return jsonify({"error": "user not found"}), 404
        
        # Update password
        db.users.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "password_hash": hash_password(new_password),
                    "session_token": None  # Invalidate existing sessions
                }
            }
        )
        
        return jsonify({"message": "Password reset successfully"}), 200
        
    except Exception as e:
        log.exception("Error resetting password: %s", e)
        return jsonify({"error": "internal server error"}), 500

# -------------------------
# Device Management API Routes
# -------------------------

@app.route("/api/devices/list", methods=["GET"])
@require_admin
def get_devices():
    """Get all registered devices from both database and filesystem"""
    try:
        # Get devices from filesystem (certs/clients/)
        from device_registration import list_registered_devices
        filesystem_devices = list_registered_devices()

        # Create a dictionary to track all devices (key = device name)
        all_devices = {}

        # First, add filesystem devices
        for fs_device in filesystem_devices:
            device_name = fs_device['name']
            cert_path = fs_device['cert_path']

            # Get certificate creation time and extract info
            cert_created = None
            cert_info = None
            if fs_device['has_certificate']:
                try:
                    cert_created = datetime.fromtimestamp(os.path.getmtime(cert_path))
                    # Try to extract certificate details
                    from cryptography import x509
                    from cryptography.hazmat.primitives import serialization
                    with open(cert_path, 'rb') as f:
                        cert = x509.load_pem_x509_certificate(f.read())
                        cert_info = {
                            'serial_number': str(cert.serial_number),
                            'valid_until': cert.not_valid_after.isoformat(),
                            'common_name': cert.subject.get_attributes_for_oid(x509.oid.NameOID.COMMON_NAME)[0].value
                        }
                except Exception as e:
                    log.warning(f"Could not read certificate for {device_name}: {e}")

            all_devices[device_name] = {
                "_id": f"fs-{device_name}",  # Filesystem-based ID
                "name": device_name,
                "ip": "Unknown",  # Will be updated from DB if available
                "os": "Unknown",  # Will be updated from DB if available
                "description": f"Registered via certificate (found in filesystem)",
                "last_seen": cert_created.isoformat() if cert_created else datetime.now(timezone.utc).isoformat(),
                "status": "offline",
                "created_at": cert_created.isoformat() if cert_created else datetime.now(timezone.utc).isoformat(),
                "source": "filesystem",
                "has_certificate": True,
                "certificate_info": cert_info
            }

        # Then, merge with database devices (database takes precedence for metadata)
        if db is not None:
            try:
                db_devices = list(db.devices.find())

                for device in db_devices:
                    device_name = device.get("name", "Unknown")

                    # Check if device is online
                    last_seen = device.get('last_seen', datetime.now(timezone.utc))
                    if isinstance(last_seen, str):
                        last_seen = datetime.fromisoformat(last_seen.replace('Z', '+00:00'))
                    elif last_seen.tzinfo is None:
                        last_seen = last_seen.replace(tzinfo=timezone.utc)

                    time_diff = (datetime.now(timezone.utc) - last_seen).total_seconds()
                    is_online = time_diff < 300  # 5 minutes threshold

                    # Check if device has certificate
                    has_cert = check_device_exists(device_name)

                    serialized_device = {
                        "_id": str(device["_id"]),
                        "name": device_name,
                        "ip": device.get("ip", "Unknown"),
                        "os": device.get("os", "Unknown"),
                        "description": device.get("description", ""),
                        "last_seen": last_seen.isoformat(),
                        "status": "online" if is_online else "offline",
                        "created_at": device.get("created_at", datetime.now(timezone.utc)).isoformat(),
                        "source": "database",
                        "has_certificate": has_cert
                    }

                    # If device exists in filesystem, merge the data (DB metadata takes priority)
                    if device_name in all_devices:
                        # Update with database info but keep certificate info
                        all_devices[device_name].update(serialized_device)
                        all_devices[device_name]['source'] = "both"  # Exists in both
                    else:
                        # New device from database
                        all_devices[device_name] = serialized_device

            except Exception as e:
                log.warning(f"Could not fetch database devices: {e}")

        # Convert dictionary to list
        serialized_devices = list(all_devices.values())

        # Sort by created_at (newest first)
        serialized_devices.sort(key=lambda x: x.get('created_at', ''), reverse=True)

        return jsonify({"devices": serialized_devices}), 200

    except Exception as e:
        log.exception("Error fetching devices: %s", e)
        return jsonify({"error": "error fetching devices", "detail": str(e)}), 500

@app.route("/api/devices/register", methods=["POST"])
@require_admin
def register_device():
    """Register a new device and generate certificates"""
    if not request.is_json:
        return jsonify({"error": "expected application/json"}), 400

    data = request.get_json()
    name = data.get("name", "").strip()
    ip = data.get("ip", "").strip()
    os_type = data.get("os", "").strip()
    description = data.get("description", "").strip()
    validity_days = data.get("validity_days", 365)

    if not name or not ip:
        return jsonify({"error": "name and ip are required"}), 400

    try:
        # Check if device already exists in database (only if database is available)
        if db is not None:
            existing_device = db.devices.find_one({"$or": [{"name": name}, {"ip": ip}]})
            if existing_device:
                return jsonify({"error": "device with this name or IP already exists"}), 409

        # Check if certificate already exists (filesystem check - works without database)
        if check_device_exists(name):
            return jsonify({"error": "certificate for this device already exists"}), 409

        # Generate device certificate (works without database)
        log.info(f"Generating certificate for device: {name}")
        cert_result = generate_device_certificate(name, validity_days, verbose=False)

        if not cert_result['success']:
            error_msg = cert_result.get('error', 'Unknown error during certificate generation')
            log.error(f"Certificate generation failed for {name}: {error_msg}")
            return jsonify({"error": "certificate generation failed", "detail": error_msg}), 500

        # Prepare device data
        device = {
            "name": name,
            "ip": ip,
            "os": os_type,
            "description": description,
            "last_seen": datetime.now(timezone.utc),
            "status": "offline",
            "created_at": datetime.now(timezone.utc),
            "certificate": {
                "serial_number": str(cert_result['serial_number']),
                "valid_until": cert_result['valid_until'],
                "cert_path": cert_result['cert_path'],
                "key_path": cert_result['key_path'],
                "bundle_path": cert_result['bundle_path']
            }
        }

        # Store device in database if available
        if db is not None:
            result = db.devices.insert_one(device)
            device["_id"] = str(result.inserted_id)
            log.info(f"Device registered in database: {name} (ID: {device['_id']})")
        else:
            device["_id"] = "no-database-" + name
            log.warning(f"Device registered with certificate only (no database): {name}")

        log.info(f"Certificate generated successfully for device: {name}")

        return jsonify({
            "message": "Device registered successfully with certificate" +
                       ("" if db is not None else " (database unavailable - certificate only)"),
            "device": serialize_doc(device) if db is not None else device,
            "certificate": {
                "serial_number": str(cert_result['serial_number']),
                "valid_until": cert_result['valid_until'],
                "paths": {
                    "cert": cert_result['cert_path'],
                    "key": cert_result['key_path'],
                    "bundle": cert_result['bundle_path']
                }
            }
        }), 201

    except DeviceRegistrationError as e:
        log.exception("Certificate generation error: %s", e)
        return jsonify({"error": "certificate generation failed", "detail": str(e)}), 500
    except Exception as e:
        log.exception("Error registering device: %s", e)
        return jsonify({"error": "registration failed", "detail": str(e)}), 500

@app.route("/api/devices/<device_id>", methods=["DELETE"])
@require_admin
def delete_device(device_id):
    """Delete a device from database and/or filesystem"""
    try:
        device_name = None
        db_deleted = False
        cert_deleted = False
        errors = []

        # Check if this is a filesystem-only device (ID format: fs-{device_name})
        if device_id.startswith("fs-"):
            # Filesystem-only device
            device_name = device_id[3:]  # Remove "fs-" prefix
            log.info(f"Deleting filesystem-only device: {device_name}")
        else:
            # Try to delete from database
            if db is not None:
                try:
                    object_id = ObjectId(device_id)
                    device = db.devices.find_one({"_id": object_id})

                    if device:
                        device_name = device.get("name")
                        # Delete from database
                        db.devices.delete_one({"_id": object_id})
                        # Delete related events
                        db.events.delete_many({"device_id": device_id})
                        db_deleted = True
                        log.info(f"Deleted device from database: {device_name}")
                    else:
                        errors.append("Device not found in database")
                except Exception as e:
                    # Not a valid ObjectId, might be a device name
                    log.warning(f"Invalid ObjectId format: {device_id}, treating as device name")
                    device_name = device_id
            else:
                # Database unavailable, treat as device name
                device_name = device_id

        # Delete certificate files if we have a device name
        if device_name:
            cert_result = delete_device_certificate(device_name)
            if cert_result['success']:
                cert_deleted = True
                log.info(f"Deleted certificate files for device: {device_name}")
                log.debug(f"Files deleted: {cert_result.get('files_deleted', [])}")
            else:
                errors.append(cert_result['message'])
                log.warning(f"Failed to delete certificate files: {cert_result['message']}")

        # Determine response based on what was deleted
        if db_deleted or cert_deleted:
            message_parts = []
            if db_deleted:
                message_parts.append("database entry")
            if cert_deleted:
                message_parts.append("certificate files")

            response_message = f"Device deleted successfully ({', '.join(message_parts)} removed)"

            if errors:
                response_message += f". Warnings: {'; '.join(errors)}"

            return jsonify({
                "message": response_message,
                "deleted": {
                    "database": db_deleted,
                    "certificates": cert_deleted
                }
            }), 200
        else:
            error_message = "Device not found"
            if errors:
                error_message += f": {'; '.join(errors)}"
            return jsonify({"error": error_message}), 404

    except Exception as e:
        log.exception("Error deleting device: %s", e)
        return jsonify({"error": "deletion failed", "detail": str(e)}), 500

# -------------------------
# Scanning API Routes
# -------------------------

# Global scan status tracking
scan_status = {
    "is_running": False,
    "progress": 0,
    "current_device": "",
    "devices_scanned": 0,
    "total_devices": 0,
    "results": None
}

def mock_scan(device_ids):
    """Mock scan function for testing without database"""
    global scan_status
    
    try:
        # Simulate scanning each device
        for i, device_id in enumerate(device_ids):
            scan_status["current_device"] = f"Mock Device {i+1}"
            scan_status["devices_scanned"] = i + 1
            scan_status["progress"] = int((i + 1) / len(device_ids) * 100)
            
            # Simulate scan delay
            time.sleep(1)
        
        # Generate mock results
        scan_status["results"] = {
            "status": "success",
            "message": "Mock scan completed successfully",
            "summary": {
                "high": 2,
                "medium": 3,
                "low": 1,
                "security_score": 85
            },
            "events": [
                {
                    "_id": "mock_event_1",
                    "device_id": device_ids[0] if device_ids else "mock_device",
                    "device_name": "Mock Device 1",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "severity": "high",
                    "type": "authentication_failure",
                    "description": "Mock authentication failure detected",
                    "status": "pending"
                }
            ]
        }
        
    except Exception as e:
        log.exception("Error during mock scan: %s", e)
        scan_status["results"] = {
            "status": "error",
            "message": f"Mock scan failed: {str(e)}"
        }
    finally:
        scan_status["is_running"] = False

def simulate_scan(device_ids):
    """Simulate scanning devices and generating security events"""
    global scan_status
    
    scan_status["is_running"] = True
    scan_status["progress"] = 0
    scan_status["devices_scanned"] = 0
    scan_status["total_devices"] = len(device_ids)
    scan_status["results"] = None
    
    try:
        # Get device details
        devices = []
        for device_id in device_ids:
            try:
                device = db.devices.find_one({"_id": ObjectId(device_id)})
                if device:
                    devices.append(device)
            except:
                continue
        
        if not devices:
            scan_status["is_running"] = False
            return
        
        # Simulate scanning each device
        new_events = []
        high_count = 0
        medium_count = 0
        low_count = 0
        
        for i, device in enumerate(devices):
            scan_status["current_device"] = device.get("name", "Unknown")
            scan_status["devices_scanned"] = i + 1
            scan_status["progress"] = int((i + 1) / len(devices) * 100)
            
            # Simulate scan delay
            time.sleep(2)
            
            # Generate simulated security events
            event_types = [
                ("authentication_failure", "high"),
                ("privilege_escalation", "high"),
                ("suspicious_file_access", "medium"),
                ("network_anomaly", "medium"),
                ("system_event", "low"),
                ("user_activity", "low")
            ]
            
            # Generate 1-3 events per device
            num_events = random.randint(1, 3)
            for j in range(num_events):
                event_type, severity = random.choice(event_types)
                
                event = {
                    "device_id": str(device["_id"]),
                    "device_name": device.get("name", "Unknown"),
                    "timestamp": datetime.now(timezone.utc),
                    "severity": severity,
                    "type": event_type,
                    "description": f"Simulated {event_type.replace('_', ' ')} detected on {device.get('name', 'Unknown')}",
                    "status": "pending",
                    "created_at": datetime.now(timezone.utc)
                }
                
                # Save to database
                result = db.events.insert_one(event)
                event["_id"] = str(result.inserted_id)
                new_events.append(event)
                
                # Count by severity
                if severity == "high":
                    high_count += 1
                elif severity == "medium":
                    medium_count += 1
                else:
                    low_count += 1
        
        # Calculate security score
        total_events = len(new_events)
        if total_events > 0:
            security_score = max(0, 100 - (high_count * 20 + medium_count * 10 + low_count * 5))
        else:
            security_score = 100
        
        # Save scan record
        scan_record = {
            "start_time": datetime.now(timezone.utc),
            "end_time": datetime.now(timezone.utc),
            "devices_scanned": device_ids,
            "high": high_count,
            "medium": medium_count,
            "low": low_count,
            "security_score": security_score,
            "created_at": datetime.now(timezone.utc)
        }
        db.scans.insert_one(scan_record)
        
        # Update scan status with results
        scan_status["results"] = {
            "status": "success",
            "message": "Scan completed successfully",
            "summary": {
                "high": high_count,
                "medium": medium_count,
                "low": low_count,
                "security_score": security_score
            },
            "events": new_events
        }
        
    except Exception as e:
        log.exception("Error during scan: %s", e)
        scan_status["results"] = {
            "status": "error",
            "message": f"Scan failed: {str(e)}"
        }
    finally:
        scan_status["is_running"] = False

@app.route("/api/scan/run", methods=["POST"])
def run_scan():
    """Start a scan on selected devices"""
    if db is None:
        # Mock scan functionality when database is not available
        data = request.get_json()
        devices = data.get("devices", [])
        
        if not devices:
            return jsonify({"error": "no devices selected"}), 400
        
        # Simulate scan start
        global scan_status
        scan_status["is_running"] = True
        scan_status["progress"] = 0
        scan_status["devices_scanned"] = 0
        scan_status["total_devices"] = len(devices)
        scan_status["results"] = None
        
        # Start mock scan in background
        threading.Thread(target=mock_scan, args=(devices,), daemon=True).start()
        
        return jsonify({"message": "Mock scan started successfully", "devices": devices}), 200
    
    if not request.is_json:
        return jsonify({"error": "expected application/json"}), 400
    
    data = request.get_json()
    devices = data.get("devices", [])
    
    if not devices:
        return jsonify({"error": "no devices selected"}), 400
    
    if scan_status["is_running"]:
        return jsonify({"error": "scan already in progress"}), 409
    
    try:
        # Validate device IDs
        valid_device_ids = []
        for device_id in devices:
            try:
                device = db.devices.find_one({"_id": ObjectId(device_id)})
                if device:
                    valid_device_ids.append(device_id)
            except:
                continue
        
        if not valid_device_ids:
            return jsonify({"error": "no valid devices found"}), 400
        
        # Start scan in background thread
        scan_thread = threading.Thread(target=simulate_scan, args=(valid_device_ids,))
        scan_thread.daemon = True
        scan_thread.start()
        
        return jsonify({"message": "Scan started successfully", "devices": valid_device_ids}), 200
        
    except Exception as e:
        log.exception("Error starting scan: %s", e)
        return jsonify({"error": "database error", "detail": str(e)}), 500

@app.route("/api/scan/status", methods=["GET"])
def get_scan_status():
    """Get current scan status"""
    return jsonify(scan_status), 200

# -------------------------
# Generic error handler (returns JSON)
# -------------------------
@app.errorhandler(Exception)
def handle_exception(e):
    log.exception("Unhandled exception: %s", e)
    # don't leak internal stack traces to clients in production; here we show minimal info
    return jsonify({"error": "internal_server_error", "detail": str(e)}), 500

# -------------------------
# Run
# -------------------------
if __name__ == "__main__":
    debug_env = os.environ.get("FLASK_DEBUG", "false").lower() in ("1", "true", "yes")
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=debug_env)
