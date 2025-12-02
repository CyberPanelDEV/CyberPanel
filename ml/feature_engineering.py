#!/usr/bin/env python3
"""
Feature engineering module for Insider Threat Detection
Extracts behavioral features from log data
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FeatureEngineer:
    """Extracts behavioral features from security logs"""
    
    def __init__(self, time_window_hours: int = 24):
        """
        Initialize feature engineer
        
        Args:
            time_window_hours: Time window for aggregating features (default: 24 hours)
        """
        self.time_window_hours = time_window_hours
    
    def extract_login_features(self, df: pd.DataFrame, user_col: str = 'username') -> pd.DataFrame:
        """
        Extract login-related behavioral features
        
        Args:
            df: DataFrame with log data
            user_col: Column name for username
            
        Returns:
            DataFrame with login features added
        """
        if df.empty:
            return df
        
        df = df.copy()
        
        # Filter login events
        login_events = df[df['event_type'].str.contains('login|auth|ssh', case=False, na=False)]
        
        if login_events.empty:
            # No login events, add zero features
            df['login_count_24h'] = 0
            df['failed_login_count_24h'] = 0
            df['unique_login_sources_24h'] = 0
            df['login_frequency'] = 0
            return df
        
        # Group by user and time window
        login_events['time_window'] = pd.to_datetime(login_events['timestamp']).dt.floor(f'{self.time_window_hours}H')
        
        # Count logins per user per window
        login_counts = login_events.groupby([user_col, 'time_window']).size().reset_index(name='login_count')
        
        # Failed logins
        failed_logins = login_events[login_events['details'].str.contains('failed|denied|invalid', case=False, na=False)]
        failed_counts = failed_logins.groupby([user_col, 'time_window']).size().reset_index(name='failed_login_count')
        
        # Unique login sources (IPs, devices)
        if 'mtls_client_cn' in login_events.columns:
            unique_sources = login_events.groupby([user_col, 'time_window'])['mtls_client_cn'].nunique().reset_index(name='unique_login_sources')
        else:
            unique_sources = pd.DataFrame(columns=[user_col, 'time_window', 'unique_login_sources'])
        
        # Merge features back to original dataframe
        df['time_window'] = pd.to_datetime(df['timestamp']).dt.floor(f'{self.time_window_hours}H')
        
        df = df.merge(login_counts, on=[user_col, 'time_window'], how='left')
        df = df.merge(failed_counts, on=[user_col, 'time_window'], how='left')
        df = df.merge(unique_sources, on=[user_col, 'time_window'], how='left')
        
        # Fill NaN with 0
        df['login_count_24h'] = df['login_count'].fillna(0).astype(int)
        df['failed_login_count_24h'] = df['failed_login_count'].fillna(0).astype(int)
        df['unique_login_sources_24h'] = df['unique_login_sources'].fillna(0).astype(int)
        
        # Calculate login frequency (logins per hour)
        df['login_frequency'] = df['login_count_24h'] / self.time_window_hours
        
        # Drop temporary columns
        df = df.drop(columns=['time_window', 'login_count', 'failed_login_count', 'unique_login_sources'], errors='ignore')
        
        return df
    
    def extract_file_activity_features(self, df: pd.DataFrame, user_col: str = 'username') -> pd.DataFrame:
        """
        Extract file activity behavioral features
        
        Args:
            df: DataFrame with log data
            user_col: Column name for username
            
        Returns:
            DataFrame with file activity features added
        """
        if df.empty:
            return df
        
        df = df.copy()
        
        # Filter file-related events
        file_events = df[df['event_type'].str.contains('file|create|delete|modify|access', case=False, na=False)]
        
        if file_events.empty:
            # No file events, add zero features
            df['file_operations_24h'] = 0
            df['file_deletes_24h'] = 0
            df['file_creates_24h'] = 0
            df['file_modifies_24h'] = 0
            df['file_operation_rate'] = 0
            return df
        
        # Group by user and time window
        file_events['time_window'] = pd.to_datetime(file_events['timestamp']).dt.floor(f'{self.time_window_hours}H')
        
        # Count file operations
        file_counts = file_events.groupby([user_col, 'time_window']).size().reset_index(name='file_operations')
        
        # Count specific file operations
        file_deletes = file_events[file_events['event_type'].str.contains('delete', case=False, na=False)]
        delete_counts = file_deletes.groupby([user_col, 'time_window']).size().reset_index(name='file_deletes')
        
        file_creates = file_events[file_events['event_type'].str.contains('create', case=False, na=False)]
        create_counts = file_creates.groupby([user_col, 'time_window']).size().reset_index(name='file_creates')
        
        file_modifies = file_events[file_events['event_type'].str.contains('modify', case=False, na=False)]
        modify_counts = file_modifies.groupby([user_col, 'time_window']).size().reset_index(name='file_modifies')
        
        # Merge features
        df['time_window'] = pd.to_datetime(df['timestamp']).dt.floor(f'{self.time_window_hours}H')
        
        df = df.merge(file_counts, on=[user_col, 'time_window'], how='left')
        df = df.merge(delete_counts, on=[user_col, 'time_window'], how='left')
        df = df.merge(create_counts, on=[user_col, 'time_window'], how='left')
        df = df.merge(modify_counts, on=[user_col, 'time_window'], how='left')
        
        # Fill NaN with 0
        df['file_operations_24h'] = df['file_operations'].fillna(0).astype(int)
        df['file_deletes_24h'] = df['file_deletes'].fillna(0).astype(int)
        df['file_creates_24h'] = df['file_creates'].fillna(0).astype(int)
        df['file_modifies_24h'] = df['file_modifies'].fillna(0).astype(int)
        
        # Calculate operation rate
        df['file_operation_rate'] = df['file_operations_24h'] / self.time_window_hours
        
        # Drop temporary columns
        df = df.drop(columns=['time_window', 'file_operations', 'file_deletes', 'file_creates', 'file_modifies'], errors='ignore')
        
        return df
    
    def extract_network_activity_features(self, df: pd.DataFrame, user_col: str = 'username') -> pd.DataFrame:
        """
        Extract network activity behavioral features
        
        Args:
            df: DataFrame with log data
            user_col: Column name for username
            
        Returns:
            DataFrame with network activity features added
        """
        if df.empty:
            return df
        
        df = df.copy()
        
        # Filter network-related events
        network_events = df[df['event_type'].str.contains('network|connection|http|tcp|udp', case=False, na=False)]
        
        if network_events.empty:
            # No network events, add zero features
            df['network_connections_24h'] = 0
            df['unique_destinations_24h'] = 0
            df['network_connection_rate'] = 0
            return df
        
        # Group by user and time window
        network_events['time_window'] = pd.to_datetime(network_events['timestamp']).dt.floor(f'{self.time_window_hours}H')
        
        # Count network connections
        network_counts = network_events.groupby([user_col, 'time_window']).size().reset_index(name='network_connections')
        
        # Extract destination IPs from details (if available)
        # This is a simplified extraction - in production, parse actual IPs
        network_events['has_ip'] = network_events['details'].str.contains(r'\d+\.\d+\.\d+\.\d+', regex=True, na=False)
        unique_destinations = network_events[network_events['has_ip']].groupby([user_col, 'time_window'])['details'].nunique().reset_index(name='unique_destinations')
        
        # Merge features
        df['time_window'] = pd.to_datetime(df['timestamp']).dt.floor(f'{self.time_window_hours}H')
        
        df = df.merge(network_counts, on=[user_col, 'time_window'], how='left')
        df = df.merge(unique_destinations, on=[user_col, 'time_window'], how='left')
        
        # Fill NaN with 0
        df['network_connections_24h'] = df['network_connections'].fillna(0).astype(int)
        df['unique_destinations_24h'] = df['unique_destinations'].fillna(0).astype(int)
        
        # Calculate connection rate
        df['network_connection_rate'] = df['network_connections_24h'] / self.time_window_hours
        
        # Drop temporary columns
        df = df.drop(columns=['time_window', 'network_connections', 'unique_destinations', 'has_ip'], errors='ignore')
        
        return df
    
    def extract_command_features(self, df: pd.DataFrame, user_col: str = 'username') -> pd.DataFrame:
        """
        Extract command execution behavioral features
        
        Args:
            df: DataFrame with log data
            user_col: Column name for username
            
        Returns:
            DataFrame with command features added
        """
        if df.empty:
            return df
        
        df = df.copy()
        
        # Filter command-related events (bash history, command execution)
        command_events = df[df['event_type'].str.contains('command|bash|exec|sudo', case=False, na=False)]
        
        if command_events.empty:
            # No command events, add zero features
            df['commands_executed_24h'] = 0
            df['unique_commands_24h'] = 0
            df['sudo_commands_24h'] = 0
            df['command_diversity'] = 0
            return df
        
        # Group by user and time window
        command_events['time_window'] = pd.to_datetime(command_events['timestamp']).dt.floor(f'{self.time_window_hours}H')
        
        # Count commands
        command_counts = command_events.groupby([user_col, 'time_window']).size().reset_index(name='commands_executed')
        
        # Count unique commands (based on details)
        unique_commands = command_events.groupby([user_col, 'time_window'])['details'].nunique().reset_index(name='unique_commands')
        
        # Count sudo commands
        sudo_commands = command_events[command_events['details'].str.contains('sudo', case=False, na=False)]
        sudo_counts = sudo_commands.groupby([user_col, 'time_window']).size().reset_index(name='sudo_commands')
        
        # Merge features
        df['time_window'] = pd.to_datetime(df['timestamp']).dt.floor(f'{self.time_window_hours}H')
        
        df = df.merge(command_counts, on=[user_col, 'time_window'], how='left')
        df = df.merge(unique_commands, on=[user_col, 'time_window'], how='left')
        df = df.merge(sudo_counts, on=[user_col, 'time_window'], how='left')
        
        # Fill NaN with 0
        df['commands_executed_24h'] = df['commands_executed'].fillna(0).astype(int)
        df['unique_commands_24h'] = df['unique_commands'].fillna(0).astype(int)
        df['sudo_commands_24h'] = df['sudo_commands'].fillna(0).astype(int)
        
        # Calculate command diversity (unique commands / total commands)
        df['command_diversity'] = np.where(
            df['commands_executed_24h'] > 0,
            df['unique_commands_24h'] / df['commands_executed_24h'],
            0
        )
        
        # Drop temporary columns
        df = df.drop(columns=['time_window', 'commands_executed', 'unique_commands', 'sudo_commands'], errors='ignore')
        
        return df
    
    def extract_all_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Extract all behavioral features
        
        Args:
            df: DataFrame with log data
            
        Returns:
            DataFrame with all behavioral features added
        """
        logger.info("Extracting behavioral features...")
        
        df = self.extract_login_features(df)
        df = self.extract_file_activity_features(df)
        df = self.extract_network_activity_features(df)
        df = self.extract_command_features(df)
        
        logger.info(f"Feature extraction complete. Features: {len(df.columns)} columns")
        return df
    
    def get_behavioral_feature_columns(self) -> List[str]:
        """
        Get list of behavioral feature column names
        
        Returns:
            List of feature column names
        """
        return [
            # Login features
            'login_count_24h', 'failed_login_count_24h', 'unique_login_sources_24h', 'login_frequency',
            # File activity features
            'file_operations_24h', 'file_deletes_24h', 'file_creates_24h', 'file_modifies_24h', 'file_operation_rate',
            # Network activity features
            'network_connections_24h', 'unique_destinations_24h', 'network_connection_rate',
            # Command features
            'commands_executed_24h', 'unique_commands_24h', 'sudo_commands_24h', 'command_diversity'
        ]


if __name__ == "__main__":
    # Example usage
    engineer = FeatureEngineer()
    
    # Create sample data
    sample_data = {
        'timestamp': pd.date_range('2025-01-01', periods=200, freq='H'),
        'username': np.random.choice(['user1', 'user2'], 200),
        'event_type': np.random.choice(['login', 'file_create', 'network_connection', 'command'], 200),
        'details': ['Event details'] * 200,
        'severity': np.random.choice(['low', 'medium', 'high'], 200),
        'mtls_client_cn': ['device1'] * 200
    }
    
    df = pd.DataFrame(sample_data)
    df = engineer.extract_all_features(df)
    
    print(f"Extracted features: {engineer.get_behavioral_feature_columns()}")
    print(f"Total columns: {len(df.columns)}")

