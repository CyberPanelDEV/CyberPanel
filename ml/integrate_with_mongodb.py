#!/usr/bin/env python3
"""
Integrate ML Model Predictions with MongoDB
Updates severity rankings in MongoDB based on ML risk scores and anomaly detection

This script:
1. Connects to MongoDB
2. Loads logs from the database
3. Makes ML predictions (risk scores, anomalies)
4. Updates severity field based on risk scores:
   - Low: 0-33
   - Medium: 34-66
   - High: 67-100
5. Stores ML prediction results in documents
"""

import os
import sys
import argparse
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from typing import Dict, List, Optional
import logging
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import time

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.predict import ThreatPredictor
from ml.preprocessing import DataPreprocessor

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MongoDBMLIntegrator:
    """Integrates ML predictions with MongoDB logs"""
    
    def __init__(self, mongo_uri: str, db_name: str, models_dir: str = 'ml/models'):
        """
        Initialize integrator
        
        Args:
            mongo_uri: MongoDB connection URI
            db_name: Database name
            models_dir: Directory containing trained ML models
        """
        self.mongo_uri = mongo_uri
        self.db_name = db_name
        self.client = None
        self.db = None
        self.predictor = ThreatPredictor(models_dir=models_dir)
        self.preprocessor = DataPreprocessor()
        
        # Statistics
        self.stats = {
            'total_logs': 0,
            'processed': 0,
            'updated': 0,
            'errors': 0,
            'severity_updates': {'low': 0, 'medium': 0, 'high': 0},
            'anomalies_detected': 0
        }
    
    def connect(self) -> bool:
        """Connect to MongoDB"""
        try:
            logger.info(f"Connecting to MongoDB: {self.db_name}")
            self.client = MongoClient(
                self.mongo_uri,
                serverSelectionTimeoutMS=10000,
                connectTimeoutMS=5000
            )
            
            # Test connection
            self.client.admin.command("ping")
            self.db = self.client[self.db_name]
            
            logger.info(f"✓ Connected to MongoDB database: {self.db_name}")
            return True
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error connecting to MongoDB: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Disconnected from MongoDB")
    
    def risk_score_to_severity(self, risk_score: float) -> str:
        """
        Convert risk score to severity level
        
        Args:
            risk_score: Risk score from 0-100
            
        Returns:
            Severity level: 'low', 'medium', or 'high'
        """
        if risk_score <= 33:
            return 'low'
        elif risk_score <= 66:
            return 'medium'
        else:
            return 'high'
    
    def load_logs_from_mongodb(self, limit: Optional[int] = None, 
                               query: Optional[Dict] = None) -> pd.DataFrame:
        """
        Load logs from MongoDB
        
        Args:
            limit: Maximum number of logs to load (None for all)
            query: MongoDB query filter
            
        Returns:
            DataFrame with log data
        """
        if self.db is None:
            logger.error("Not connected to MongoDB")
            return pd.DataFrame()
        
        try:
            collection = self.db.logs
            
            # Build query
            mongo_query = query or {}
            
            # Get total count
            total_count = collection.count_documents(mongo_query)
            logger.info(f"Found {total_count} logs in database")
            
            if total_count == 0:
                logger.warning("No logs found in database")
                return pd.DataFrame()
            
            # Fetch logs
            cursor = collection.find(mongo_query).sort("timestamp", -1)
            
            if limit:
                cursor = cursor.limit(limit)
            
            logs = list(cursor)
            
            if not logs:
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(logs)
            
            # Convert ObjectId to string
            if '_id' in df.columns:
                df['_id'] = df['_id'].astype(str)
            
            # Ensure timestamp is datetime
            if 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce', utc=True)
            
            logger.info(f"Loaded {len(df)} logs from MongoDB")
            return df
            
        except Exception as e:
            logger.error(f"Error loading logs from MongoDB: {e}")
            return pd.DataFrame()
    
    def update_log_with_ml_predictions(self, log_id: str, predictions: Dict) -> bool:
        """
        Update a single log document with ML predictions
        
        Args:
            log_id: MongoDB document _id (as string)
            predictions: Dictionary with ML predictions
            
        Returns:
            True if update successful, False otherwise
        """
        if self.db is None:
            return False
        
        try:
            from bson import ObjectId
            
            # Convert string ID to ObjectId
            try:
                obj_id = ObjectId(log_id)
            except:
                logger.warning(f"Invalid ObjectId: {log_id}")
                return False
            
            # Determine new severity from risk score
            risk_score = predictions.get('risk_score', 0)
            new_severity = self.risk_score_to_severity(risk_score)
            
            # Build update document
            update_doc = {
                '$set': {
                    # Update severity based on ML risk score
                    'severity': new_severity,
                    
                    # Store ML prediction results
                    'ml_risk_score': float(risk_score),
                    'ml_risk_category': predictions.get('risk_category', 'low'),
                    'ml_is_anomaly': bool(predictions.get('is_anomaly', 0)),
                    'ml_anomaly_score': float(predictions.get('anomaly_score', 0)),
                    'ml_anomaly_probability': float(predictions.get('anomaly_probability', 0)),
                    'ml_updated_at': datetime.now(timezone.utc)
                }
            }
            
            # Update document
            result = self.db.logs.update_one(
                {'_id': obj_id},
                update_doc
            )
            
            if result.modified_count > 0:
                self.stats['updated'] += 1
                self.stats['severity_updates'][new_severity] += 1
                if predictions.get('is_anomaly', 0):
                    self.stats['anomalies_detected'] += 1
                return True
            else:
                logger.debug(f"No update needed for log {log_id}")
                return False
                
        except Exception as e:
            logger.error(f"Error updating log {log_id}: {e}")
            self.stats['errors'] += 1
            return False
    
    def process_batch(self, df: pd.DataFrame, batch_size: int = 1000) -> Dict:
        """
        Process a batch of logs with ML predictions
        
        Args:
            df: DataFrame with log data
            batch_size: Number of logs to process at once
            
        Returns:
            Dictionary with processing statistics
        """
        if df.empty:
            logger.warning("No data to process")
            return self.stats
        
        self.stats['total_logs'] = len(df)
        logger.info(f"Processing {len(df)} logs in batches of {batch_size}")
        
        # Process in batches
        total_batches = (len(df) + batch_size - 1) // batch_size
        
        for batch_num in range(total_batches):
            start_idx = batch_num * batch_size
            end_idx = min(start_idx + batch_size, len(df))
            batch_df = df.iloc[start_idx:end_idx]
            
            logger.info(f"Processing batch {batch_num + 1}/{total_batches} ({len(batch_df)} logs)...")
            
            try:
                # Make predictions
                predictions_df = self.predictor.predict_batch(batch_df.copy())
                
                # Update each log in MongoDB
                for idx, row in predictions_df.iterrows():
                    log_id = row.get('_id')
                    if not log_id:
                        continue
                    
                    # Extract predictions
                    predictions = {
                        'risk_score': row.get('risk_score', 0),
                        'risk_category': str(row.get('risk_category', 'low')),
                        'is_anomaly': int(row.get('is_anomaly', 0)),
                        'anomaly_score': float(row.get('anomaly_score', 0)),
                        'anomaly_probability': float(row.get('anomaly_probability', 0))
                    }
                    
                    # Update in MongoDB
                    self.update_log_with_ml_predictions(log_id, predictions)
                    self.stats['processed'] += 1
                    
                    # Progress logging
                    if self.stats['processed'] % 100 == 0:
                        logger.info(f"  Processed {self.stats['processed']}/{len(df)} logs...")
                
            except Exception as e:
                logger.error(f"Error processing batch {batch_num + 1}: {e}")
                self.stats['errors'] += len(batch_df)
                continue
        
        return self.stats
    
    def integrate(self, limit: Optional[int] = None, 
                  query: Optional[Dict] = None,
                  batch_size: int = 1000,
                  update_existing: bool = True) -> Dict:
        """
        Main integration method
        
        Args:
            limit: Maximum number of logs to process
            query: MongoDB query filter
            batch_size: Batch size for processing
            update_existing: Whether to update logs that already have ML predictions
            
        Returns:
            Dictionary with integration statistics
        """
        logger.info("=" * 60)
        logger.info("ML-MongoDB Integration Started")
        logger.info("=" * 60)
        
        # Connect to MongoDB
        if not self.connect():
            logger.error("Failed to connect to MongoDB")
            return self.stats
        
        try:
            # Build query
            mongo_query = query or {}
            
            # If not updating existing, only process logs without ML predictions
            if not update_existing:
                mongo_query['ml_updated_at'] = {'$exists': False}
                logger.info("Only processing logs without existing ML predictions")
            
            # Load logs
            df = self.load_logs_from_mongodb(limit=limit, query=mongo_query)
            
            if df.empty:
                logger.warning("No logs to process")
                return self.stats
            
            # Process logs
            self.process_batch(df, batch_size=batch_size)
            
            # Print summary
            self.print_summary()
            
        except Exception as e:
            logger.error(f"Error during integration: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.disconnect()
        
        return self.stats
    
    def print_summary(self):
        """Print integration summary"""
        logger.info("\n" + "=" * 60)
        logger.info("Integration Summary")
        logger.info("=" * 60)
        logger.info(f"Total logs in database: {self.stats['total_logs']}")
        logger.info(f"Logs processed: {self.stats['processed']}")
        logger.info(f"Logs updated: {self.stats['updated']}")
        logger.info(f"Errors: {self.stats['errors']}")
        logger.info(f"\nSeverity Updates:")
        logger.info(f"  Low: {self.stats['severity_updates']['low']}")
        logger.info(f"  Medium: {self.stats['severity_updates']['medium']}")
        logger.info(f"  High: {self.stats['severity_updates']['high']}")
        logger.info(f"\nAnomalies detected: {self.stats['anomalies_detected']}")
        logger.info("=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description='Integrate ML predictions with MongoDB and update severity rankings',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process all logs in MongoDB
  python ml/integrate_with_mongodb.py
  
  # Process only recent logs (last 1000)
  python ml/integrate_with_mongodb.py --limit 1000
  
  # Process only logs without existing ML predictions
  python ml/integrate_with_mongodb.py --no-update-existing
  
  # Process logs from specific device
  python ml/integrate_with_mongodb.py --query '{"mtls_client_cn": "device1"}'
  
  # Process logs with high severity
  python ml/integrate_with_mongodb.py --query '{"severity": "high"}'
        """
    )
    
    parser.add_argument('--mongo-uri', type=str,
                       default='mongodb://root:rootpassword@localhost:27017/',
                       help='MongoDB connection URI')
    parser.add_argument('--db-name', type=str, default='insider_threat_db',
                       help='MongoDB database name')
    parser.add_argument('--models-dir', type=str, default='ml/models',
                       help='Directory containing trained ML models')
    parser.add_argument('--limit', type=int, default=None,
                       help='Maximum number of logs to process (None for all)')
    parser.add_argument('--batch-size', type=int, default=1000,
                       help='Batch size for processing (default: 1000)')
    parser.add_argument('--no-update-existing', action='store_true',
                       help='Skip logs that already have ML predictions')
    parser.add_argument('--query', type=str,
                       help='MongoDB query filter as JSON string (e.g., \'{"severity": "high"}\')')
    
    args = parser.parse_args()
    
    # Parse query if provided
    query = None
    if args.query:
        try:
            import json
            query = json.loads(args.query)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON query: {e}")
            return 1
    
    # Initialize integrator
    integrator = MongoDBMLIntegrator(
        mongo_uri=args.mongo_uri,
        db_name=args.db_name,
        models_dir=args.models_dir
    )
    
    # Run integration
    stats = integrator.integrate(
        limit=args.limit,
        query=query,
        batch_size=args.batch_size,
        update_existing=not args.no_update_existing
    )
    
    if stats['errors'] == 0:
        logger.info("\n✓ Integration completed successfully!")
        return 0
    else:
        logger.warning(f"\n⚠ Integration completed with {stats['errors']} errors")
        return 1


if __name__ == "__main__":
    exit(main())

