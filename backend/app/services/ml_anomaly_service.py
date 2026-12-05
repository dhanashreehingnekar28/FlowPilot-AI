from typing import Any, Dict, List
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler


def detect_statistical_anomalies(
    df: pd.DataFrame,
    column_types: Dict[str, str],
    contamination: float = 0.05,
) -> Dict[str, Any]:
    if len(df) < 15:
        return {
            "executed": False,
            "skipped_reason": f"Insufficient records ({len(df)} rows). At least 15 rows are required for Isolation Forest.",
            "anomalies": [],
            "features_used": [],
        }

    numeric_cols: List[str] = []
    for col, ctype in column_types.items():
        if ctype == "numeric" and col in df.columns:
            converted = pd.to_numeric(df[col], errors="coerce")
            if converted.notna().sum() >= 10 and converted.nunique(dropna=True) > 1:
                numeric_cols.append(col)

    if not numeric_cols:
        return {
            "executed": False,
            "skipped_reason": "No suitable numerical columns with sufficient variance were found for ML anomaly detection.",
            "anomalies": [],
            "features_used": [],
        }

    numeric_df = df[numeric_cols].apply(pd.to_numeric, errors="coerce")
    imputer = SimpleImputer(strategy="median")
    imputed = imputer.fit_transform(numeric_df)

    scaler = StandardScaler()
    scaled = scaler.fit_transform(imputed)

    model = IsolationForest(
        contamination=min(max(contamination, 0.01), 0.3),
        random_state=42,
        n_estimators=100,
    )
    preds = model.fit_predict(scaled)
    scores = model.decision_function(scaled)

    anomalies: List[Dict[str, Any]] = []
    for idx, (pred, score) in enumerate(zip(preds, scores)):
        if pred == -1:
            row_num = int(df.index[idx]) + 2
            row_vals = {
                col: (None if pd.isna(numeric_df.iloc[idx][col]) else float(numeric_df.iloc[idx][col]))
                for col in numeric_cols
            }
            anomalies.append(
                {
                    "row_number": row_num,
                    "column_name": ", ".join(numeric_cols[:3]),
                    "actual_value": str(row_vals)[:120],
                    "exception_type": "Statistical Anomaly (ML)",
                    "category": "Statistical Anomaly",
                    "severity": "Informational",
                    "explanation": (
                        f"Row {row_num} exhibits unusual numerical values across [{', '.join(numeric_cols)}] "
                        f"(Isolation Forest score: {score:.4f}). This is a statistical outlier, not a confirmed error."
                    ),
                    "recommended_action": "Review the record to confirm whether the unusual values are valid.",
                    "is_ml_anomaly": True,
                    "anomaly_score": round(float(score), 4),
                }
            )

    return {
        "executed": True,
        "skipped_reason": None,
        "anomalies": anomalies,
        "features_used": numeric_cols,
    }
