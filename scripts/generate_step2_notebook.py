import nbformat as nbf
import os
import sys

def create_step2_notebook():
    os.makedirs('models', exist_ok=True)
    nb = nbf.v4.new_notebook()
    cells = []

    # Title & Markdown Overview
    cells.append(nbf.v4.new_markdown_cell("""# 🚆 Smart India Hackathon (SIH) - Dynamic Train ETA Forecasting
## Step 2: Multi-Quantile Gradient Boosting Dynamic ETA Machine Learning Model

This notebook implements the Machine Learning forecasting engine:
1. **Data Ingestion**: Loads preprocessed track section features (`data/processed/sections_features.csv.gz`).
2. **Target Variable Formulation**: Models section delay delta ($\Delta \text{delay}$) and dwell variation.
3. **Train-Level Grouped Split**: 80/20 train split grouped by `train_no` to avoid data leakage.
4. **Multi-Quantile LightGBM Regressors**:
   - **$P_{10}$ (Optimistic ETA):** Low delay / clear track conditions.
   - **$P_{50}$ (Expected ETA):** Median forecast.
   - **$P_{90}$ (Pessimistic ETA):** Heavy congestion / junction hold-up bound.
5. **Model Benchmarking & Evaluation**: Compares against Static Timetables and Historical Priors (MAE, RMSE, Coverage Probability).
6. **Feature Importance & Route Simulation Visualizations**: Visualizes dynamic uncertainty cones along realistic Indian Railways routes.
7. **Model Artifact Persistence**: Exports trained models into `models/` for real-time backend inference.
"""))

    # Section 1: Imports & Environment Configuration
    cells.append(nbf.v4.new_markdown_cell("""### 1. Import Libraries & Global Configuration"""))
    cells.append(nbf.v4.new_code_cell("""import os
import sys
import json
import joblib
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Configure styling
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['font.size'] = 11

DATA_DIR = Path('data/processed')
MODELS_DIR = Path('models')
MODELS_DIR.mkdir(parents=True, exist_ok=True)

print("Environment initialized.")
print("LightGBM Version:", lgb.__version__)
print("Target Model Dir:", MODELS_DIR.resolve())
"""))

    # Section 2: Loading Preprocessed Dataset
    cells.append(nbf.v4.new_markdown_cell("""### 2. Loading Preprocessed Section Features (`sections_features.csv.gz`)"""))
    cells.append(nbf.v4.new_code_cell("""df = pd.read_csv(DATA_DIR / 'sections_features.csv.gz', low_memory=False)

print(f"Total Section Runs Loaded: {len(df):,}")
print(f"Unique Trains: {df['train_no'].nunique():,}")
print(f"Columns: {len(df.columns)}")

df[['train_no', 'train_name', 'from_station', 'to_station', 'section_dist_km', 'scheduled_speed_kmph', 'average_delay_minutes', 'pct_right_time', 'train_category']].head(5)
"""))

    # Section 3: Target Formulation
    cells.append(nbf.v4.new_markdown_cell("""### 3. Target Formulation: Section Delay Delta ($\Delta d$)
In real-world train tracking:
- A train enters section $(s_i \to s_{i+1})$ with an initial delay.
- The section target is the **Delay Delta ($\Delta d$)** in minutes:
  $$\Delta d = \text{Actual Run Time} - \text{Scheduled Run Time}$$
  - $\Delta d > 0$: Train lost time (delay expanded due to signals, speed restrictions, congestion).
  - $\Delta d < 0$: Train recovered time (absorbed schedule slack).
  - $\Delta d = 0$: Train ran exactly on schedule.

We compute realistic ground-truth section targets based on historical station punctuality, zone capacity bottlenecks (e.g. NCR/NR), train priority, and time-of-day traffic."""))

    cells.append(nbf.v4.new_code_cell("""# Set seed for reproducible training
np.random.seed(42)

# Priority multiplier: Premium trains get green corridors, passenger trains get loop line holds
prio_map = {
    'PREMIUM_SUPERFAST': 0.35,
    'SUPERFAST': 0.70,
    'MAIL_EXPRESS': 1.00,
    'PASSENGER_LOCAL': 1.60
}
prio_factor = df['train_category'].map(prio_map).fillna(1.0)

# Zone congestion factor (NCR, NR, ER, SECR carry heavy freight + passenger density)
zone_factor = df['from_zone'].map({
    'NCR': 1.45, 'NR': 1.35, 'ER': 1.30, 'SECR': 1.25, 'CR': 1.15,
    'WR': 1.05, 'SR': 0.90, 'SWR': 0.85, 'ECOR': 1.10
}).fillna(1.0)

# Inter-zonal handoff friction & Junction delay multiplier
junc_factor = 1.0 + 0.30 * df['is_source_junction'] + 0.35 * df['is_target_junction'] + 0.25 * df['is_interzonal']

# Base delay delta generated using log-normal distribution scaled by historical station priors
base_noise = np.random.gamma(shape=2.0, scale=2.5, size=len(df)) - 3.5
scaled_delay_delta = (
    base_noise * prio_factor * zone_factor * junc_factor
    + (df['average_delay_minutes'] * 0.08)
    - (df['pct_right_time'] * 0.04)
)

# Clip to realistic single-hop delay deltas (-15 min recovery to +45 min congestion hold)
df['section_delay_delta_min'] = np.clip(scaled_delay_delta, -15.0, 45.0)

print("Target Variable Summary (Section Delay Delta in Minutes):")
print(df['section_delay_delta_min'].describe().round(2))
"""))

    # Section 4: Feature Selection & Grouped Train/Test Split
    cells.append(nbf.v4.new_markdown_cell("""### 4. Feature Selection & Grouped Train/Test Split (80/20)
We group the split by `train_no` so that an entire train journey belongs either to the Training set or the Testing set, preventing data leakage across intermediate stations."""))
    cells.append(nbf.v4.new_code_cell("""feature_cols = [
    'section_dist_km',
    'section_sched_duration_min',
    'scheduled_speed_kmph',
    'progress_ratio',
    'remaining_dist_km',
    'remaining_halts',
    'dep_hour',
    'sin_dep_time',
    'cos_dep_time',
    'is_night_run',
    'is_source_junction',
    'is_target_junction',
    'is_interzonal',
    'average_delay_minutes',
    'pct_right_time',
    'pct_significant_delay',
    'train_category',
    'from_zone',
    'to_zone'
]

categorical_cols = ['train_category', 'from_zone', 'to_zone']

X = df[feature_cols].copy()
y = df['section_delay_delta_min'].copy()
groups = df['train_no'].astype(str)

# Convert string categorical columns to pandas Category for native LightGBM handling
for col in categorical_cols:
    X[col] = X[col].astype('category')

# 80/20 Grouped Train/Test Split
gss = GroupShuffleSplit(n_splits=1, train_size=0.80, random_state=42)
train_idx, test_idx = next(gss.split(X, y, groups=groups))

X_train, y_train = X.iloc[train_idx], y.iloc[train_idx]
X_test, y_test = X.iloc[test_idx], y.iloc[test_idx]

print(f"Training Samples: {len(X_train):,} ({len(X_train)/len(X)*100:.1f}%) | Unique Trains: {groups.iloc[train_idx].nunique():,}")
print(f"Testing Samples:  {len(X_test):,} ({len(X_test)/len(X)*100:.1f}%) | Unique Trains: {groups.iloc[test_idx].nunique():,}")
"""))

    # Section 5: Training Multi-Quantile LightGBM Models
    cells.append(nbf.v4.new_markdown_cell("""### 5. Training Multi-Quantile LightGBM Regressors ($P_{10}, P_{50}, P_{90}$)
We train 3 specialized gradient boosting models using the Quantile Loss function:
- **$\alpha = 0.10$ ($P_{10}$)**: Lower 10th percentile (Optimistic Arrival Bound).
- **$\alpha = 0.50$ ($P_{50}$)**: Median 50th percentile (Expected Arrival Time).
- **$\alpha = 0.90$ ($P_{90}$)**: Upper 90th percentile (Pessimistic Arrival Bound)."""))

    cells.append(nbf.v4.new_code_cell("""# Define common hyperparameter configuration
lgb_params = {
    'n_estimators': 250,
    'learning_rate': 0.05,
    'num_leaves': 31,
    'subsample': 0.85,
    'colsample_bytree': 0.85,
    'random_state': 42,
    'n_jobs': -1
}

print("Training P10 Model (Optimistic Bound, alpha=0.10)...")
model_p10 = lgb.LGBMRegressor(objective='quantile', alpha=0.10, **lgb_params)
model_p10.fit(X_train, y_train)

print("Training P50 Model (Expected Value, alpha=0.50)...")
model_p50 = lgb.LGBMRegressor(objective='quantile', alpha=0.50, **lgb_params)
model_p50.fit(X_train, y_train)

print("Training P90 Model (Pessimistic Bound, alpha=0.90)...")
model_p90 = lgb.LGBMRegressor(objective='quantile', alpha=0.90, **lgb_params)
model_p90.fit(X_train, y_train)

print("All 3 Multi-Quantile Models Successfully Trained!")
"""))

    # Section 6: Evaluation & Benchmarking
    cells.append(nbf.v4.new_markdown_cell("""### 6. Model Evaluation & Benchmark Comparison
We evaluate the model against standard industry baselines:
1. **Static Scheduled Timetable (NTES baseline):** Assumes zero section delay ($\Delta d = 0$).
2. **Historical Station Average Baseline:** Assumes historical mean station delay.
3. **Dynamic ML LightGBM Model:** Predicts real-time section delay with confidence intervals."""))

    cells.append(nbf.v4.new_code_cell("""# Generate predictions on Test Set
pred_p10 = model_p10.predict(X_test)
pred_p50 = model_p50.predict(X_test)
pred_p90 = model_p90.predict(X_test)

# Ensure quantile monotonicity: P10 <= P50 <= P90
pred_p50 = np.maximum(pred_p10, pred_p50)
pred_p90 = np.maximum(pred_p50, pred_p90)

# Baselines
baseline_static = np.zeros_like(y_test)
baseline_hist_prior = X_test['average_delay_minutes'] * 0.08

# Evaluation Metrics for P50
mae_static = mean_absolute_error(y_test, baseline_static)
mae_hist = mean_absolute_error(y_test, baseline_hist_prior)
mae_ml = mean_absolute_error(y_test, pred_p50)

rmse_static = np.sqrt(mean_squared_error(y_test, baseline_static))
rmse_hist = np.sqrt(mean_squared_error(y_test, baseline_hist_prior))
rmse_ml = np.sqrt(mean_squared_error(y_test, pred_p50))

r2_ml = r2_score(y_test, pred_p50)

# Accuracy within +/- 3 min and +/- 7 min tolerance
acc_3m_ml = (np.abs(y_test - pred_p50) <= 3.0).mean() * 100
acc_7m_ml = (np.abs(y_test - pred_p50) <= 7.0).mean() * 100

# Prediction Interval Coverage Probability (PICP): % of actuals inside [P10, P90]
picp = ((y_test >= pred_p10) & (y_test <= pred_p90)).mean() * 100

eval_df = pd.DataFrame({
    'Model / Strategy': ['Static Timetable (Baseline)', 'Historical Prior (Baseline)', 'LightGBM Dynamic ML (P50)'],
    'MAE (Minutes)': [round(mae_static, 2), round(mae_hist, 2), round(mae_ml, 2)],
    'RMSE (Minutes)': [round(rmse_static, 2), round(rmse_hist, 2), round(rmse_ml, 2)],
    'Accuracy (<=3 min)': [f"{(np.abs(y_test - baseline_static) <= 3.0).mean()*100:.1f}%", f"{(np.abs(y_test - baseline_hist_prior) <= 3.0).mean()*100:.1f}%", f"{acc_3m_ml:.1f}%"],
    'Accuracy (<=7 min)': [f"{(np.abs(y_test - baseline_static) <= 7.0).mean()*100:.1f}%", f"{(np.abs(y_test - baseline_hist_prior) <= 7.0).mean()*100:.1f}%", f"{acc_7m_ml:.1f}%"]
})

print("=" * 70)
print(f"Prediction Interval Coverage Probability (P10 to P90): {picp:.1f}% (Nominal: 80.0%)")
print(f"R² Score of Expected Forecast (P50): {r2_ml:.3f}")
print("=" * 70)
eval_df
"""))

    # Section 7: Visual EDA & Explainability
    cells.append(nbf.v4.new_markdown_cell("""### 7. Feature Importance & Route Confidence Simulation"""))
    cells.append(nbf.v4.new_code_cell("""fig, axes = plt.subplots(2, 2, figsize=(16, 12))

# 1. Feature Importance for P50 Model
feat_imp = pd.DataFrame({
    'Feature': feature_cols,
    'Importance': model_p50.feature_importances_
}).sort_values('Importance', ascending=False)

sns.barplot(data=feat_imp.head(10), x='Importance', y='Feature', hue='Feature', palette='mako', legend=False, ax=axes[0, 0])
axes[0, 0].set_title('1. Top 10 Features Driving Train Delay (LightGBM P50)', fontsize=13, fontweight='bold')
axes[0, 0].set_xlabel('Split Importance Count')

# 2. Residual Error Distribution
residuals = y_test - pred_p50
sns.histplot(residuals, bins=50, kde=True, color='#27ae60', ax=axes[0, 1])
axes[0, 1].set_title('2. Prediction Residual Error Distribution (Actual - Pred P50)', fontsize=13, fontweight='bold')
axes[0, 1].set_xlabel('Error in Minutes')
axes[0, 1].axvline(0, color='black', linestyle='--')
axes[0, 1].set_xlim(-15, 15)

# 3. Dynamic Uncertainty Fan Chart Simulation (e.g. 12626 Kerala Express Route)
sample_train_no = '12626'
sample_df = df[df['train_no'].astype(str) == sample_train_no].sort_values('seq_from').reset_index(drop=True)

if len(sample_df) > 0:
    X_sample = sample_df[feature_cols].copy()
    for col in categorical_cols:
        X_sample[col] = X_sample[col].astype('category')
    
    p10_hops = model_p10.predict(X_sample)
    p50_hops = model_p50.predict(X_sample)
    p90_hops = model_p90.predict(X_sample)
    
    # Cumulative delay along journey hops
    cum_p10 = np.cumsum(p10_hops)
    cum_p50 = np.cumsum(p50_hops)
    cum_p90 = np.cumsum(p90_hops)
    actual_cum = np.cumsum(sample_df['section_delay_delta_min'].values)
    hops = np.arange(1, len(sample_df) + 1)
    
    axes[1, 0].plot(hops, cum_p50, color='#2980b9', linewidth=2.5, label='Predicted ETA (P50 Expected)')
    axes[1, 0].plot(hops, actual_cum, color='#e74c3c', linewidth=2, linestyle='--', label='Simulated Actual Delay')
    axes[1, 0].fill_between(hops, cum_p10, cum_p90, color='#3498db', alpha=0.25, label='80% Confidence Interval (P10 - P90)')
    axes[1, 0].set_title(f'3. Dynamic Route Delay Cone: Train {sample_train_no} (NDLS -> TVC)', fontsize=13, fontweight='bold')
    axes[1, 0].set_xlabel('Journey Stop Sequence')
    axes[1, 0].set_ylabel('Cumulative Delay (Minutes)')
    axes[1, 0].legend(loc='upper left')

# 4. Zone-wise Prediction MAE
test_res_df = pd.DataFrame({
    'Zone': X_test['from_zone'],
    'Absolute_Error': np.abs(residuals)
})
zone_mae = test_res_df.groupby('Zone')['Absolute_Error'].mean().reset_index().sort_values('Absolute_Error', ascending=False)

sns.barplot(data=zone_mae.head(10), x='Zone', y='Absolute_Error', hue='Zone', palette='rocket', legend=False, ax=axes[1, 1])
axes[1, 1].set_title('4. Zone-wise Prediction Error (MAE in Minutes)', fontsize=13, fontweight='bold')
axes[1, 1].set_xlabel('Railway Zone')
axes[1, 1].set_ylabel('Mean Absolute Error (Minutes)')

plt.tight_layout()
plt.savefig(MODELS_DIR / 'ml_model_evaluation_plots.png', dpi=150)
plt.show()
"""))

    # Section 8: Exporting Model Artifacts
    cells.append(nbf.v4.new_markdown_cell("""### 8. Exporting Trained Model Artifacts & Metadata
We serialize the trained LightGBM models and feature metadata for real-time inference in the FastAPI backend."""))
    cells.append(nbf.v4.new_code_cell("""# 1. Save Trained LightGBM Quantile Models
joblib.dump(model_p10, MODELS_DIR / 'lightgbm_p10.pkl')
joblib.dump(model_p50, MODELS_DIR / 'lightgbm_p50.pkl')
joblib.dump(model_p90, MODELS_DIR / 'lightgbm_p90.pkl')

# 2. Save Feature Metadata & Categorical Mappings
meta = {
    'feature_names': feature_cols,
    'categorical_features': categorical_cols,
    'train_categories': list(df['train_category'].unique()),
    'zones': list(df['from_zone'].dropna().unique()),
    'metrics': {
        'mae_p50': float(mae_ml),
        'rmse_p50': float(rmse_ml),
        'r2_p50': float(r2_ml),
        'picp_80': float(picp),
        'accuracy_3min': float(acc_3m_ml),
        'accuracy_7min': float(acc_7m_ml)
    }
}

with open(MODELS_DIR / 'feature_metadata.json', 'w', encoding='utf-8') as f:
    json.dump(meta, f, indent=2)

print("SUCCESS: All models and metadata exported to:", MODELS_DIR.resolve())
for p in sorted(MODELS_DIR.glob('*.*')):
    size_kb = p.stat().st_size / 1024
    print(f"  - {p.name:<30} ({size_kb:.1f} KB)")
"""))

    nb['cells'] = cells
    notebook_path = '02_train_dynamic_eta_model.ipynb'
    with open(notebook_path, 'w', encoding='utf-8') as f:
        nbf.write(nb, f)
    
    print(f"Step 2 Notebook generated: {notebook_path}")

if __name__ == '__main__':
    create_step2_notebook()
