#!/usr/bin/env python3
"""
Model Evaluation Script for Insider Threat Detection
Provides comprehensive evaluation metrics and visualizations
"""

import os
import sys
import argparse
import pandas as pd
import numpy as np
import json
from datetime import datetime
from typing import Dict, List
import logging

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.predict import ThreatPredictor
from ml.preprocessing import DataPreprocessor
from ml.feature_engineering import FeatureEngineer
from sklearn.metrics import (
    precision_score, recall_score, f1_score, accuracy_score,
    roc_auc_score, average_precision_score, confusion_matrix,
    mean_absolute_error, mean_squared_error, r2_score
)
from sklearn.model_selection import train_test_split

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ModelEvaluator:
    """Comprehensive model evaluation"""
    
    def __init__(self, models_dir: str = 'ml/models'):
        self.models_dir = models_dir
        self.predictor = ThreatPredictor(models_dir=models_dir)
        self.preprocessor = DataPreprocessor()
        self.engineer = FeatureEngineer()
    
    def evaluate_anomaly_detection(self, df: pd.DataFrame, 
                                   has_labels: bool = False) -> Dict:
        """
        Evaluate anomaly detection model
        
        Args:
            df: Test data with predictions
            has_labels: Whether ground truth labels are available
        """
        logger.info("Evaluating anomaly detection model...")
        
        results = {}
        
        if 'is_anomaly' not in df.columns:
            logger.warning("No anomaly predictions found. Run prediction first.")
            return results
        
        # Basic statistics
        total_events = len(df)
        anomalies_detected = df['is_anomaly'].sum()
        anomaly_rate = anomalies_detected / total_events if total_events > 0 else 0
        
        results['anomaly_detection'] = {
            'total_events': int(total_events),
            'anomalies_detected': int(anomalies_detected),
            'anomaly_rate': float(anomaly_rate),
            'normal_events': int(total_events - anomalies_detected)
        }
        
        # If ground truth available
        if has_labels and 'is_malicious' in df.columns:
            y_true = df['is_malicious'].astype(int)
            y_pred = df['is_anomaly'].astype(int)
            
            precision = precision_score(y_true, y_pred, zero_division=0)
            recall = recall_score(y_true, y_pred, zero_division=0)
            f1 = f1_score(y_true, y_pred, zero_division=0)
            accuracy = accuracy_score(y_true, y_pred)
            
            # ROC-AUC if probability available
            if 'anomaly_probability' in df.columns:
                try:
                    roc_auc = roc_auc_score(y_true, df['anomaly_probability'])
                    pr_auc = average_precision_score(y_true, df['anomaly_probability'])
                    results['anomaly_detection']['roc_auc'] = float(roc_auc)
                    results['anomaly_detection']['pr_auc'] = float(pr_auc)
                except:
                    pass
            
            # Confusion matrix
            cm = confusion_matrix(y_true, y_pred)
            results['anomaly_detection']['confusion_matrix'] = {
                'true_negative': int(cm[0, 0]),
                'false_positive': int(cm[0, 1]),
                'false_negative': int(cm[1, 0]),
                'true_positive': int(cm[1, 1])
            }
            
            results['anomaly_detection']['metrics'] = {
                'precision': float(precision),
                'recall': float(recall),
                'f1_score': float(f1),
                'accuracy': float(accuracy)
            }
        else:
            logger.info("No ground truth labels available. Showing detection statistics only.")
        
        # Anomaly score distribution
        if 'anomaly_score' in df.columns:
            results['anomaly_detection']['score_statistics'] = {
                'mean': float(df['anomaly_score'].mean()),
                'std': float(df['anomaly_score'].std()),
                'min': float(df['anomaly_score'].min()),
                'max': float(df['anomaly_score'].max()),
                'median': float(df['anomaly_score'].median())
            }
        
        return results
    
    def evaluate_risk_scoring(self, df: pd.DataFrame,
                              has_labels: bool = False) -> Dict:
        """
        Evaluate risk scoring model
        
        Args:
            df: Test data with predictions
            has_labels: Whether ground truth risk scores are available
        """
        logger.info("Evaluating risk scoring model...")
        
        results = {}
        
        if 'risk_score' not in df.columns:
            logger.warning("No risk scores found. Run prediction first.")
            return results
        
        # Basic statistics
        risk_scores = df['risk_score']
        results['risk_scoring'] = {
            'mean_risk_score': float(risk_scores.mean()),
            'std_risk_score': float(risk_scores.std()),
            'min_risk_score': float(risk_scores.min()),
            'max_risk_score': float(risk_scores.max()),
            'median_risk_score': float(risk_scores.median())
        }
        
        # Risk category distribution
        if 'risk_category' in df.columns:
            category_dist = df['risk_category'].value_counts().to_dict()
            results['risk_scoring']['category_distribution'] = {
                str(k): int(v) for k, v in category_dist.items()
            }
        
        # If ground truth available
        if has_labels and 'is_malicious' in df.columns:
            # Create ground truth risk scores from labels
            y_true = df['is_malicious'].astype(int) * 80  # Malicious = 80, Normal = 20
            y_pred = df['risk_score']
            
            mae = mean_absolute_error(y_true, y_pred)
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            r2 = r2_score(y_true, y_pred)
            correlation = np.corrcoef(y_true, y_pred)[0, 1]
            
            results['risk_scoring']['metrics'] = {
                'mae': float(mae),
                'rmse': float(rmse),
                'r2_score': float(r2),
                'correlation': float(correlation)
            }
        
        # Risk score by severity
        if 'severity' in df.columns:
            severity_risk = df.groupby('severity')['risk_score'].agg(['mean', 'std', 'count']).to_dict()
            results['risk_scoring']['by_severity'] = {
                'low': {
                    'mean': float(severity_risk['mean'].get('low', 0)),
                    'std': float(severity_risk['std'].get('low', 0)),
                    'count': int(severity_risk['count'].get('low', 0))
                },
                'medium': {
                    'mean': float(severity_risk['mean'].get('medium', 0)),
                    'std': float(severity_risk['std'].get('medium', 0)),
                    'count': int(severity_risk['count'].get('medium', 0))
                },
                'high': {
                    'mean': float(severity_risk['mean'].get('high', 0)),
                    'std': float(severity_risk['std'].get('high', 0)),
                    'count': int(severity_risk['count'].get('high', 0))
                }
            }
        
        return results
    
    def evaluate_models(self, test_data: pd.DataFrame,
                        has_labels: bool = False,
                        output_dir: str = 'ml/evaluation_results') -> Dict:
        """
        Comprehensive model evaluation
        
        Args:
            test_data: Test dataset
            has_labels: Whether ground truth labels are available
            output_dir: Directory to save evaluation results
        """
        logger.info("Starting comprehensive model evaluation...")
        
        # Make predictions
        logger.info("Making predictions on test data...")
        predictions_df = self.predictor.predict_batch(test_data.copy())
        
        # Evaluate anomaly detection
        anomaly_results = self.evaluate_anomaly_detection(predictions_df, has_labels)
        
        # Evaluate risk scoring
        risk_results = self.evaluate_risk_scoring(predictions_df, has_labels)
        
        # Combine results
        evaluation_results = {
            'evaluation_timestamp': datetime.now().isoformat(),
            'test_set_size': len(test_data),
            'anomaly_detection': anomaly_results.get('anomaly_detection', {}),
            'risk_scoring': risk_results.get('risk_scoring', {}),
            'model_info': {
                'models_dir': self.models_dir,
                'anomaly_detector_loaded': self.predictor.anomaly_detector is not None,
                'risk_scorer_loaded': self.predictor.risk_scorer is not None
            }
        }
        
        # Save results
        os.makedirs(output_dir, exist_ok=True)
        results_file = os.path.join(output_dir, 'evaluation_results.json')
        with open(results_file, 'w') as f:
            json.dump(evaluation_results, f, indent=2, default=str)
        logger.info(f"Evaluation results saved to {results_file}")
        
        # Save predictions with evaluation
        predictions_file = os.path.join(output_dir, 'predictions_with_evaluation.csv')
        predictions_df.to_csv(predictions_file, index=False)
        logger.info(f"Predictions saved to {predictions_file}")
        
        return evaluation_results
    
    def print_evaluation_summary(self, results: Dict):
        """Print human-readable evaluation summary"""
        print("\n" + "=" * 60)
        print("MODEL EVALUATION SUMMARY")
        print("=" * 60)
        
        # Anomaly Detection
        if 'anomaly_detection' in results:
            ad = results['anomaly_detection']
            print("\n📊 Anomaly Detection:")
            print(f"  Total Events: {ad.get('total_events', 0)}")
            print(f"  Anomalies Detected: {ad.get('anomalies_detected', 0)} ({ad.get('anomaly_rate', 0)*100:.1f}%)")
            
            if 'metrics' in ad:
                m = ad['metrics']
                print(f"  Precision: {m.get('precision', 0):.3f}")
                print(f"  Recall: {m.get('recall', 0):.3f}")
                print(f"  F1-Score: {m.get('f1_score', 0):.3f}")
                print(f"  Accuracy: {m.get('accuracy', 0):.3f}")
            
            if 'roc_auc' in ad:
                print(f"  ROC-AUC: {ad.get('roc_auc', 0):.3f}")
                print(f"  PR-AUC: {ad.get('pr_auc', 0):.3f}")
        
        # Risk Scoring
        if 'risk_scoring' in results:
            rs = results['risk_scoring']
            print("\n🎯 Risk Scoring:")
            print(f"  Mean Risk Score: {rs.get('mean_risk_score', 0):.1f}")
            print(f"  Risk Score Range: {rs.get('min_risk_score', 0):.1f} - {rs.get('max_risk_score', 0):.1f}")
            
            if 'category_distribution' in rs:
                print("\n  Risk Category Distribution:")
                for category, count in rs['category_distribution'].items():
                    print(f"    {category}: {count}")
            
            if 'metrics' in rs:
                m = rs['metrics']
                print(f"\n  Metrics:")
                print(f"    MAE: {m.get('mae', 0):.2f}")
                print(f"    RMSE: {m.get('rmse', 0):.2f}")
                print(f"    R²: {m.get('r2_score', 0):.3f}")
                print(f"    Correlation: {m.get('correlation', 0):.3f}")
        
        print("\n" + "=" * 60)


