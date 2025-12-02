#!/usr/bin/env python3
"""
Training pipeline for Insider Threat Detection ML models
Trains both anomaly detection and risk scoring models
"""

import os
import sys
import argparse
import pandas as pd
import numpy as np
from datetime import datetime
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


def load_data_from_mongodb(mongo_uri: str, db_name: str, limit: int = None):
    """
    Load data from MongoDB
    
    Args:
        mongo_uri: MongoDB connection URI
        db_name: Database name
        limit: Maximum number of records to load
        
    Returns:
        DataFrame with log data
    """
    try:
        from pymongo import MongoClient
        
        client = MongoClient(mongo_uri)
        db = client[db_name]
        
        preprocessor = DataPreprocessor()
        df = preprocessor.load_logs_from_mongodb(db, limit=limit)
        
        client.close()
        return df
        
    except Exception as e:
        logger.error(f"Error loading data from MongoDB: {e}")
        return pd.DataFrame()


def load_data_from_file(filepath: str):
    """
    Load data from CSV file
    
    Args:
        filepath: Path to CSV file
        
    Returns:
        DataFrame with log data
    """
    try:
        df = pd.read_csv(filepath)
        logger.info(f"Loaded {len(df)} records from {filepath}")
        return df
    except Exception as e:
        logger.error(f"Error loading data from file: {filepath}: {e}")
        return pd.DataFrame()


def train_models(df: pd.DataFrame, output_dir: str = 'ml/models', 
                 use_synthetic: bool = False):
    """
    Train both anomaly detection and risk scoring models
    
    Args:
        df: Training data (DataFrame)
        output_dir: Directory to save trained models
        use_synthetic: Whether to use synthetic data if real data is insufficient
    """
    if df.empty:
        logger.warning("No data provided. Cannot train models.")
        return
    
    logger.info(f"Starting model training with {len(df)} records")
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Initialize preprocessor and feature engineer
    preprocessor = DataPreprocessor()
    engineer = FeatureEngineer()
    
    # Preprocess data
    logger.info("Preprocessing data...")
    df = preprocessor.clean_data(df)
    df = preprocessor.prepare_features(df)
    
    # Extract behavioral features
    logger.info("Extracting behavioral features...")
    df = engineer.extract_all_features(df)
    
    # Get feature columns
    base_features = preprocessor.get_feature_columns()
    behavioral_features = engineer.get_behavioral_feature_columns()
    all_features = [f for f in base_features + behavioral_features if f in df.columns]
    
    logger.info(f"Using {len(all_features)} features for training")
    
    # Check if we have enough data
    if len(df) < 100:
        if use_synthetic:
            logger.warning(f"Only {len(df)} records available. Generating synthetic data...")
            from ml.preprocessing import generate_synthetic_dataset
            synthetic_df = generate_synthetic_dataset(n_samples=1000)
            df = pd.concat([df, synthetic_df], ignore_index=True)
            logger.info(f"Combined dataset: {len(df)} records")
        else:
            logger.warning(f"Only {len(df)} records available. Consider using --use-synthetic flag.")
            logger.warning("Training with limited data may result in poor performance.")
    
    # Train Anomaly Detection Model
    logger.info("=" * 60)
    logger.info("Training Anomaly Detection Model (Isolation Forest)")
    logger.info("=" * 60)
    
    anomaly_detector = AnomalyDetector(contamination=0.1, random_state=42)
    anomaly_detector.fit(df, feature_columns=all_features)
    
    # Evaluate anomaly detector
    predictions = anomaly_detector.predict(df)
    anomaly_count = np.sum(predictions == -1)
    logger.info(f"Anomalies detected in training data: {anomaly_count} ({anomaly_count/len(df)*100:.1f}%)")
    
    # Save anomaly detector
    anomaly_path = os.path.join(output_dir, 'anomaly_detector.pkl')
    anomaly_detector.save(anomaly_path)
    logger.info(f"Anomaly detector saved to {anomaly_path}")
    
    # Train Risk Scoring Model
    logger.info("=" * 60)
    logger.info("Training Risk Scoring Model (Random Forest)")
    logger.info("=" * 60)
    
    risk_scorer = RiskScorer(model_type='random_forest', random_state=42)
    risk_scorer.fit(df, feature_columns=all_features)
    
    # Evaluate risk scorer
    risk_scores = risk_scorer.predict(df)
    logger.info(f"Risk score range: {risk_scores.min():.1f} - {risk_scores.max():.1f}")
    logger.info(f"Mean risk score: {risk_scores.mean():.1f}")
    
    # Get feature importance
    importance = risk_scorer.get_feature_importance()
    logger.info("\nTop 10 most important features for risk scoring:")
    for i, (feature, score) in enumerate(list(importance.items())[:10]):
        logger.info(f"  {i+1:2d}. {feature:30s}: {score:.4f}")
    
    # Save risk scorer
    risk_path = os.path.join(output_dir, 'risk_scorer.pkl')
    risk_scorer.save(risk_path)
    logger.info(f"Risk scorer saved to {risk_path}")
    
    # Save feature names for later use
    feature_info = {
        'feature_names': all_features,
        'base_features': base_features,
        'behavioral_features': behavioral_features,
        'trained_at': datetime.now().isoformat(),
        'n_samples': len(df)
    }
    
    import json
    feature_path = os.path.join(output_dir, 'feature_info.json')
    with open(feature_path, 'w') as f:
        json.dump(feature_info, f, indent=2)
    logger.info(f"Feature info saved to {feature_path}")
    
    logger.info("=" * 60)
    logger.info("Model training completed successfully!")
    logger.info("=" * 60)


def main():
    parser = argparse.ArgumentParser(description='Train ML models for Insider Threat Detection')
    parser.add_argument('--data-source', type=str, choices=['mongodb', 'file', 'synthetic'],
                       default='mongodb', help='Data source: mongodb, file, or synthetic')
    parser.add_argument('--mongo-uri', type=str,
                       default='mongodb://root:rootpassword@localhost:27017/',
                       help='MongoDB connection URI')
    parser.add_argument('--db-name', type=str, default='insider_threat_db',
                       help='MongoDB database name')
    parser.add_argument('--data-file', type=str, help='Path to CSV data file')
    parser.add_argument('--limit', type=int, help='Maximum number of records to load')
    parser.add_argument('--output-dir', type=str, default='ml/models',
                       help='Directory to save trained models')
    parser.add_argument('--use-synthetic', action='store_true',
                       help='Use synthetic data if real data is insufficient')
    parser.add_argument('--synthetic-only', action='store_true',
                       help='Train only on synthetic data (for testing)')
    
    args = parser.parse_args()
    
    # Load data
    df = pd.DataFrame()
    
    if args.synthetic_only or args.data_source == 'synthetic':
        logger.info("Generating synthetic dataset...")
        from ml.preprocessing import generate_synthetic_dataset
        df = generate_synthetic_dataset(n_samples=5000)
        logger.info(f"Generated {len(df)} synthetic records")
    elif args.data_source == 'mongodb':
        logger.info(f"Loading data from MongoDB: {args.db_name}")
        df = load_data_from_mongodb(args.mongo_uri, args.db_name, limit=args.limit)
    elif args.data_source == 'file':
        if not args.data_file:
            logger.error("--data-file required when using file data source")
            return
        df = load_data_from_file(args.data_file)
    
    if df.empty and not args.synthetic_only:
        logger.error("No data loaded. Cannot train models.")
        return
    
    # Train models
    train_models(df, output_dir=args.output_dir, use_synthetic=args.use_synthetic)


if __name__ == "__main__":
    main()

