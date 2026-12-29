import json
import os
import sys
from datetime import datetime, timezone
import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from ml.feature_engineering.preprocessor import build_preprocessor, engineer_features


def generate_synthetic_training_data(n_samples: int = 5000, fraud_ratio: float = 0.04, seed: int = 42) -> pd.DataFrame:
    """
    Generate a reproducible synthetic financial transaction dataset for training & demonstration.
    NOTE: Synthetic data modeled after PaySim/Credit Card Fraud distributions.
    """
    rng = np.random.default_rng(seed)
    n_fraud = int(n_samples * fraud_ratio)
    n_legit = n_samples - n_fraud

    legit = pd.DataFrame({
        "amount": rng.lognormal(mean=4.2, sigma=0.9, size=n_legit).round(2),
        "transaction_type": rng.choice(["Purchase", "Transfer", "Withdrawal", "Subscription"], size=n_legit, p=[0.6, 0.2, 0.1, 0.1]),
        "merchant_category": rng.choice(["Retail", "Dining", "Travel", "Digital Media", "ATM"], size=n_legit, p=[0.35, 0.25, 0.15, 0.15, 0.10]),
        "payment_method": rng.choice(["Credit Card", "Debit Card", "Online Banking"], size=n_legit, p=[0.5, 0.35, 0.15]),
        "hour": rng.integers(7, 23, size=n_legit),
        "day_offset": rng.integers(0, 30, size=n_legit),
        "is_fraud": 0,
    })

    fraud = pd.DataFrame({
        "amount": rng.lognormal(mean=7.6, sigma=0.8, size=n_fraud).round(2),
        "transaction_type": rng.choice(["Wire Transfer", "Transfer", "Purchase"], size=n_fraud, p=[0.5, 0.3, 0.2]),
        "merchant_category": rng.choice(["Financial Services", "Cryptocurrency", "Luxury Goods", "Retail"], size=n_fraud, p=[0.35, 0.35, 0.2, 0.1]),
        "payment_method": rng.choice(["Wire", "Online Banking", "Credit Card"], size=n_fraud, p=[0.45, 0.35, 0.2]),
        "hour": rng.choice([0, 1, 2, 3, 4, 23], size=n_fraud),
        "day_offset": rng.integers(0, 30, size=n_fraud),
        "is_fraud": 1,
    })

    df = pd.concat([legit, fraud], ignore_index=True).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    base_ts = pd.Timestamp("2026-11-01T00:00:00Z")
    df["timestamp"] = [base_ts + pd.Timedelta(days=int(d), hours=int(h)) for d, h in zip(df["day_offset"], df["hour"])]
    return df


def evaluate_model(y_true, y_prob, threshold: float = 0.5) -> dict:
    y_pred = (y_prob >= threshold).astype(int)
    return {
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }


def train_and_save_models(output_dir: str = "ml/saved_models"):
    os.makedirs(output_dir, exist_ok=True)
    df = generate_synthetic_training_data()
    X_raw = engineer_features(df)
    y = df["is_fraud"].values

    # Stratified Train / Val / Test split (70 / 15 / 15) - no data leakage
    X_train_raw, X_temp_raw, y_train, y_temp = train_test_split(
        X_raw, y, test_size=0.30, stratify=y, random_state=42
    )
    X_val_raw, X_test_raw, y_val, y_test = train_test_split(
        X_temp_raw, y_temp, test_size=0.50, stratify=y_temp, random_state=42
    )

    preprocessor = build_preprocessor()
    X_train = preprocessor.fit_transform(X_train_raw)
    X_val = preprocessor.transform(X_val_raw)
    X_test = preprocessor.transform(X_test_raw)
    feature_names = preprocessor.get_feature_names_out().tolist()

    # Handle class imbalance with SMOTE on training set only
    smote = SMOTE(random_state=42)
    X_train_res, y_train_res = smote.fit_resample(X_train, y_train)

    models = {
        "logistic_regression": LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
        "random_forest": RandomForestClassifier(n_estimators=150, max_depth=10, class_weight="balanced", random_state=42, n_jobs=-1),
        "xgboost": XGBClassifier(
            n_estimators=150,
            max_depth=5,
            learning_rate=0.08,
            eval_metric="logloss",
            random_state=42,
        ),
    }

    evaluations = {}
    best_model_name = None
    best_pr_auc = -1.0

    for name, model in models.items():
        model.fit(X_train_res, y_train_res)
        val_probs = model.predict_proba(X_val)[:, 1]
        test_probs = model.predict_proba(X_test)[:, 1]
        val_metrics = evaluate_model(y_val, val_probs)
        test_metrics = evaluate_model(y_test, test_probs)
        evaluations[name] = {"validation": val_metrics, "test": test_metrics}
        joblib.dump(model, os.path.join(output_dir, f"{name}.joblib"))

        if val_metrics["pr_auc"] > best_pr_auc:
            best_pr_auc = val_metrics["pr_auc"]
            best_model_name = name

    # Model D: Isolation Forest (unsupervised anomaly detection on legitimate/all training data)
    iso_forest = IsolationForest(contamination=0.04, random_state=42, n_jobs=-1)
    iso_forest.fit(X_train)
    joblib.dump(iso_forest, os.path.join(output_dir, "isolation_forest.joblib"))
    joblib.dump(preprocessor, os.path.join(output_dir, "preprocessor.joblib"))

    registry = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "best_model": best_model_name,
        "feature_names": feature_names,
        "evaluations": evaluations,
    }
    with open(os.path.join(output_dir, "model_registry.json"), "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2)

    print(f"Training complete. Best model: {best_model_name} (Val PR-AUC: {best_pr_auc})")
    return registry


if __name__ == "__main__":
    train_and_save_models()
