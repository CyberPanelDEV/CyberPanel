#!/usr/bin/env python3
"""
Quick Start ML Pipeline - Automates the entire ML workflow
From dataset preparation to model training to evaluation

Usage:
    python ml/quick_start_ml.py --auto
    python ml/quick_start_ml.py --dataset ml/dataset/insider_threat_dataset.csv
"""

import os
import sys
import argparse
import subprocess
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_command(cmd: list, description: str) -> bool:
    """Run a command and return success status"""
    logger.info(f"\n{'='*60}")
    logger.info(f"Step: {description}")
    logger.info(f"Command: {' '.join(cmd)}")
    logger.info(f"{'='*60}\n")
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        if result.stdout:
            logger.info(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Error: {e}")
        if e.stderr:
            logger.error(f"Error output: {e.stderr}")
        return False


def find_datasets(dataset_dir: str = 'ml/dataset') -> dict:
    """Find available datasets"""
    datasets = {}
    dataset_path = Path(dataset_dir)
    
    if not dataset_path.exists():
        return datasets
    
    # Look for known dataset files
    known_files = {
        'insider_threat_dataset.csv': 'insider_threat',
        'Linux_2k.log_structured.csv': 'linux_log',
        'Linux_2k.log': 'linux_log_raw'
    }
    
    for file in dataset_path.glob('*.csv'):
        if file.name in known_files:
            datasets[file.name] = {
                'path': str(file),
                'type': known_files[file.name]
            }
        elif 'insider' in file.name.lower() or 'threat' in file.name.lower():
            datasets[file.name] = {
                'path': str(file),
                'type': 'insider_threat'
            }
        elif 'linux' in file.name.lower() or 'log' in file.name.lower():
            datasets[file.name] = {
                'path': str(file),
                'type': 'linux_log'
            }
    
    return datasets


def prepare_all_datasets(dataset_dir: str = 'ml/dataset') -> list:
    """Prepare all found datasets"""
    datasets = find_datasets(dataset_dir)
    prepared_files = []
    
    if not datasets:
        logger.warning("No datasets found in ml/dataset/")
        return prepared_files
    
    logger.info(f"Found {len(datasets)} dataset(s) to prepare")
    
    for filename, info in datasets.items():
        input_file = info['path']
        output_file = input_file.replace('.csv', '_prepared.csv')
        
        logger.info(f"\nPreparing: {filename}")
        logger.info(f"  Type: {info['type']}")
        logger.info(f"  Input: {input_file}")
        logger.info(f"  Output: {output_file}")
        
        success = run_command([
            sys.executable, 'ml/prepare_dataset.py',
            '-i', input_file,
            '-o', output_file,
            '-t', info['type']
        ], f"Preparing {filename}")
        
        if success and os.path.exists(output_file):
            prepared_files.append(output_file)
            logger.info(f"✓ Prepared: {output_file}")
        else:
            logger.error(f"✗ Failed to prepare: {filename}")
    
    return prepared_files


def combine_datasets(prepared_files: list, output_file: str = 'ml/dataset/combined_prepared.csv') -> str:
    """Combine multiple prepared datasets"""
    if len(prepared_files) == 0:
        logger.warning("No prepared datasets to combine")
        return None
    
    if len(prepared_files) == 1:
        logger.info("Only one dataset, no need to combine")
        return prepared_files[0]
    
    logger.info(f"Combining {len(prepared_files)} datasets...")
    
    try:
        import pandas as pd
        
        dataframes = []
        for file in prepared_files:
            df = pd.read_csv(file)
            logger.info(f"  Loaded {len(df)} records from {file}")
            dataframes.append(df)
        
        combined = pd.concat(dataframes, ignore_index=True)
        combined.to_csv(output_file, index=False)
        
        logger.info(f"✓ Combined dataset: {len(combined)} records")
        logger.info(f"  Saved to: {output_file}")
        
        return output_file
    except Exception as e:
        logger.error(f"Error combining datasets: {e}")
        return None


def train_models(data_file: str, output_dir: str = 'ml/models', use_synthetic: bool = True) -> bool:
    """Train ML models"""
    logger.info(f"\nTraining models with data: {data_file}")
    
    cmd = [
        sys.executable, 'ml/train.py',
        '--data-source', 'file',
        '--data-file', data_file,
        '--output-dir', output_dir
    ]
    
    if use_synthetic:
        cmd.append('--use-synthetic')
    
    return run_command(cmd, "Training ML Models")


def evaluate_models(models_dir: str = 'ml/models', 
                   test_data: str = None,
                   output_dir: str = 'ml/evaluation_results') -> bool:
    """Evaluate trained models"""
    if not test_data:
        logger.warning("No test data provided, skipping evaluation")
        return False
    
    logger.info(f"\nEvaluating models with test data: {test_data}")
    
    cmd = [
        sys.executable, 'ml/evaluate_models.py',
        '--models-dir', models_dir,
        '--test-data', test_data,
        '--output-dir', output_dir
    ]
    
    return run_command(cmd, "Evaluating Models")


def main():
    parser = argparse.ArgumentParser(
        description='Quick Start ML Pipeline - Automates dataset prep, training, and evaluation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Auto-detect and process all datasets
  python ml/quick_start_ml.py --auto
  
  # Process specific dataset
  python ml/quick_start_ml.py --dataset ml/dataset/insider_threat_dataset.csv
  
  # Full pipeline with evaluation
  python ml/quick_start_ml.py --auto --evaluate
  
  # Skip dataset preparation (use existing prepared data)
  python ml/quick_start_ml.py --train-only --data-file ml/dataset/prepared_combined.csv
        """
    )
    
    parser.add_argument('--auto', action='store_true',
                       help='Auto-detect and prepare all datasets in ml/dataset/')
    parser.add_argument('--dataset', type=str,
                       help='Specific dataset file to process')
    parser.add_argument('--data-file', type=str,
                       help='Use existing prepared dataset file (skip preparation)')
    parser.add_argument('--train-only', action='store_true',
                       help='Only train models (skip dataset preparation)')
    parser.add_argument('--evaluate', action='store_true',
                       help='Run evaluation after training')
    parser.add_argument('--models-dir', type=str, default='ml/models',
                       help='Directory for trained models')
    parser.add_argument('--output-dir', type=str, default='ml/evaluation_results',
                       help='Directory for evaluation results')
    parser.add_argument('--no-synthetic', action='store_true',
                       help='Do not use synthetic data augmentation')
    parser.add_argument('--test-split', type=float, default=0.2,
                       help='Test split ratio for evaluation (default: 0.2)')
    
    args = parser.parse_args()
    
    logger.info("=" * 60)
    logger.info("ML Pipeline Quick Start")
    logger.info("=" * 60)
    
    # Step 1: Prepare datasets
    prepared_data_file = None
    
    if not args.train_only:
        if args.auto:
            # Auto-detect and prepare all datasets
            logger.info("\n[Step 1/4] Auto-detecting and preparing datasets...")
            prepared_files = prepare_all_datasets()
            
            if prepared_files:
                # Combine datasets
                logger.info("\n[Step 2/4] Combining prepared datasets...")
                prepared_data_file = combine_datasets(prepared_files)
            else:
                logger.error("No datasets were prepared successfully")
                return 1
        
        elif args.dataset:
            # Prepare specific dataset
            logger.info(f"\n[Step 1/4] Preparing dataset: {args.dataset}")
            
            # Detect type
            dataset_type = 'auto'
            if 'insider' in args.dataset.lower() or 'threat' in args.dataset.lower():
                dataset_type = 'insider_threat'
            elif 'linux' in args.dataset.lower() or 'log' in args.dataset.lower():
                dataset_type = 'linux_log'
            
            output_file = args.dataset.replace('.csv', '_prepared.csv')
            
            success = run_command([
                sys.executable, 'ml/prepare_dataset.py',
                '-i', args.dataset,
                '-o', output_file,
                '-t', dataset_type
            ], f"Preparing {args.dataset}")
            
            if success and os.path.exists(output_file):
                prepared_data_file = output_file
            else:
                logger.error("Dataset preparation failed")
                return 1
        
        elif args.data_file:
            # Use existing prepared file
            if os.path.exists(args.data_file):
                prepared_data_file = args.data_file
                logger.info(f"Using existing prepared dataset: {prepared_data_file}")
            else:
                logger.error(f"File not found: {args.data_file}")
                return 1
        
        else:
            logger.error("Please specify --auto, --dataset, or --data-file")
            return 1
    
    else:
        # Train only mode
        if args.data_file:
            prepared_data_file = args.data_file
        else:
            # Try to find prepared dataset
            combined_file = 'ml/dataset/combined_prepared.csv'
            if os.path.exists(combined_file):
                prepared_data_file = combined_file
                logger.info(f"Using existing prepared dataset: {prepared_data_file}")
            else:
                logger.error("No prepared dataset found. Use --data-file or run preparation first.")
                return 1
    
    # Step 2: Train models
    if prepared_data_file:
        logger.info(f"\n[Step 3/4] Training models...")
        success = train_models(
            data_file=prepared_data_file,
            output_dir=args.models_dir,
            use_synthetic=not args.no_synthetic
        )
        
        if not success:
            logger.error("Model training failed")
            return 1
        
        logger.info("✓ Models trained successfully!")
    
    # Step 3: Evaluate models
    if args.evaluate and prepared_data_file:
        logger.info(f"\n[Step 4/4] Evaluating models...")
        
        # Use train-test split for evaluation
        success = evaluate_models(
            models_dir=args.models_dir,
            test_data=prepared_data_file,
            output_dir=args.output_dir
        )
        
        if success:
            logger.info("✓ Evaluation completed!")
        else:
            logger.warning("Evaluation had issues, but models are trained")
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("PIPELINE SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Prepared Dataset: {prepared_data_file}")
    logger.info(f"Models Directory: {args.models_dir}")
    
    if os.path.exists(args.models_dir):
        model_files = [f for f in os.listdir(args.models_dir) if f.endswith('.pkl')]
        logger.info(f"Trained Models: {len(model_files)}")
        for model_file in model_files:
            logger.info(f"  - {model_file}")
    
    if args.evaluate and os.path.exists(args.output_dir):
        logger.info(f"Evaluation Results: {args.output_dir}")
    
    logger.info("\n✓ ML Pipeline completed successfully!")
    logger.info("\nNext steps:")
    logger.info("  1. Review evaluation results in ml/evaluation_results/")
    logger.info("  2. Use models for predictions: python ml/predict.py")
    logger.info("  3. Integrate with Flask API for real-time predictions")
    logger.info("=" * 60)
    
    return 0


if __name__ == "__main__":
    exit(main())

