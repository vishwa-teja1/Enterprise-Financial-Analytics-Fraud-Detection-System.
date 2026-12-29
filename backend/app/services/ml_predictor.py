import json
import os
import sys
from datetime import datetime, timezone
from typing import Dict, Any, List
import joblib
import numpy as np
import pandas as pd
import shap
from app.core.config import settings

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from ml.feature_engineering.preprocessor import engineer_features

FEATURE_LABELS = {
    "num__amount": "Transaction Amount",
    "num__log_amount": "Log-Scaled Amount",
    "num__hour_of_day": "Hour of Day",
    "num__is_night": "Late-Night Transaction (00:00–05:59)",
    "num__is_weekend": "Weekend Activity",
}


def _humanize_feature(name: str) -> str:
    if name in FEATURE_LABELS:
        return FEATURE_LABELS[name]
    if name.startswith("cat__"):
        parts = name.replace("cat__", "").split("_", 1)
        if len(parts) == 2:
            return f"{parts[0].replace('_', ' ').title()}: {parts[1]}"
    return name


class FraudPredictorService:
    def __init__(self, model_dir: str = None):
        self.model_dir = model_dir or settings.ML_MODEL_DIR
        self.model = None
        self.iso_forest = None
        self.preprocessor = None
        self.registry = None
        self.explainer = None
        self.best_model_name = "xgboost"

    def load(self):
        registry_path = os.path.join(self.model_dir, "model_registry.json")
        if not os.path.exists(registry_path):
            raise FileNotFoundError(
                f"Model registry not found at {registry_path}. Run ml/training/train_models.py first."
            )
        with open(registry_path, "r", encoding="utf-8") as f:
            self.registry = json.load(f)

        self.best_model_name = self.registry["best_model"]
        self.model = joblib.load(os.path.join(self.model_dir, f"{self.best_model_name}.joblib"))
        self.iso_forest = joblib.load(os.path.join(self.model_dir, "isolation_forest.joblib"))
        self.preprocessor = joblib.load(os.path.join(self.model_dir, "preprocessor.joblib"))

        if self.best_model_name in ("xgboost", "random_forest"):
            self.explainer = shap.TreeExplainer(self.model)
        else:
            self.explainer = None

    def classify_risk(self, risk_score: int) -> str:
        if risk_score <= settings.RISK_THRESHOLD_LOW:
            return "Low"
        if risk_score <= settings.RISK_THRESHOLD_MEDIUM:
            return "Medium"
        return "High"

    def predict_transaction(self, txn_dict: Dict[str, Any]) -> Dict[str, Any]:
        if self.model is None:
            self.load()

        df = pd.DataFrame([txn_dict])
        X_raw = engineer_features(df)
        X_proc = self.preprocessor.transform(X_raw)

        prob = float(self.model.predict_proba(X_proc)[0, 1])
        anomaly_raw = float(self.iso_forest.decision_function(X_proc)[0])
        # Combine supervised probability with anomaly signal if needed, keeping primary score from probability
        risk_score = int(np.clip(round(prob * 100), 0, 100))
        risk_class = self.classify_risk(risk_score)

        top_factors: List[Dict[str, Any]] = []
        feature_names = self.registry.get("feature_names", [])

        if self.explainer is not None:
            shap_vals = self.explainer.shap_values(X_proc)
            if isinstance(shap_vals, list):
                vals = shap_vals[1][0]
            elif len(np.shape(shap_vals)) == 3:
                vals = shap_vals[0, :, 1]
            else:
                vals = shap_vals[0]

            paired = [
                {
                    "feature": _humanize_feature(fname),
                    "raw_feature": fname,
                    "contribution": round(float(val), 4),
                    "direction": "increases_risk" if val > 0 else "decreases_risk",
                }
                for fname, val in zip(feature_names, vals)
            ]
            paired.sort(key=lambda x: abs(x["contribution"]), reverse=True)
            top_factors = paired[:5]

        return {
            "fraud_probability": round(prob, 4),
            "risk_score": risk_score,
            "risk_classification": risk_class,
            "anomaly_score": round(anomaly_raw, 4),
            "model_identifier": self.best_model_name,
            "predicted_at": datetime.now(timezone.utc).isoformat(),
            "top_factors": top_factors,
        }


predictor_service = FraudPredictorService()
