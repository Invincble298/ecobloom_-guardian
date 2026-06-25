# =============================================================
# EcoBloom Guardian — Data Preprocessing Pipeline
# File: backend/ml/preprocess.py
# Purpose: Clean raw Kaggle data, engineer HAB-relevant features,
#          and produce a train-ready dataset
# =============================================================

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import joblib
import os

# ------------------------------------------------------------------
# STEP 1 — LOAD RAW DATA
# ------------------------------------------------------------------
# We use a path relative to the project root.
# os.path.join handles Windows backslashes and Mac/Linux slashes
# automatically — never hardcode slashes.

RAW_DATA_PATH = os.path.join("backend", "ml", "data", "water_potability.csv")
PROCESSED_DATA_PATH = os.path.join("backend", "ml", "data", "processed_hab_data.csv")
SCALER_PATH = os.path.join("backend", "ml", "saved_models", "scaler.pkl")

def load_data(path):
    """
    Load the raw CSV file into a pandas DataFrame.
    A DataFrame is like an Excel spreadsheet in Python —
    rows are samples, columns are features.
    """
    print(f"[1/6] Loading data from: {path}")
    df = pd.read_csv(path)
    print(f"      Loaded {len(df)} rows and {len(df.columns)} columns")
    return df


# ------------------------------------------------------------------
# STEP 2 — HANDLE MISSING VALUES
# ------------------------------------------------------------------
# We saw 3 columns with missing values: ph (491), Sulfate (781),
# Trihalomethanes (162).
# Strategy: fill with the MEDIAN of each column.
# Why median and not mean?
# Mean is pulled by extreme outliers (e.g. ph=14 skews the average up).
# Median is the middle value — more robust and honest.

def handle_missing_values(df):
    """
    Fill missing values using column medians.
    """
    print("[2/6] Handling missing values...")

    cols_with_missing = df.columns[df.isnull().any()].tolist()
    print(f"      Columns with missing values: {cols_with_missing}")

    for col in cols_with_missing:
        median_val = df[col].median()
        missing_count = df[col].isnull().sum()
        df[col] = df[col].fillna(median_val)
        print(f"      Filled '{col}': {missing_count} values → median={median_val:.4f}")

    # Confirm no more missing values
    assert df.isnull().sum().sum() == 0, "ERROR: Still have missing values!"
    print("      No missing values remaining ✓")
    return df


# ------------------------------------------------------------------
# STEP 3 — REMOVE OUTLIERS
# ------------------------------------------------------------------
# Outliers are extreme values that confuse the model.
# Example: ph=0 or ph=14 are physically impossible in natural water.
# We use the IQR method (Interquartile Range):
#   - IQR = 75th percentile minus 25th percentile
#   - Anything below Q1 - 1.5*IQR or above Q3 + 1.5*IQR is an outlier
# We CLIP outliers (bring them to the boundary) rather than DELETE rows
# — we can't afford to lose too many samples.

def remove_outliers(df, feature_cols):
    """
    Clip outliers in numeric feature columns using the IQR method.
    feature_cols: list of column names to check
    """
    print("[3/6] Clipping outliers...")
    for col in feature_cols:
        Q1 = df[col].quantile(0.25)   # 25th percentile
        Q3 = df[col].quantile(0.75)   # 75th percentile
        IQR = Q3 - Q1                  # interquartile range

        lower = Q1 - 1.5 * IQR        # lower fence
        upper = Q3 + 1.5 * IQR        # upper fence

        # Count how many values fall outside the fences
        outlier_count = ((df[col] < lower) | (df[col] > upper)).sum()

        # clip() replaces values below lower with lower,
        # and values above upper with upper
        df[col] = df[col].clip(lower=lower, upper=upper)

        if outlier_count > 0:
            print(f"      '{col}': clipped {outlier_count} outliers "
                  f"[{lower:.2f} – {upper:.2f}]")

    print("      Outlier clipping complete ✓")
    return df


# ------------------------------------------------------------------
# STEP 4 — ENGINEER HAB TARGET COLUMN
# ------------------------------------------------------------------
# The Kaggle dataset has 'Potability' (safe to drink: 0 or 1).
# We need 'bloom_risk' (algal bloom likely: 0 or 1).
#
# We create bloom_risk using domain knowledge thresholds:
# Algal blooms are driven by:
#   - High organic carbon (feeds algae)
#   - High turbidity (algae makes water cloudy)
#   - Low/mid pH drifting above 7.5 (algae raises pH)
#   - High total dissolved solids (nutrient overload)
#
# This is called "knowledge-based label engineering" —
# common in biology/environmental ML when perfect labels don't exist.

