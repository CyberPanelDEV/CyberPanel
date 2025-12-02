#!/usr/bin/env python3
"""
Risk scoring models for Insider Threat Detection
Uses Logistic Regression and Random Forest for risk score prediction (0-100)
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, mean_squared_error, r2_score
import joblib
import os
from typing import Dict, List, Optional, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RiskScorer:
    """Risk scoring model using Random Forest or Logistic Regression"""
    
    def __init__(self, model_type: str = 'random_forest', random_state: int = 42):
        """
        Initialize risk scorer
        
        Args:
            model_type: 'random_forest' or 'logistic_regression'
            random_state: Random seed for reproducibility
        """
        self.model_type = model_type
        self.random_state = random_state
        self.scaler = StandardScaler()
        self.feature_names = []
        self.is_trained = False
        
        if model_type == 'random_forest':
            # Use regressor for continuous risk scores (0-100)
            self.model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=random_state,
                n_jobs=-1
            )
        elif model_type == 'logistic_regression':
            # Use classifier, then map to 0-100 scale
            self.model = LogisticRegression(
                max_iter=1000,
                random_state=random_state,
                n_jobs=-1,
                solver='lbfgs'
            )
        else:
            raise ValueError(f"Unknown model type: {model_type}")
    
    def _create_risk_labels(self, df: pd.DataFrame) -> np.ndarray:
        """
        Create risk score labels from log data
        
        Args:
            df: DataFrame with log data
            
        Returns:
            Array of risk scores (0-100)
        """
        risk_scores = np.zeros(len(df))
        
        # Base risk from severity
        severity_map = {'low': 20, 'medium': 50, 'high': 80}
        if 'severity' in df.columns:
            risk_scores += df['severity'].map(severity_map).fillna(20).values
        
        # Add risk from event types
        high_risk_events = ['privilege_escalation', 'unauthorized_access', 'data_exfiltration']
        medium_risk_events = ['failed_login', 'suspicious_command', 'unusual_activity']
        
        if 'event_type' in df.columns:
            for event in high_risk_events:
                risk_scores += df['event_type'].str.contains(event, case=False, na=False).astype(int) * 30
            
            for event in medium_risk_events:
                risk_scores += df['event_type'].str.contains(event, case=False, na=False).astype(int) * 15
        
        # Add risk from behavioral features
        if 'failed_login_count_24h' in df.columns:
            risk_scores += np.clip(df['failed_login_count_24h'].values * 5, 0, 20)
        
        if 'file_deletes_24h' in df.columns:
            risk_scores += np.clip(df['file_deletes_24h'].values * 3, 0, 15)
        
        if 'sudo_commands_24h' in df.columns:
            risk_scores += np.clip(df['sudo_commands_24h'].values * 2, 0, 10)
        
        # Add risk from time-based features
        if 'is_night' in df.columns:
            risk_scores += df['is_night'].values * 5
        
        if 'is_weekend' in df.columns:
            risk_scores += df['is_weekend'].values * 3
        
        # Clip to 0-100 range
        risk_scores = np.clip(risk_scores, 0, 100)
        
        return risk_scores
    
    def fit(self, X: pd.DataFrame, y: Optional[np.ndarray] = None, 
            feature_columns: Optional[List[str]] = None):
        """
        Train the risk scoring model
        
        Args:
            X: Training data (DataFrame)
            y: Target risk scores (0-100). If None, will be generated from data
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
        
        # Generate labels if not provided
        if y is None:
            y = self._create_risk_labels(X)
            logger.info(f"Generated risk scores from data. Range: {y.min():.1f} - {y.max():.1f}")
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X_features)
        
        # Train model
        if self.model_type == 'logistic_regression':
            # Convert to classification problem (bins: 0-33=low, 34-66=medium, 67-100=high)
            y_binned = np.digitize(y, bins=[0, 33, 66, 100]) - 1
            logger.info(f"Training Logistic Regression with {len(X_scaled)} samples")
            self.model.fit(X_scaled, y_binned)
        else:
            logger.info(f"Training Random Forest with {len(X_scaled)} samples")
            self.model.fit(X_scaled, y)
        
        self.is_trained = True
        logger.info("Risk scoring model trained successfully")
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Predict risk scores (0-100)
        
        Args:
            X: Data to predict (DataFrame)
            
        Returns:
            Array of risk scores (0-100)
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
        if self.model_type == 'logistic_regression':
            # Get class probabilities
            probabilities = self.model.predict_proba(X_scaled)
            # Map to risk scores: low=20, medium=50, high=80
            risk_scores = probabilities[:, 0] * 20 + probabilities[:, 1] * 50 + probabilities[:, 2] * 80
        else:
            risk_scores = self.model.predict(X_scaled)
        
        # Clip to 0-100 range
        risk_scores = np.clip(risk_scores, 0, 100)
        
        return risk_scores
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """
        Get risk score probabilities (for classification models)
        
        Args:
            X: Data to predict (DataFrame)
            
        Returns:
            Array of probability distributions
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        if X.empty:
            return np.array([])
        
        # Select features
        X_features = X[self.feature_names].copy()
        X_features = X_features.fillna(0)
        X_scaled = self.scaler.transform(X_features)
        
        if self.model_type == 'logistic_regression':
            return self.model.predict_proba(X_scaled)
        else:
            # For regression, return normalized scores as probabilities
            scores = self.predict(X)
            # Normalize to probabilities
            probabilities = scores / 100.0
            return np.column_stack([1 - probabilities, probabilities])
    
    def evaluate(self, X: pd.DataFrame, y: np.ndarray) -> Dict:
        """
        Evaluate model performance
        
        Args:
            X: Test data (DataFrame)
            y: True risk scores (0-100)
            
        Returns:
            Dictionary with evaluation metrics
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        predictions = self.predict(X)
        
        metrics = {
            'mse': mean_squared_error(y, predictions),
            'rmse': np.sqrt(mean_squared_error(y, predictions)),
            'r2': r2_score(y, predictions),
            'mean_absolute_error': np.mean(np.abs(y - predictions)),
            'mean_prediction': np.mean(predictions),
            'std_prediction': np.std(predictions)
        }
        
        return metrics
    
    def get_feature_importance(self) -> Dict[str, float]:
        """
        Get feature importance
        
        Returns:
            Dictionary mapping feature names to importance scores
        """
        if not self.is_trained:
            return {}
        
        if self.model_type == 'random_forest':
            importances = self.model.feature_importances_
        else:
            # For logistic regression, use absolute coefficients
            importances = np.abs(self.model.coef_[0])
            # Normalize
            importances = importances / importances.sum()
        
        feature_importance = dict(zip(self.feature_names, importances))
        
        # Sort by importance
        feature_importance = dict(sorted(feature_importance.items(), 
                                        key=lambda x: x[1], reverse=True))
        
        return feature_importance
    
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
            'model_type': self.model_type,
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
        self.model_type = model_data['model_type']
        self.random_state = model_data['random_state']
        self.is_trained = model_data['is_trained']
        
        logger.info(f"Model loaded from {filepath}")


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
    
    # Prepare features
    base_features = preprocessor.get_feature_columns()
    behavioral_features = engineer.get_behavioral_feature_columns()
    all_features = [f for f in base_features + behavioral_features if f in df.columns]
    
    # Split data
    train_df, test_df = train_test_split(df, test_size=0.2, random_state=42)
    
    # Train risk scorer
    scorer = RiskScorer(model_type='random_forest')
    scorer.fit(train_df, feature_columns=all_features)
    
    # Predict
    train_scores = scorer.predict(train_df)
    test_scores = scorer.predict(test_df)
    
    print(f"Risk score range (train): {train_scores.min():.1f} - {train_scores.max():.1f}")
    print(f"Risk score range (test): {test_scores.min():.1f} - {test_scores.max():.1f}")
    
    # Get feature importance
    importance = scorer.get_feature_importance()
    print("\nTop 5 most important features:")
    for i, (feature, score) in enumerate(list(importance.items())[:5]):
        print(f"  {i+1}. {feature}: {score:.4f}")
    
    # Save model
    scorer.save('ml/models/risk_scorer.pkl')

