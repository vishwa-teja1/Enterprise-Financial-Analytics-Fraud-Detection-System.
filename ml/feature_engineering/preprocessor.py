import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder

NUMERIC_FEATURES = ["amount", "log_amount", "hour_of_day", "is_night", "is_weekend"]
CATEGORICAL_FEATURES = ["transaction_type", "merchant_category", "payment_method"]


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create deterministic, leakage-free features from raw transaction fields."""
    out = df.copy()
    out["amount"] = pd.to_numeric(out["amount"], errors="coerce").fillna(0.0).clip(lower=0.01)
    out["log_amount"] = np.log1p(out["amount"])

    ts = pd.to_datetime(out["timestamp"], utc=True, errors="coerce")
    out["hour_of_day"] = ts.dt.hour.fillna(12).astype(int)
    out["is_night"] = out["hour_of_day"].isin([0, 1, 2, 3, 4, 5]).astype(int)
    out["is_weekend"] = ts.dt.dayofweek.fillna(0).isin([5, 6]).astype(int)

    for col in CATEGORICAL_FEATURES:
        out[col] = out[col].fillna("Unknown").astype(str)

    return out[NUMERIC_FEATURES + CATEGORICAL_FEATURES]


def build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )
