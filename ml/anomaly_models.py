#!/usr/bin/env python3
"""
Anomaly detection models for Insider Threat Detection
Uses Isolation Forest for unsupervised anomaly detection
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib
import os
from typing import Dict, List, Optional, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Isolation Forest-based anomaly detector"""
    
    def __init__(self, contamination: float = 0.1, random_state: int = 42):
        """
        Initialize anomaly detector
        
        Args:
            contamination: Expected proportion of anomalies (0.0 to 0.5)
            random_state: Random seed for reproducibility
        """
        self.contamination = contamination
        self.random_state = random_state
        self.model = IsolationForest(
            contamination=contamination,
            random_state=random_state,
            n_estimators=100,
            max_samples='auto',
            max_features=1.0,
            bootstrap=False,
            n_jobs=-1
        )
        self.scaler = StandardScaler()
        self.feature_names = []
        self.is_trained = False
    
    def fit(self, X: pd.DataFrame, feature_columns: Optional[List[str]] = None):
        """
        Train the anomaly detection model
        
        Args:
            X: Training data (DataFrame)
            feature_columns: List of feature column names to use
        """
        if X.empty:
            raise ValueError("Training data is empty")
        
        # Select features
        if feature_columns:
            self.feature_names = feature_columns
            X_features = X[feature_columns].copy()
        else:
            # Use all numeric columns
            numeric_cols = X.select_dtypes(include=[np.number]).columns.tolist()
            self.feature_names = numeric_cols
            X_features = X[numeric_cols].copy()
        
        # Handle missing values
        X_features = X_features.fillna(0)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X_features)
        
        # Train model
        logger.info(f"Training Isolation Forest with {len(X_scaled)} samples and {len(self.feature_names)} features")
        self.model.fit(X_scaled)
        self.is_trained = True
        
        logger.info("Anomaly detection model trained successfully")
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Predict anomalies
        
        Args:
            X: Data to predict (DataFrame)
            
        Returns:
            Array of predictions: 1 for normal, -1 for anomaly
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        if X.empty:
            return np.array([])
        
        # Select features
        X_features = X[self.feature_names].copy()
        
        # Handle missing values
        X_features = X_features.fillna(0)
        
        # Scale features
        X_scaled = self.scaler.transform(X_features)
        
        # Predict
        predictions = self.model.predict(X_scaled)
        
        return predictions
    
    def predict_anomaly_scores(self, X: pd.DataFrame) -> np.ndarray:
        """
        Get anomaly scores (lower = more anomalous)
        
        Args:
            X: Data to score (DataFrame)
            
        Returns:
            Array of anomaly scores
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        if X.empty:
            return np.array([])
        
        # Select features
        X_features = X[self.feature_names].copy()
        
        # Handle missing values
        X_features = X_features.fillna(0)
        
        # Scale features
        X_scaled = self.scaler.transform(X_features)
        
        # Get scores (negative scores indicate anomalies)
        scores = self.model.score_samples(X_scaled)
        
        return scores
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """
        Get probability of being an anomaly (0-1 scale)
        
        Args:
            X: Data to predict (DataFrame)
            
        Returns:
            Array of anomaly probabilities (0 = normal, 1 = anomaly)
        """
        scores = self.predict_anomaly_scores(X)
        
        # Convert scores to probabilities
        # Lower scores = higher anomaly probability
        # Normalize to 0-1 range
        min_score = scores.min()
        max_score = scores.max()
        
        if max_score == min_score:
            # All scores are the same
            return np.zeros(len(scores))
        
        # Invert: lower scores become higher probabilities
        probabilities = 1 - (scores - min_score) / (max_score - min_score)
        
        return probabilities
    
    def save(self, filepath: str):
        """
        Save model to disk
        
        Args:
            filepath: Path to save model
        """
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'feature_names': self.feature_names,
            'contamination': self.contamination,
            'random_state': self.random_state,
            'is_trained': self.is_trained
        }
        
        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else '.', exist_ok=True)
        joblib.dump(model_data, filepath)
        logger.info(f"Model saved to {filepath}")
    
    def load(self, filepath: str):
        """
        Load model from disk
        
        Args:
            filepath: Path to load model from
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Model file not found: {filepath}")
        
        model_data = joblib.load(filepath)
        
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.feature_names = model_data['feature_names']
        self.contamination = model_data['contamination']
        self.random_state = model_data['random_state']
        self.is_trained = model_data['is_trained']
        
        logger.info(f"Model loaded from {filepath}")
    
    def get_feature_importance(self) -> Dict[str, float]:
        """
        Get feature importance (based on feature usage in trees)
        
        Returns:
            Dictionary mapping feature names to importance scores
        """
        if not self.is_trained:
            return {}
        
        # Isolation Forest doesn't have direct feature importance
        # We can estimate it by looking at feature usage in trees
        feature_importance = {}
        
        for i, feature_name in enumerate(self.feature_names):
            # Count how often this feature is used in splits
            usage_count = 0
            for tree in self.model.estimators_:
                # Get feature indices used in tree
                tree_features = tree.tree_.feature
                usage_count += np.sum(tree_features == i)
            
            feature_importance[feature_name] = usage_count
        
        # Normalize
        total_usage = sum(feature_importance.values())
        if total_usage > 0:
            feature_importance = {k: v / total_usage for k, v in feature_importance.items()}
        
        return feature_importance


if __name__ == "__main__":
    # Example usage
    from preprocessing import DataPreprocessor
    from feature_engineering import FeatureEngineer
    
    # Create sample data
    np.random.seed(42)
    n_samples = 1000
    
    sample_data = {
        'timestamp': pd.date_range('2025-01-01', periods=n_samples, freq='H'),
        'username': np.random.choice(['user1', 'user2', 'user3'], n_samples),
        'event_type': np.random.choice(['login', 'file_create', 'network_connection'], n_samples),
        'details': ['Event details'] * n_samples,
        'severity': np.random.choice(['low', 'medium', 'high'], n_samples),
        'mtls_client_cn': ['device1'] * n_samples
    }
    
    df = pd.DataFrame(sample_data)
    
    # Preprocess
    preprocessor = DataPreprocessor()
    df = preprocessor.clean_data(df)
    df = preprocessor.prepare_features(df)
    
    # Extract behavioral features
    engineer = FeatureEngineer()
    df = engineer.extract_all_features(df)
    
    # Prepare features for training
    base_features = preprocessor.get_feature_columns()
    behavioral_features = engineer.get_behavioral_feature_columns()
    all_features = [f for f in base_features + behavioral_features if f in df.columns]
    
    # Train anomaly detector
    detector = AnomalyDetector(contamination=0.1)
    detector.fit(df, all_features)
    
    # Predict
    predictions = detector.predict(df)
    scores = detector.predict_anomaly_scores(df)
    probabilities = detector.predict_proba(df)
    
    print(f"Anomalies detected: {np.sum(predictions == -1)}")
    print(f"Normal samples: {np.sum(predictions == 1)}")
    print(f"Anomaly probability range: {probabilities.min():.3f} - {probabilities.max():.3f}")
    
    # Save model
    detector.save('ml/models/anomaly_detector.pkl')

