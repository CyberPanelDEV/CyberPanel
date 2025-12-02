#!/usr/bin/env python3
"""
Prediction pipeline for Insider Threat Detection ML models
Provides real-time anomaly detection and risk scoring
"""

import os
import sys
import argparse
import pandas as pd
import numpy as np
import json
from typing import Dict, List, Optional
import logging

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.preprocessing import DataPreprocessor
from ml.feature_engineering import FeatureEngineer
from ml.anomaly_models import AnomalyDetector
from ml.risk_scoring import RiskScorer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ThreatPredictor:
    """Main class for making predictions with trained models"""
    
    def __init__(self, models_dir: str = 'ml/models'):
        """
        Initialize predictor with trained models
        
        Args:
            models_dir: Directory containing trained models
        """
        self.models_dir = models_dir
        self.anomaly_detector = None
        self.risk_scorer = None
        self.preprocessor = DataPreprocessor()
        self.engineer = FeatureEngineer()
        self.feature_names = []
        
        # Load models
        self._load_models()
    
    def _load_models(self):
        """Load trained models from disk"""
        anomaly_path = os.path.join(self.models_dir, 'anomaly_detector.pkl')
        risk_path = os.path.join(self.models_dir, 'risk_scorer.pkl')
        feature_path = os.path.join(self.models_dir, 'feature_info.json')
        
        # Load feature info
        if os.path.exists(feature_path):
            with open(feature_path, 'r') as f:
                feature_info = json.load(f)
                self.feature_names = feature_info.get('feature_names', [])
            logger.info(f"Loaded feature info: {len(self.feature_names)} features")
        else:
            logger.warning(f"Feature info not found at {feature_path}")
        
        # Load anomaly detector
        if os.path.exists(anomaly_path):
            self.anomaly_detector = AnomalyDetector()
            self.anomaly_detector.load(anomaly_path)
            logger.info("Anomaly detector loaded successfully")
        else:
            logger.warning(f"Anomaly detector not found at {anomaly_path}")
        
        # Load risk scorer
        if os.path.exists(risk_path):
            self.risk_scorer = RiskScorer()
            self.risk_scorer.load(risk_path)
            logger.info("Risk scorer loaded successfully")
        else:
            logger.warning(f"Risk scorer not found at {risk_path}")
    
    def predict_single(self, log_entry: Dict) -> Dict:
        """
        Predict anomaly and risk score for a single log entry
        
        Args:
            log_entry: Dictionary with log entry data
            
        Returns:
            Dictionary with predictions
        """
        # Convert to DataFrame
        df = pd.DataFrame([log_entry])
        
        return self.predict_batch(df)
    
    def predict_batch(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Predict anomalies and risk scores for a batch of log entries
        
        Args:
            df: DataFrame with log entries
            
        Returns:
            DataFrame with predictions added
        """
        if df.empty:
            return df
        
        df = df.copy()
        
        # Preprocess
        df = self.preprocessor.clean_data(df)
        df = self.preprocessor.prepare_features(df)
        
        # Extract behavioral features
        df = self.engineer.extract_all_features(df)
        
        # Ensure all required features exist
        missing_features = [f for f in self.feature_names if f not in df.columns]
        if missing_features:
            logger.warning(f"Missing features: {missing_features}. Filling with zeros.")
            for feature in missing_features:
                df[feature] = 0
        
        # Predict anomalies
        if self.anomaly_detector and self.anomaly_detector.is_trained:
            try:
                anomaly_predictions = self.anomaly_detector.predict(df)
                anomaly_scores = self.anomaly_detector.predict_anomaly_scores(df)
                anomaly_probs = self.anomaly_detector.predict_proba(df)
                
                df['is_anomaly'] = (anomaly_predictions == -1).astype(int)
                df['anomaly_score'] = anomaly_scores
                df['anomaly_probability'] = anomaly_probs
            except Exception as e:
                logger.error(f"Error in anomaly detection: {e}")
                df['is_anomaly'] = 0
                df['anomaly_score'] = 0.0
                df['anomaly_probability'] = 0.0
        else:
            df['is_anomaly'] = 0
            df['anomaly_score'] = 0.0
            df['anomaly_probability'] = 0.0
        
        # Predict risk scores
        if self.risk_scorer and self.risk_scorer.is_trained:
            try:
                risk_scores = self.risk_scorer.predict(df)
                df['risk_score'] = risk_scores
                
                # Categorize risk
                df['risk_category'] = pd.cut(
                    risk_scores,
                    bins=[0, 33, 66, 100],
                    labels=['low', 'medium', 'high']
                )
            except Exception as e:
                logger.error(f"Error in risk scoring: {e}")
                df['risk_score'] = 0.0
                df['risk_category'] = 'low'
        else:
            df['risk_score'] = 0.0
            df['risk_category'] = 'low'
        
        return df
    
    def predict_from_mongodb(self, db, limit: int = 100) -> pd.DataFrame:
        """
        Load logs from MongoDB and make predictions
        
        Args:
            db: MongoDB database connection
            limit: Maximum number of logs to process
            
        Returns:
            DataFrame with predictions
        """
        # Load data
        df = self.preprocessor.load_logs_from_mongodb(db, limit=limit)
        
        if df.empty:
            return df
        
        # Make predictions
        return self.predict_batch(df)
    
    def get_summary(self, predictions_df: pd.DataFrame) -> Dict:
        """
        Get summary statistics from predictions
        
        Args:
            predictions_df: DataFrame with predictions
            
        Returns:
            Dictionary with summary statistics
        """
        if predictions_df.empty:
            return {}
        
        summary = {
            'total_events': len(predictions_df),
            'anomalies_detected': int(predictions_df['is_anomaly'].sum()) if 'is_anomaly' in predictions_df.columns else 0,
            'anomaly_rate': float(predictions_df['is_anomaly'].mean()) if 'is_anomaly' in predictions_df.columns else 0.0,
            'mean_risk_score': float(predictions_df['risk_score'].mean()) if 'risk_score' in predictions_df.columns else 0.0,
            'max_risk_score': float(predictions_df['risk_score'].max()) if 'risk_score' in predictions_df.columns else 0.0,
            'min_risk_score': float(predictions_df['risk_score'].min()) if 'risk_score' in predictions_df.columns else 0.0,
        }
        
        # Risk category distribution
        if 'risk_category' in predictions_df.columns:
            risk_dist = predictions_df['risk_category'].value_counts().to_dict()
            summary['risk_distribution'] = {str(k): int(v) for k, v in risk_dist.items()}
        
        return summary


def main():
    parser = argparse.ArgumentParser(description='Predict anomalies and risk scores for log entries')
    parser.add_argument('--models-dir', type=str, default='ml/models',
                       help='Directory containing trained models')
    parser.add_argument('--input-file', type=str, help='Path to CSV file with log entries')
    parser.add_argument('--mongo-uri', type=str,
                       default='mongodb://root:rootpassword@localhost:27017/',
                       help='MongoDB connection URI')
    parser.add_argument('--db-name', type=str, default='insider_threat_db',
                       help='MongoDB database name')
    parser.add_argument('--limit', type=int, default=100,
                       help='Maximum number of logs to process')
    parser.add_argument('--output-file', type=str, help='Path to save predictions CSV')
    parser.add_argument('--summary-only', action='store_true',
                       help='Only print summary statistics')
    
    args = parser.parse_args()
    
    # Initialize predictor
    predictor = ThreatPredictor(models_dir=args.models_dir)
    
    # Load data
    df = pd.DataFrame()
    
    if args.input_file:
        logger.info(f"Loading data from {args.input_file}")
        df = pd.read_csv(args.input_file)
    else:
        logger.info(f"Loading data from MongoDB: {args.db_name}")
        try:
            from pymongo import MongoClient
            client = MongoClient(args.mongo_uri)
            db = client[args.db_name]
            df = predictor.predict_from_mongodb(db, limit=args.limit)
            client.close()
        except Exception as e:
            logger.error(f"Error loading from MongoDB: {e}")
            return
    
    if df.empty:
        logger.error("No data to process")
        return
    
    # Get summary
    summary = predictor.get_summary(df)
    
    if args.summary_only:
        print("\n" + "=" * 60)
        print("Prediction Summary")
        print("=" * 60)
        print(f"Total events: {summary.get('total_events', 0)}")
        print(f"Anomalies detected: {summary.get('anomalies_detected', 0)} ({summary.get('anomaly_rate', 0)*100:.1f}%)")
        print(f"Mean risk score: {summary.get('mean_risk_score', 0):.1f}")
        print(f"Risk score range: {summary.get('min_risk_score', 0):.1f} - {summary.get('max_risk_score', 0):.1f}")
        if 'risk_distribution' in summary:
            print("\nRisk distribution:")
            for category, count in summary['risk_distribution'].items():
                print(f"  {category}: {count}")
    else:
        # Print sample predictions
        print("\n" + "=" * 60)
        print("Sample Predictions")
        print("=" * 60)
        
        # Select relevant columns
        display_cols = ['timestamp', 'username', 'event_type', 'severity',
                       'is_anomaly', 'anomaly_probability', 'risk_score', 'risk_category']
        display_cols = [c for c in display_cols if c in df.columns]
        
        print(df[display_cols].head(10).to_string())
        
        # Print summary
        print("\n" + "=" * 60)
        print("Summary")
        print("=" * 60)
        print(f"Total events: {summary.get('total_events', 0)}")
        print(f"Anomalies detected: {summary.get('anomalies_detected', 0)}")
        print(f"Mean risk score: {summary.get('mean_risk_score', 0):.1f}")
    
    # Save to file if requested
    if args.output_file:
        df.to_csv(args.output_file, index=False)
        logger.info(f"Predictions saved to {args.output_file}")


if __name__ == "__main__":
    main()

