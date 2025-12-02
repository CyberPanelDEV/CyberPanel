#!/usr/bin/env python3
"""
Data preprocessing module for Insider Threat Detection ML pipeline
Handles data cleaning, normalization, and preparation for ML models
"""

import pandas as pd
import numpy as np
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataPreprocessor:
    """Preprocesses log data for machine learning"""
    
    def __init__(self):
        self.scalers = {}
        self.feature_names = []
        
    def load_logs_from_mongodb(self, db, limit: Optional[int] = None) -> pd.DataFrame:
        """
        Load logs from MongoDB database
        
        Args:
            db: MongoDB database connection
            limit: Maximum number of logs to load (None for all)
            
        Returns:
            DataFrame with log data
        """
        try:
            query = {}
            cursor = db.logs.find(query).sort("timestamp", -1)
            
            if limit:
                cursor = cursor.limit(limit)
            
            logs = list(cursor)
            
            if not logs:
                logger.warning("No logs found in database")
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(logs)
            
            # Convert ObjectId to string
            if '_id' in df.columns:
                df['_id'] = df['_id'].astype(str)
            
            logger.info(f"Loaded {len(df)} logs from MongoDB")
            return df
            
        except Exception as e:
            logger.error(f"Error loading logs from MongoDB: {e}")
            return pd.DataFrame()
    
    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and prepare raw log data
        
        Args:
            df: Raw DataFrame from MongoDB
            
        Returns:
            Cleaned DataFrame
        """
        if df.empty:
            return df
        
        df = df.copy()
        
        # Handle missing values
        df['username'] = df['username'].fillna('unknown')
        df['event_type'] = df['event_type'].fillna('unknown_event')
        df['details'] = df['details'].fillna('')
        df['severity'] = df['severity'].fillna('low')
        
        # Convert timestamp to datetime if it's a string
        if 'timestamp' in df.columns:
            if df['timestamp'].dtype == 'object':
                df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce', utc=True)
        
        # Extract device name
        if 'mtls_client_cn' in df.columns:
            df['device'] = df['mtls_client_cn'].fillna('unknown_device')
        else:
            df['device'] = 'unknown_device'
        
        # Remove rows with invalid timestamps
        df = df.dropna(subset=['timestamp'])
        
        # Sort by timestamp
        df = df.sort_values('timestamp')
        
        logger.info(f"Cleaned data: {len(df)} records")
        return df
    
    def extract_time_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Extract time-based features from timestamp
        
        Args:
            df: DataFrame with timestamp column
            
        Returns:
            DataFrame with additional time features
        """
        if df.empty or 'timestamp' not in df.columns:
            return df
        
        df = df.copy()
        
        # Ensure timestamp is datetime
        if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
            df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce', utc=True)
        
        # Extract time features
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek  # 0=Monday, 6=Sunday
        df['day_of_month'] = df['timestamp'].dt.day
        df['month'] = df['timestamp'].dt.month
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
        df['is_business_hours'] = ((df['hour'] >= 9) & (df['hour'] <= 17)).astype(int)
        df['is_night'] = ((df['hour'] >= 22) | (df['hour'] <= 6)).astype(int)
        
        return df
    
    def encode_categorical(self, df: pd.DataFrame, columns: List[str]) -> Tuple[pd.DataFrame, Dict]:
        """
        Encode categorical variables using label encoding
        
        Args:
            df: DataFrame with categorical columns
            columns: List of column names to encode
            
        Returns:
            Tuple of (encoded DataFrame, encoding mappings)
        """
        df = df.copy()
        encodings = {}
        
        for col in columns:
            if col in df.columns:
                # Create label encoding
                unique_values = df[col].unique()
                encoding_map = {val: idx for idx, val in enumerate(unique_values)}
                encodings[col] = encoding_map
                
                # Apply encoding
                df[f'{col}_encoded'] = df[col].map(encoding_map).fillna(-1).astype(int)
        
        return df, encodings
    
    def normalize_numerical(self, df: pd.DataFrame, columns: List[str], 
                          method: str = 'standard') -> pd.DataFrame:
        """
        Normalize numerical features
        
        Args:
            df: DataFrame with numerical columns
            columns: List of column names to normalize
            method: Normalization method ('standard', 'minmax', 'robust')
            
        Returns:
            DataFrame with normalized columns
        """
        from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler
        
        df = df.copy()
        
        if method == 'standard':
            scaler = StandardScaler()
        elif method == 'minmax':
            scaler = MinMaxScaler()
        elif method == 'robust':
            scaler = RobustScaler()
        else:
            raise ValueError(f"Unknown normalization method: {method}")
        
        for col in columns:
            if col in df.columns:
                # Store scaler for later use
                self.scalers[col] = scaler
                
                # Normalize
                values = df[col].values.reshape(-1, 1)
                df[f'{col}_normalized'] = scaler.fit_transform(values)
        
        return df
    
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare final feature set for ML models
        
        Args:
            df: Cleaned DataFrame
            
        Returns:
            DataFrame with prepared features
        """
        if df.empty:
            return df
        
        df = df.copy()
        
        # Extract time features
        df = self.extract_time_features(df)
        
        # Encode categorical variables
        categorical_cols = ['event_type', 'severity', 'username', 'device']
        df, encodings = self.encode_categorical(df, categorical_cols)
        
        # Create binary features
        df['has_details'] = (df['details'].str.len() > 0).astype(int)
        df['details_length'] = df['details'].str.len()
        
        # Severity encoding (low=0, medium=1, high=2)
        severity_map = {'low': 0, 'medium': 1, 'high': 2}
        df['severity_numeric'] = df['severity'].map(severity_map).fillna(0)
        
        logger.info(f"Prepared features: {len(df.columns)} columns")
        return df
    
    def get_feature_columns(self) -> List[str]:
        """
        Get list of feature column names for ML models
        
        Returns:
            List of feature column names
        """
        base_features = [
            'hour', 'day_of_week', 'day_of_month', 'month',
            'is_weekend', 'is_business_hours', 'is_night',
            'event_type_encoded', 'severity_numeric',
            'username_encoded', 'device_encoded',
            'has_details', 'details_length'
        ]
        
        return base_features


def generate_synthetic_dataset(n_samples: int = 1000, start_date: str = '2025-01-01',
                               random_state: int = 42) -> pd.DataFrame:
    """
    Generate synthetic dataset for training/testing when real data is unavailable
    
    Args:
        n_samples: Number of samples to generate
        start_date: Start date for timestamps
        random_state: Random seed for reproducibility
        
    Returns:
        DataFrame with synthetic log data
    """
    np.random.seed(random_state)
    
    # Event types with realistic distribution
    event_types = ['login', 'file_create', 'file_delete', 'file_modify', 
                   'network_connection', 'command', 'authentication', 'audit_event']
    event_weights = [0.2, 0.15, 0.1, 0.15, 0.2, 0.1, 0.05, 0.05]
    
    # Usernames
    usernames = ['user1', 'user2', 'user3', 'admin', 'root', 'service_account']
    
    # Devices
    devices = ['device1', 'device2', 'laptop-001', 'server-001', 'workstation-01']
    
    # Generate timestamps
    timestamps = pd.date_range(start_date, periods=n_samples, freq='H')
    
    # Generate synthetic data
    data = {
        'timestamp': timestamps,
        'username': np.random.choice(usernames, n_samples),
        'event_type': np.random.choice(event_types, n_samples, p=event_weights),
        'details': [f"Event {i} details" for i in range(n_samples)],
        'severity': np.random.choice(['low', 'medium', 'high'], n_samples, p=[0.7, 0.2, 0.1]),
        'mtls_client_cn': np.random.choice(devices, n_samples)
    }
    
    # Add some realistic patterns
    df = pd.DataFrame(data)
    
    # Add some failed logins (higher severity)
    failed_login_indices = np.random.choice(
        df[df['event_type'] == 'login'].index,
        size=min(50, len(df[df['event_type'] == 'login']) // 2),
        replace=False
    )
    df.loc[failed_login_indices, 'details'] = 'Failed login attempt'
    df.loc[failed_login_indices, 'severity'] = 'medium'
    
    # Add some high-severity events
    high_severity_events = ['privilege_escalation', 'unauthorized_access', 'data_exfiltration']
    high_severity_indices = np.random.choice(df.index, size=min(20, n_samples // 20), replace=False)
    df.loc[high_severity_indices, 'event_type'] = np.random.choice(high_severity_events, len(high_severity_indices))
    df.loc[high_severity_indices, 'severity'] = 'high'
    
    # Add some sudo commands
    sudo_indices = np.random.choice(df.index, size=min(30, n_samples // 30), replace=False)
    df.loc[sudo_indices, 'details'] = 'sudo command executed'
    df.loc[sudo_indices, 'event_type'] = 'command'
    
    logger.info(f"Generated {len(df)} synthetic log records")
    return df


if __name__ == "__main__":
    # Example usage
    preprocessor = DataPreprocessor()
    
    # Example with synthetic data
    sample_data = {
        'timestamp': pd.date_range('2025-01-01', periods=100, freq='H'),
        'username': np.random.choice(['user1', 'user2', 'user3'], 100),
        'event_type': np.random.choice(['login', 'file_access', 'network'], 100),
        'details': ['Event details'] * 100,
        'severity': np.random.choice(['low', 'medium', 'high'], 100),
        'mtls_client_cn': ['device1'] * 100
    }
    
    df = pd.DataFrame(sample_data)
    df = preprocessor.clean_data(df)
    df = preprocessor.prepare_features(df)
    
    print(f"Processed {len(df)} records")
    print(f"Features: {preprocessor.get_feature_columns()}")
    
    # Test synthetic dataset generation
    print("\nGenerating synthetic dataset...")
    synthetic_df = generate_synthetic_dataset(n_samples=500)
    print(f"Generated {len(synthetic_df)} synthetic records")
    print(synthetic_df.head())

