"""
Feature engineering pipeline for POSRecon ML models.
Produces a 13-feature vector per transaction.
"""
import numpy as np
import pandas as pd
from datetime import datetime
from typing import List, Dict


FEATURES = [
    "amount_kes",
    "hour_of_day",
    "day_of_week",
    "cashier_shift_minutes",
    "cashier_txn_count_today",
    "cashier_avg_amount_7d",
    "amount_vs_avg_ratio",
    "time_since_last_txn_sec",
    "void_count_last_hour",
    "cash_drawer_opens_no_sale",
    "mpesa_failure_rate_today",
    "is_shift_start_30min",
    "is_shift_end_30min",
]


def build_feature_vector(txn: Dict, context: Dict) -> np.ndarray:
    """
    Build a feature vector for a single transaction.
    context: pre-computed per-cashier rolling stats.
    """
    ts = txn.get("timestamp")
    if isinstance(ts, str):
        ts = datetime.fromisoformat(ts)

    shift_open = context.get("shift_opened_at", ts)
    if isinstance(shift_open, str):
        shift_open = datetime.fromisoformat(shift_open)

    shift_close = context.get("shift_closed_at")
    if isinstance(shift_close, str) and shift_close:
        shift_close = datetime.fromisoformat(shift_close)

    shift_minutes = (ts - shift_open).total_seconds() / 60 if shift_open else 0

    avg_amount = float(context.get("cashier_avg_amount_7d", 1000) or 1000)
    amount = float(txn.get("receipt_total", 0))
    ratio = amount / avg_amount if avg_amount > 0 else 1.0

    is_start = 1 if shift_minutes <= 30 else 0
    is_end = 0
    if shift_close:
        mins_to_close = (shift_close - ts).total_seconds() / 60
        is_end = 1 if mins_to_close <= 30 else 0

    features = [
        amount,
        float(ts.hour if ts else 0),
        float(ts.weekday() if ts else 0),
        float(shift_minutes),
        float(context.get("cashier_txn_count_today", 0)),
        avg_amount,
        ratio,
        float(context.get("time_since_last_txn_sec", 300)),
        float(context.get("void_count_last_hour", 0)),
        float(context.get("cash_drawer_opens_no_sale", 0)),
        float(context.get("mpesa_failure_rate_today", 0)),
        float(is_start),
        float(is_end),
    ]
    return np.array(features, dtype=np.float32)


def build_dataframe(transactions: List[Dict]) -> pd.DataFrame:
    """Build feature matrix from a list of transaction dicts."""
    rows = []
    cashier_stats: Dict[str, Dict] = {}

    for txn in sorted(transactions, key=lambda t: t.get("timestamp", "")):
        cashier = txn.get("cashier_ref", "unknown")
        if cashier not in cashier_stats:
            cashier_stats[cashier] = {
                "txn_count": 0,
                "amounts": [],
                "last_ts": None,
                "void_count": 0,
            }
        stats = cashier_stats[cashier]

        context = {
            "cashier_txn_count_today": stats["txn_count"],
            "cashier_avg_amount_7d": np.mean(stats["amounts"][-50:]) if stats["amounts"] else 1000,
            "time_since_last_txn_sec": (
                (datetime.fromisoformat(str(txn["timestamp"])) - stats["last_ts"]).total_seconds()
                if stats["last_ts"] else 300
            ),
            "void_count_last_hour": stats["void_count"],
            "cash_drawer_opens_no_sale": 0,
            "mpesa_failure_rate_today": 0,
            "shift_opened_at": txn.get("shift_opened_at", txn.get("timestamp")),
        }

        vec = build_feature_vector(txn, context)
        rows.append(vec)

        # Update rolling stats
        stats["txn_count"] += 1
        stats["amounts"].append(float(txn.get("receipt_total", 0)))
        stats["last_ts"] = datetime.fromisoformat(str(txn["timestamp"]))
        if txn.get("is_void"):
            stats["void_count"] += 1

    return pd.DataFrame(rows, columns=FEATURES)
