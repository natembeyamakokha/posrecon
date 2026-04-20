"""
ONNX inference wrapper for POSRecon ML models.
Used by the API to score transactions in real-time.
"""
import os, json, logging
import numpy as np

logger = logging.getLogger("posrecon.ml.inference")

_sessions = {}


def load_model(model_path: str):
    """Load and cache ONNX session."""
    if model_path in _sessions:
        return _sessions[model_path]
    try:
        import onnxruntime as ort
        sess = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
        _sessions[model_path] = sess
        logger.info(f"Loaded model: {model_path}")
        return sess
    except Exception as e:
        logger.error(f"Model load error: {e}")
        return None


def score_transaction(features: np.ndarray, model_path: str) -> float:
    """
    Score a single feature vector.
    Returns anomaly score in [0, 1] where 1 = most anomalous.
    Returns -1 if model unavailable.
    """
    sess = load_model(model_path)
    if sess is None:
        return -1.0

    try:
        input_name = sess.get_inputs()[0].name
        feat = features.reshape(1, -1).astype(np.float32)
        raw_score = sess.run(None, {input_name: feat})[1][0]  # decision_function output
        # Normalize: IsolationForest scores are typically in [-0.5, 0.5]
        # -score = anomaly score (higher = more anomalous)
        if hasattr(raw_score, "__len__"):
            score = float(-raw_score[0])
        else:
            score = float(-raw_score)
        return max(0.0, min(1.0, (score + 0.5)))
    except Exception as e:
        logger.error(f"Inference error: {e}")
        return -1.0


def is_anomaly(score: float, threshold: float = 0.65) -> bool:
    return score > threshold and score >= 0