def engineer_target(df):
    """
    Create 'bloom_risk' binary label from water quality thresholds.
    1 = bloom likely, 0 = bloom unlikely
    """
    print("[4/6] Engineering HAB target column 'bloom_risk'...")

    # Each condition below reflects a real HAB risk factor
    condition = (
        (df['Organic_carbon'] > df['Organic_carbon'].quantile(0.60)) &
        # Top 40% organic carbon → high nutrient load

        (df['Turbidity'] > df['Turbidity'].quantile(0.55)) &
        # Top 45% turbidity → algae clouding water

        (df['ph'] > 7.0) &
        # Slightly alkaline water favours cyanobacteria (blue-green algae)

        (df['Solids'] > df['Solids'].quantile(0.50))
        # Above-median dissolved solids → excess nutrients
    )

    df['bloom_risk'] = condition.astype(int)
    # astype(int) converts True/False to 1/0

    bloom_count = df['bloom_risk'].sum()
    no_bloom_count = (df['bloom_risk'] == 0).sum()
    print(f"      Bloom cases (1): {bloom_count} "
          f"({bloom_count/len(df)*100:.1f}%)")
    print(f"      No bloom cases (0): {no_bloom_count} "
          f"({no_bloom_count/len(df)*100:.1f}%)")

    # Drop the original Potability column — we're not predicting that anymore
    df = df.drop(columns=['Potability'])
    print("      Dropped original 'Potability' column ✓")
    return df


# ------------------------------------------------------------------
# STEP 5 — SELECT FEATURES AND NORMALISE
# ------------------------------------------------------------------
# We keep only the columns that are scientifically relevant to HAB.
# We drop Chloramines and Trihalomethanes — these are water treatment
# chemicals with no connection to algal bloom dynamics.
#
# Normalisation (StandardScaler):
# Transforms each column so mean=0 and std=1.
# Why? XGBoost doesn't strictly need it, but it helps when we add
# other models later (Logistic Regression, SVM need it badly).
# It also makes features comparable — pH (0–14) vs Solids (300–60000)
# are wildly different scales; scaling makes them equal in the model's eyes.

FEATURE_COLS = [
    'ph',
    'Hardness',
    'Solids',
    'Conductivity',
    'Organic_carbon',
    'Turbidity',
    # Sulfate kept as a minor proxy for mineral load
    'Sulfate',
]
TARGET_COL = 'bloom_risk'

def select_and_scale_features(df):
    """
    Select relevant feature columns, scale them,
    and return X (features) and y (target) arrays.
    Also saves the fitted scaler for use during API inference.
    """
    print("[5/6] Selecting features and scaling...")

    X = df[FEATURE_COLS].copy()
    y = df[TARGET_COL].copy()

    print(f"      Features selected: {FEATURE_COLS}")
    print(f"      Target column: {TARGET_COL}")

    # Fit the scaler on X — this learns the mean and std of each column
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    # fit_transform does two things at once:
    #   fit   → learn mean and std from data
    #   transform → apply (value - mean) / std to every value

    # Convert back to DataFrame so column names are preserved
    X_scaled = pd.DataFrame(X_scaled, columns=FEATURE_COLS)

    # CRITICAL: Save the scaler now.
    # When a user sends live data to our API, we must scale it
    # the SAME way we scaled training data. We use this saved scaler.
    os.makedirs(os.path.dirname(SCALER_PATH), exist_ok=True)
    joblib.dump(scaler, SCALER_PATH)
    print(f"      Scaler saved to: {SCALER_PATH} ✓")

    return X_scaled, y


# ------------------------------------------------------------------
# STEP 6 — TRAIN / TEST SPLIT
# ------------------------------------------------------------------
# We split data into:
#   - Training set (80%): model learns from this
#   - Test set (20%): we evaluate on this — model has NEVER seen it
#
# stratify=y means we preserve the bloom/no-bloom ratio in both splits.
# Without stratify, you might get a test set with almost no bloom cases!
# random_state=42 means the split is reproducible — every team member
# gets the same split.

def split_data(X, y):
    """
    Split into train and test sets with stratification.
    """
    print("[6/6] Splitting into train/test sets...")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,        # 20% for testing
        random_state=42,      # reproducible
        stratify=y            # preserve class balance
    )

    print(f"      Training samples: {len(X_train)}")
    print(f"      Test samples:     {len(X_test)}")
    print(f"      Train bloom rate: {y_train.mean()*100:.1f}%")
    print(f"      Test bloom rate:  {y_test.mean()*100:.1f}%")

    return X_train, X_test, y_train, y_test


# ------------------------------------------------------------------
# MAIN — Run the full pipeline
# ------------------------------------------------------------------

def run_preprocessing():
    """
    Runs all 6 steps in order and saves the processed dataset.
    Call this function to execute the full pipeline.
    """
    print("=" * 50)
    print("  EcoBloom — Data Preprocessing Pipeline")
    print("=" * 50)

    df = load_data(RAW_DATA_PATH)
    df = handle_missing_values(df)
    df = remove_outliers(df, FEATURE_COLS + ['Sulfate'])
    df = engineer_target(df)

    X_train, X_test, y_train, y_test = (
        lambda X, y: split_data(X, y)
    )(*select_and_scale_features(df))

    # Save processed data for reference and debugging
    processed = X_train.copy()
    processed[TARGET_COL] = y_train.values
    os.makedirs(os.path.dirname(PROCESSED_DATA_PATH), exist_ok=True)
    processed.to_csv(PROCESSED_DATA_PATH, index=False)
    print(f"\n  Processed data saved to: {PROCESSED_DATA_PATH}")

    print("\n  Preprocessing complete!")
    print("=" * 50)

    # Return everything the training script will need
    return X_train, X_test, y_train, y_test


if __name__ == "__main__":
    # This block only runs when you execute this file directly:
    # python backend/ml/preprocess.py
    # It does NOT run when another file imports this module.
    X_train, X_test, y_train, y_test = run_preprocessing()