def main():
    parser = argparse.ArgumentParser(description='Evaluate ML models')
    parser.add_argument('--models-dir', type=str, default='ml/models',
                       help='Directory containing trained models')
    parser.add_argument('--test-data', type=str, required=True,
                       help='Path to test dataset CSV file')
    parser.add_argument('--has-labels', action='store_true',
                       help='Test data contains ground truth labels (is_malicious column)')
    parser.add_argument('--output-dir', type=str, default='ml/evaluation_results',
                       help='Directory to save evaluation results')
    parser.add_argument('--train-test-split', type=float, default=None,
                       help='Split ratio for train/test (e.g., 0.2 for 20%% test)')
    
    args = parser.parse_args()
    
    # Load test data
    logger.info(f"Loading test data from {args.test_data}")
    test_df = pd.read_csv(args.test_data)
    logger.info(f"Loaded {len(test_df)} records")
    
    # Split if requested
    if args.train_test_split:
        logger.info(f"Splitting data: {args.train_test_split*100:.0f}% test")
        train_df, test_df = train_test_split(
            test_df, 
            test_size=args.train_test_split, 
            random_state=42
        )
        logger.info(f"Test set: {len(test_df)} records")
    
    # Evaluate
    evaluator = ModelEvaluator(models_dir=args.models_dir)
    results = evaluator.evaluate_models(
        test_data=test_df,
        has_labels=args.has_labels,
        output_dir=args.output_dir
    )
    
    # Print summary
    evaluator.print_evaluation_summary(results)
    
    logger.info("✓ Evaluation completed successfully!")


if __name__ == "__main__":
    main()

