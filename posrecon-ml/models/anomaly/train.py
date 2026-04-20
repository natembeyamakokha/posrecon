"""
Train IsolationForest anomaly detector and export to ONNX.
Usage:
  pip install scikit-learn skl2onnx onnx pandas numpy
  python models/anomaly/train.py \
      --data ../../data/processed/transactions.csv \
      --output anomaly_v1.onnx \
      --contamination 0.05
"""
import argparse, json
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

FEATURES = [
    "amount_kes", "hour_of_day", "day_of_week", "cashier_shift_minutes",
    "cashier_txn_count_today", "cashier_avg_amount_7d", "amount_vs_avg_ratio",
    "time_since_last_txn_sec", "void_count_last_hour", "cash_drawer_opens_no_sale",
    "mpesa_failure_rate_today", "is_shift_start_30min", "is_shift_end_30min",
]


def train(data_path: str, output_path: str, contamination: float = 0.05):
    print(f"Loading data: {data_path}")
    df = pd.read_csv(data_path)

    # Keep only feature columns that exist
    available = [f for f in FEATURES if f in df.columns]
    X = df[available].fillna(0).values.astype(np.float32)
    print(f"Training on {len(X)} samples, {len(available)} features")

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("model", IsolationForest(
            n_estimators=200,
            contamination=contamination,
            random_state=42,
            n_jobs=-1,
        )),
    ])
    pipeline.fit(X)

    # Score distribution
    scores = pipeline.decision_function(X)
    print(f"Score stats: min={scores.min():.3f} mean={scores.mean():.3f} max={scores.max():.3f}")
    anomaly_count = (pipeline.predict(X) == -1).sum()
    print(f"Anomalies detected: {anomaly_count} / {len(X)} ({100*anomaly_count/len(X):.1f}%)")

    # Export to ONNX
    try:
        from skl2onnx import convert_sklearn
        from skl2onnx.common.data_types import FloatTensorType
        initial_type = [("float_input", FloatTensorType([None, len(available)]))]
        onnx_model = convert_sklearn(pipeline, initial_types=initial_type)
        with open(output_path, "wb") as f:
            f.write(onnx_model.SerializeToString())
        print(f"Saved ONNX model: {output_path}")
    except ImportError:
        print("skl2onnx not installed — saving as joblib instead")
        import joblib
        joblib.dump(pipeline, output_path.replace(".onnx", ".joblib"))

    # Save feature list
    meta_path = output_path.replace(".onnx", "_meta.json")
    with open(meta_path, "w") as f:
        json.dump({"features": available, "contamination": contamination}, f)
    print(f"Saved metadata: {meta_path}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data",          required=True)
    p.add_argument("--output",        default="anomaly_v1.onnx")
    p.add_argument("--contamination", type=float, default=0.05)
    args = p.parse_args()
    train(args.data, args.output, args.contamination)
