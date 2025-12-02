# Quick Start Guide: Using Your Datasets for ML Training

## 🎯 What You Have

You've placed datasets in `/ml/dataset/`:
- `insider_threat_dataset.csv` - Employee behavior data
- `Linux_2k.log_structured.csv` - Linux authentication logs
- `Linux_2k.log` - Raw log file

## 🚀 Fastest Way to Get Started

### Option 1: Fully Automated (Recommended)

```bash
# This will:
# 1. Auto-detect all datasets
# 2. Prepare them automatically
# 3. Combine them
# 4. Train models
# 5. Evaluate performance

python ml/quick_start_ml.py --auto --evaluate
```

**That's it!** Your models will be trained and ready to use.

---

### Option 2: Step-by-Step (More Control)

#### Step 1: Prepare Your Datasets

```bash
# Prepare insider threat dataset
python ml/prepare_dataset.py \
    -i ml/dataset/insider_threat_dataset.csv \
    -o ml/dataset/prepared_insider_threat.csv \
    -t insider_threat

# Prepare Linux log dataset
python ml/prepare_dataset.py \
    -i ml/dataset/Linux_2k.log_structured.csv \
    -o ml/dataset/prepared_linux_log.csv \
    -t linux_log
```

#### Step 2: Combine Datasets (Optional)

```bash
python -c "
import pandas as pd
df1 = pd.read_csv('ml/dataset/prepared_insider_threat.csv')
df2 = pd.read_csv('ml/dataset/prepared_linux_log.csv')
combined = pd.concat([df1, df2], ignore_index=True)
combined.to_csv('ml/dataset/prepared_combined.csv', index=False)
print(f'Combined: {len(combined)} records')
"
```

#### Step 3: Train Models

```bash
python ml/train.py \
    --data-source file \
    --data-file ml/dataset/prepared_combined.csv \
    --output-dir ml/models \
    --use-synthetic
```

#### Step 4: Evaluate Models

```bash
python ml/evaluate_models.py \
    --models-dir ml/models \
    --test-data ml/dataset/prepared_combined.csv \
    --output-dir ml/evaluation_results
```

#### Step 5: Make Predictions

```bash
python ml/predict.py \
    --models-dir ml/models \
    --input-file ml/dataset/prepared_combined.csv \
    --output-file ml/predictions.csv
```

---

## 📊 What Gets Created

After running the pipeline, you'll have:

```
ml/
├── dataset/
│   ├── prepared_insider_threat.csv      # Prepared insider threat data
│   ├── prepared_linux_log.csv           # Prepared Linux log data
│   └── prepared_combined.csv             # Combined dataset
├── models/
│   ├── anomaly_detector.pkl             # Trained anomaly detection model
│   ├── risk_scorer.pkl                  # Trained risk scoring model
│   └── feature_info.json                # Feature metadata
└── evaluation_results/
    ├── evaluation_results.json          # Evaluation metrics
    └── predictions_with_evaluation.csv  # Predictions with scores
```

---

## 🎓 Understanding the Output

### Model Files

- **`anomaly_detector.pkl`**: Detects unusual patterns (anomalies)
  - Output: `is_anomaly` (0 or 1), `anomaly_score`, `anomaly_probability`
  
- **`risk_scorer.pkl`**: Calculates risk scores (0-100)
  - Output: `risk_score` (0-100), `risk_category` (low/medium/high)

### Evaluation Results

Check `ml/evaluation_results/evaluation_results.json` for:
- Anomaly detection metrics (precision, recall, F1-score)
- Risk scoring metrics (MAE, RMSE, R²)
- Performance statistics

---

## 🔧 Common Issues & Solutions

### Issue: "No datasets found"

**Solution**: Make sure your CSV files are in `ml/dataset/` directory

### Issue: "Dataset preparation failed"

**Solution**: Check that your CSV files have the expected columns. The script will auto-detect format, but you can specify type:
```bash
python ml/prepare_dataset.py -i your_file.csv -o output.csv -t insider_threat
```

### Issue: "Not enough data for training"

**Solution**: Use `--use-synthetic` flag to augment with synthetic data:
```bash
python ml/train.py --data-source file --data-file your_data.csv --use-synthetic
```

### Issue: "Models not found"

**Solution**: Make sure you've run training first:
```bash
python ml/train.py --data-source file --data-file ml/dataset/prepared_combined.csv
```

---

## 📈 Next Steps

1. **Review Evaluation Results**: Check `ml/evaluation_results/` for model performance
2. **Use for Predictions**: Integrate models into your Flask API
3. **Improve Models**: See `ML_EXPERT_GUIDE.md` for advanced techniques
4. **Retrain Regularly**: Update models with new data periodically

---

## 🎯 Quick Reference

| Task | Command |
|------|---------|
| **Auto everything** | `python ml/quick_start_ml.py --auto --evaluate` |
| **Prepare dataset** | `python ml/prepare_dataset.py -i input.csv -o output.csv -t auto` |
| **Train models** | `python ml/train.py --data-source file --data-file data.csv` |
| **Evaluate** | `python ml/evaluate_models.py --test-data data.csv` |
| **Predict** | `python ml/predict.py --input-file data.csv` |

---

## 📚 More Information

- **Quick Start**: This file
- **Expert Guide**: `ML_EXPERT_GUIDE.md` - Advanced ML techniques
- **Full Documentation**: `README.md` - Complete API reference

---

**Ready to start? Run this:**

```bash
python ml/quick_start_ml.py --auto --evaluate
```

Good luck! 🚀

