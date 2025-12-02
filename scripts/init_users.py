#!/usr/bin/env python3
"""
Initialize users in MongoDB database
Run this script to create default admin user
"""

import os
import sys
from pymongo import MongoClient
from datetime import datetime, timezone
import hashlib
import secrets

def hash_password(password: str) -> str:
    """Hash a password using SHA-256 with salt"""
    salt = secrets.token_hex(16)
    password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
    return f"{salt}:{password_hash}"

def main():
    # MongoDB connection
    MONGO_URI = os.environ.get(
        "MONGO_URI",
        "mongodb://root:rootpassword@localhost:27017/insider_threat_db?authSource=admin"
    )
    
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")
        print("Connected to MongoDB")
        
        db = client.get_database(os.environ.get("MONGO_DB", "insider_threat_db"))
        
        # Check if admin user already exists
        existing_admin = db.users.find_one({"username": "admin"})
        if existing_admin:
            print("Admin user already exists")
            return
        
        # Create default admin user
        admin_user = {
            "username": "admin",
            "password_hash": hash_password("admin123"),
            "role": "admin",
            "created_at": datetime.now(timezone.utc),
            "last_login": None,
            "session_token": None
        }
        
        result = db.users.insert_one(admin_user)
        print(f"Admin user created successfully with ID: {result.inserted_id}")
        print("Default credentials:")
        print("   Username: admin")
        print("   Password: admin123")
        print("Please change the default password after first login!")
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
