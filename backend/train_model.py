"""
PPCAT ML Model Trainer
Trains a separate RandomForestRegressor for cost and duration
for each project type and saves them as .pkl files.
Run this script once: python train_model.py
"""

import pandas as pd
import numpy as np
import joblib
import os
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score

# ── Load dataset ──────────────────────────────────────────────────────────────
df = pd.read_csv('dataset.csv')

# Encode complexity: Low=0, Medium=1, High=2
complexity_map = {'Low': 0, 'Medium': 1, 'High': 2}
df['complexity_enc'] = df['complexity'].map(complexity_map)

# Encode project_size: Small=0, Medium=1, Large=2
size_map = {'Small': 0, 'Medium': 1, 'Large': 2, '0': 0, 0: 0}
df['size_enc'] = df['project_size'].map(size_map).fillna(0).astype(int)

print("Dataset loaded:", len(df), "rows\n")

# ── Feature sets per project type ─────────────────────────────────────────────
# Each type uses only its relevant columns as features
FEATURE_SETS = {
    'software':     ['team_size', 'complexity_enc', 'experience', 'features', 'size_enc'],
    'hardware':     ['team_size', 'complexity_enc', 'material_cost'],
    'construction': ['team_size', 'complexity_enc', 'area', 'material_cost_per_sqft'],
    'research':     ['team_size', 'complexity_enc', 'duration_days', 'tool_cost'],
}

MODELS_DIR = 'models'
os.makedirs(MODELS_DIR, exist_ok=True)

# ── Train one model per project type ──────────────────────────────────────────
for ptype, features in FEATURE_SETS.items():
    subset = df[df['project_type'] == ptype].copy()
    print(f"--- {ptype.upper()} ({len(subset)} samples) ---")

    X = subset[features]
    y_cost = subset['actual_cost']
    y_days = subset['actual_days']

    # Split into train/test
    X_train, X_test, yc_train, yc_test, yd_train, yd_test = train_test_split(
        X, y_cost, y_days, test_size=0.2, random_state=42
    )

    # Convert to numpy to avoid feature name warnings
    X_train_np = X_train.to_numpy()
    X_test_np  = X_test.to_numpy()

    # Train cost model
    cost_model = RandomForestRegressor(n_estimators=100, random_state=42)
    cost_model.fit(X_train_np, yc_train)
    yc_pred = cost_model.predict(X_test_np)
    print(f"  Cost  — MAE: {mean_absolute_error(yc_test, yc_pred):,.0f}  R2: {r2_score(yc_test, yc_pred):.3f}")

    # Train duration model
    days_model = RandomForestRegressor(n_estimators=100, random_state=42)
    days_model.fit(X_train_np, yd_train)
    yd_pred = days_model.predict(X_test_np)
    print(f"  Days  — MAE: {mean_absolute_error(yd_test, yd_pred):.1f}  R2: {r2_score(yd_test, yd_pred):.3f}")

    # Save models and feature list
    joblib.dump(cost_model, f'{MODELS_DIR}/{ptype}_cost.pkl')
    joblib.dump(days_model, f'{MODELS_DIR}/{ptype}_days.pkl')
    joblib.dump(features,   f'{MODELS_DIR}/{ptype}_features.pkl')
    print(f"  Saved to models/{ptype}_cost.pkl and models/{ptype}_days.pkl\n")

print("All models trained and saved.")
