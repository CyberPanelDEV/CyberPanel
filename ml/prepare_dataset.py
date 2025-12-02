#!/usr/bin/env python3
"""
Professional Dataset Preparation Script for Insider Threat Detection
Converts various dataset formats to the standard format expected by ML pipeline

Supports:
- insider_threat_dataset.csv (employee behavior data)
- Linux_2k.log_structured.csv (Linux log data)
- Custom CSV formats
"""

import pandas as pd
import numpy as np
import argparse
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DatasetPreparator:
    """Prepares datasets from various formats for ML training"""
    
    def __init__(self):
        self.stats = {
            'total_records': 0,
            'converted_records': 0,
            'skipped_records': 0,
            'errors': []
        }
    
    def prepare_insider_threat_dataset(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Convert insider_threat_dataset.csv to standard format
        
        This dataset contains employee behavior data with features like:
        - Print activities
        - Burn activities  
        - Travel/access logs
        - Employee attributes
        """
        logger.info("Preparing insider threat dataset...")
        
        if df.empty:
            return pd.DataFrame()
        
        df = df.copy()
        converted_records = []
        
        # Required columns for standard format
        required_cols = ['timestamp', 'username', 'event_type', 'details', 'severity', 'device']
        
        # Map employee_id to username
        if 'employee_id' in df.columns:
            df['username'] = df['employee_id'].astype(str)
        else:
            df['username'] = 'unknown'
        
        # Convert date to timestamp
        if 'date' in df.columns:
            df['timestamp'] = pd.to_datetime(df['date'], errors='coerce')
        else:
            # Generate timestamps if not available
            df['timestamp'] = pd.date_range(start='2025-01-01', periods=len(df), freq='H')
        
        # Create event types based on activities
        event_types = []
        details_list = []
        severity_list = []
        
        for idx, row in df.iterrows():
            events = []
            event_details = []
            
            # Print activity events
            if pd.notna(row.get('num_print_commands', 0)) and row.get('num_print_commands', 0) > 0:
                events.append('print_activity')
                event_details.append(
                    f"Print: {int(row.get('num_print_commands', 0))} commands, "
                    f"{int(row.get('total_printed_pages', 0))} pages, "
                    f"Color ratio: {row.get('ratio_color_prints', 0):.2f}"
                )
            
            # Burn activity events
            if pd.notna(row.get('num_burn_requests', 0)) and row.get('num_burn_requests', 0) > 0:
                events.append('data_burn')
                event_details.append(
                    f"Burn: {int(row.get('num_burn_requests', 0))} requests, "
                    f"{int(row.get('total_burn_volume_mb', 0))} MB, "
                    f"{int(row.get('total_files_burned', 0))} files"
                )
            
            # Access/entry events
            if pd.notna(row.get('num_entries', 0)) and row.get('num_entries', 0) > 0:
                events.append('access_log')
                event_details.append(
                    f"Access: {int(row.get('num_entries', 0))} entries, "
                    f"Presence: {int(row.get('total_presence_minutes', 0))} minutes, "
                    f"Night hours: {int(row.get('entered_during_night_hours', 0))}"
                )
            
            # Travel events
            if pd.notna(row.get('is_abroad', 0)) and row.get('is_abroad', 0) > 0:
                events.append('travel_event')
                country = row.get('country_name', 'unknown')
                is_hostile = row.get('is_hostile_country_trip', 0)
                event_details.append(
                    f"Travel: {country}, Hostile: {bool(is_hostile)}, "
                    f"Official: {bool(row.get('is_official_trip', 0))}"
                )
            
            # Determine severity based on malicious flag and activities
            if row.get('is_emp_malicious', 0) == 1 or row.get('is_malicious', 0) == 1:
                severity = 'high'
            elif (row.get('num_burn_requests', 0) > 0 or 
                  row.get('is_hostile_country_trip', 0) > 0 or
                  row.get('entered_during_night_hours', 0) > 0):
                severity = 'medium'
            else:
                severity = 'low'
            
            # Create records for each event type
            if events:
                for event_type, detail in zip(events, event_details):
                    converted_records.append({
                        'timestamp': row['timestamp'],
                        'username': str(row['username']),
                        'event_type': event_type,
                        'details': detail,
                        'severity': severity,
                        'device': row.get('employee_campus', 'unknown_device'),
                        # Preserve original data for feature engineering
                        'employee_department': row.get('employee_department', ''),
                        'employee_position': row.get('employee_position', ''),
                        'is_contractor': row.get('is_contractor', 0),
                        'num_print_commands': row.get('num_print_commands', 0),
                        'num_burn_requests': row.get('num_burn_requests', 0),
                        'total_presence_minutes': row.get('total_presence_minutes', 0),
                        'is_malicious': row.get('is_emp_malicious', 0) or row.get('is_malicious', 0)
                    })
            else:
                # Create a generic event if no specific activity
                converted_records.append({
                    'timestamp': row['timestamp'],
                    'username': str(row['username']),
                    'event_type': 'daily_activity',
                    'details': f"Daily activity record for employee {row['username']}",
                    'severity': severity,
                    'device': row.get('employee_campus', 'unknown_device'),
                    'employee_department': row.get('employee_department', ''),
                    'is_malicious': row.get('is_emp_malicious', 0) or row.get('is_malicious', 0)
                })
        
        result_df = pd.DataFrame(converted_records)
        logger.info(f"Converted {len(df)} rows to {len(result_df)} events")
        
        return result_df
    
    def prepare_linux_log_dataset(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Convert Linux_2k.log_structured.csv to standard format
        
        This dataset contains Linux system logs with authentication events
        """
        logger.info("Preparing Linux log dataset...")
        
        if df.empty:
            return pd.DataFrame()
        
        df = df.copy()
        converted_records = []
        
        # Combine date and time into timestamp
        if 'Date' in df.columns and 'Time' in df.columns:
            df['timestamp'] = pd.to_datetime(
                df['Date'].astype(str) + ' ' + df['Time'].astype(str),
                format='%b %d %H:%M:%S',
                errors='coerce'
            )
            # Set year (assuming current year if not specified)
            current_year = datetime.now().year
            df['timestamp'] = df['timestamp'].apply(
                lambda x: x.replace(year=current_year) if pd.notna(x) else x
            )
        else:
            df['timestamp'] = pd.date_range(start='2025-01-01', periods=len(df), freq='min')
        
        # Extract username from Content
        def extract_username(content):
            if pd.isna(content):
                return 'unknown'
            content_str = str(content).lower()
            # Look for common patterns
            if 'user=' in content_str:
                try:
                    return content_str.split('user=')[1].split()[0]
                except:
                    pass
            if 'for user' in content_str:
                try:
                    return content_str.split('for user')[1].split()[0]
                except:
                    pass
            return 'system'
        
        df['username'] = df['Content'].apply(extract_username)
        
        # Determine event type from Content and Component
        def determine_event_type(row):
            content = str(row.get('Content', '')).lower()
            component = str(row.get('Component', '')).lower()
            
            if 'authentication failure' in content or 'failed password' in content:
                return 'authentication_failure'
            elif 'authentication' in content or 'login' in content:
                return 'authentication'
            elif 'session opened' in content:
                return 'session_opened'
            elif 'session closed' in content:
                return 'session_closed'
            elif 'sshd' in component:
                return 'ssh_event'
            elif 'su' in component:
                return 'privilege_escalation'
            elif 'sudo' in content:
                return 'sudo_command'
            else:
                return 'system_event'
        
        df['event_type'] = df.apply(determine_event_type, axis=1)
        
        # Determine severity
        def determine_severity(row):
            content = str(row.get('Content', '')).lower()
            event_type = row.get('event_type', '')
            
            if 'authentication failure' in content or 'failed' in content:
                return 'medium'
            elif event_type in ['privilege_escalation', 'unauthorized_access']:
                return 'high'
            elif 'root' in content and 'authentication' in content:
                return 'medium'
            else:
                return 'low'
        
        df['severity'] = df.apply(determine_severity, axis=1)
        
        # Create details from Content
        df['details'] = df['Content'].fillna('')
        
        # Device/Component
        df['device'] = df['Component'].fillna('unknown_device')
        
        # Select and rename columns
        result_df = df[[
            'timestamp', 'username', 'event_type', 'details', 'severity', 'device'
        ]].copy()
        
        # Add mtls_client_cn for compatibility (use Component as device identifier)
        result_df['mtls_client_cn'] = df['Component'].fillna('unknown_device')
        
        logger.info(f"Converted {len(df)} log entries")
        
        return result_df
    
    def prepare_custom_dataset(self, df: pd.DataFrame, 
                              column_mapping: Dict[str, str]) -> pd.DataFrame:
        """
        Convert custom dataset using column mapping
        
        Args:
            df: Input DataFrame
            column_mapping: Dictionary mapping standard columns to custom columns
                Example: {'timestamp': 'created_at', 'username': 'user_id'}
        """
        logger.info("Preparing custom dataset with column mapping...")
        
        if df.empty:
            return pd.DataFrame()
        
        df = df.copy()
        result_df = pd.DataFrame()
        
        # Standard columns
        standard_cols = ['timestamp', 'username', 'event_type', 'details', 'severity', 'device']
        
        # Map columns
        for std_col in standard_cols:
            if std_col in column_mapping:
                custom_col = column_mapping[std_col]
                if custom_col in df.columns:
                    result_df[std_col] = df[custom_col]
                else:
                    logger.warning(f"Column {custom_col} not found, using default")
                    result_df[std_col] = self._get_default_value(std_col)
            else:
                # Use default if not mapped
                result_df[std_col] = self._get_default_value(std_col, df)
        
        # Ensure timestamp is datetime
        if 'timestamp' in result_df.columns:
            result_df['timestamp'] = pd.to_datetime(result_df['timestamp'], errors='coerce')
        
        # Add mtls_client_cn
        if 'device' in result_df.columns:
            result_df['mtls_client_cn'] = result_df['device']
        else:
            result_df['mtls_client_cn'] = 'unknown_device'
        
        return result_df
    
    def _get_default_value(self, column: str, df: Optional[pd.DataFrame] = None):
        """Get default value for a column"""
        defaults = {
            'timestamp': pd.date_range(start='2025-01-01', periods=len(df) if df is not None else 100, freq='H'),
            'username': 'unknown',
            'event_type': 'unknown_event',
            'details': '',
            'severity': 'low',
            'device': 'unknown_device'
        }
        return defaults.get(column, '')
    
    def validate_dataset(self, df: pd.DataFrame) -> Dict:
        """
        Validate prepared dataset
        
        Returns:
            Dictionary with validation results
        """
        validation_results = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'stats': {}
        }
        
        if df.empty:
            validation_results['is_valid'] = False
            validation_results['errors'].append("Dataset is empty")
            return validation_results
        
        # Required columns
        required_cols = ['timestamp', 'username', 'event_type', 'details', 'severity']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            validation_results['is_valid'] = False
            validation_results['errors'].append(f"Missing required columns: {missing_cols}")
        
        # Check for null values in critical columns
        for col in required_cols:
            if col in df.columns:
                null_count = df[col].isna().sum()
                if null_count > 0:
                    validation_results['warnings'].append(
                        f"Column {col} has {null_count} null values ({null_count/len(df)*100:.1f}%)"
                    )
        
        # Validate timestamp
        if 'timestamp' in df.columns:
            invalid_timestamps = df['timestamp'].isna().sum()
            if invalid_timestamps > 0:
                validation_results['warnings'].append(
                    f"Found {invalid_timestamps} invalid timestamps"
                )
        
        # Validate severity values
        if 'severity' in df.columns:
            valid_severities = ['low', 'medium', 'high']
            invalid_severities = df[~df['severity'].isin(valid_severities)]['severity'].unique()
            if len(invalid_severities) > 0:
                validation_results['warnings'].append(
                    f"Found invalid severity values: {invalid_severities}"
                )
        
        # Statistics
        validation_results['stats'] = {
            'total_records': len(df),
            'unique_users': df['username'].nunique() if 'username' in df.columns else 0,
            'unique_event_types': df['event_type'].nunique() if 'event_type' in df.columns else 0,
            'date_range': {
                'start': str(df['timestamp'].min()) if 'timestamp' in df.columns else None,
                'end': str(df['timestamp'].max()) if 'timestamp' in df.columns else None
            },
            'severity_distribution': df['severity'].value_counts().to_dict() if 'severity' in df.columns else {}
        }
        
        return validation_results
    
    def prepare_dataset(self, input_file: str, output_file: str, 
                       dataset_type: str = 'auto', 
                       column_mapping: Optional[Dict] = None) -> Dict:
        """
        Main method to prepare dataset
        
        Args:
            input_file: Path to input CSV file
            output_file: Path to output CSV file
            dataset_type: Type of dataset ('insider_threat', 'linux_log', 'custom', 'auto')
            column_mapping: Column mapping for custom datasets
        """
        logger.info(f"Loading dataset from {input_file}")
        
        try:
            df = pd.read_csv(input_file)
            logger.info(f"Loaded {len(df)} records")
            self.stats['total_records'] = len(df)
        except Exception as e:
            logger.error(f"Error loading dataset: {e}")
            return {'success': False, 'error': str(e)}
        
        # Auto-detect dataset type
        if dataset_type == 'auto':
            if 'employee_id' in df.columns or 'is_emp_malicious' in df.columns:
                dataset_type = 'insider_threat'
            elif 'Content' in df.columns and 'Component' in df.columns:
                dataset_type = 'linux_log'
            else:
                dataset_type = 'custom'
            logger.info(f"Auto-detected dataset type: {dataset_type}")
        
        # Prepare dataset
        try:
            if dataset_type == 'insider_threat':
                prepared_df = self.prepare_insider_threat_dataset(df)
            elif dataset_type == 'linux_log':
                prepared_df = self.prepare_linux_log_dataset(df)
            elif dataset_type == 'custom':
                if not column_mapping:
                    logger.error("Column mapping required for custom dataset type")
                    return {'success': False, 'error': 'Column mapping required'}
                prepared_df = self.prepare_custom_dataset(df, column_mapping)
            else:
                logger.error(f"Unknown dataset type: {dataset_type}")
                return {'success': False, 'error': f'Unknown dataset type: {dataset_type}'}
            
            self.stats['converted_records'] = len(prepared_df)
            
        except Exception as e:
            logger.error(f"Error preparing dataset: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}
        
        # Validate
        validation = self.validate_dataset(prepared_df)
        
        if not validation['is_valid']:
            logger.error("Dataset validation failed:")
            for error in validation['errors']:
                logger.error(f"  - {error}")
            return {'success': False, 'validation': validation}
        
        # Show warnings
        if validation['warnings']:
            logger.warning("Dataset validation warnings:")
            for warning in validation['warnings']:
                logger.warning(f"  - {warning}")
        
        # Save prepared dataset
        try:
            os.makedirs(os.path.dirname(output_file) if os.path.dirname(output_file) else '.', exist_ok=True)
            prepared_df.to_csv(output_file, index=False)
            logger.info(f"Prepared dataset saved to {output_file}")
            
            # Save validation report
            report_file = output_file.replace('.csv', '_validation_report.json')
            with open(report_file, 'w') as f:
                json.dump(validation, f, indent=2, default=str)
            logger.info(f"Validation report saved to {report_file}")
            
        except Exception as e:
            logger.error(f"Error saving dataset: {e}")
            return {'success': False, 'error': str(e)}
        
        # Print summary
        logger.info("=" * 60)
        logger.info("Dataset Preparation Summary")
        logger.info("=" * 60)
        logger.info(f"Input records: {self.stats['total_records']}")
        logger.info(f"Output records: {self.stats['converted_records']}")
        logger.info(f"Unique users: {validation['stats']['unique_users']}")
        logger.info(f"Unique event types: {validation['stats']['unique_event_types']}")
        logger.info(f"Date range: {validation['stats']['date_range']['start']} to {validation['stats']['date_range']['end']}")
        logger.info(f"Severity distribution: {validation['stats']['severity_distribution']}")
        logger.info("=" * 60)
        
        return {
            'success': True,
            'output_file': output_file,
            'validation': validation,
            'stats': self.stats
        }


def main():
    parser = argparse.ArgumentParser(
        description='Prepare datasets for ML training',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Auto-detect and prepare insider threat dataset
  python ml/prepare_dataset.py -i ml/dataset/insider_threat_dataset.csv -o ml/dataset/prepared_insider_threat.csv
  
  # Prepare Linux log dataset
  python ml/prepare_dataset.py -i ml/dataset/Linux_2k.log_structured.csv -o ml/dataset/prepared_linux_log.csv -t linux_log
  
  # Prepare custom dataset with column mapping
  python ml/prepare_dataset.py -i custom_data.csv -o prepared_custom.csv -t custom --column-mapping '{"timestamp":"created_at","username":"user_id"}'
        """
    )
    
    parser.add_argument('-i', '--input', required=True, help='Input CSV file path')
    parser.add_argument('-o', '--output', required=True, help='Output CSV file path')
    parser.add_argument('-t', '--type', default='auto', 
                       choices=['auto', 'insider_threat', 'linux_log', 'custom'],
                       help='Dataset type (default: auto-detect)')
    parser.add_argument('--column-mapping', type=str,
                       help='Column mapping JSON string for custom datasets')
    
    args = parser.parse_args()
    
    # Parse column mapping if provided
    column_mapping = None
    if args.column_mapping:
        try:
            column_mapping = json.loads(args.column_mapping)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in column mapping: {e}")
            return
    
    # Prepare dataset
    preparator = DatasetPreparator()
    result = preparator.prepare_dataset(
        input_file=args.input,
        output_file=args.output,
        dataset_type=args.type,
        column_mapping=column_mapping
    )
    
    if result['success']:
        logger.info("✓ Dataset preparation completed successfully!")
        return 0
    else:
        logger.error("✗ Dataset preparation failed!")
        return 1


if __name__ == "__main__":
    exit(main())

