"""
VideoTimelineAgent
Builds a per-shift timeline of cashier and drawer events from raw POS data.
Detects: cash_drawer_no_sale, txn_outside_shift.
"""
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Dict, Any
from src.config import settings

logger = logging.getLogger("posrecon.video_timeline")

NO_SALE_WINDOW_SEC = 60


class VideoTimelineAgent:
    NAME = "VideoTimelineAgent"

    def analyze(self, shift: Dict, transactions: List[Dict]) -> Dict[str, Any]:
        opened_at = shift.get("opened_at")
        closed_at = shift.get("closed_at") or datetime.utcnow()
        cashier_ref = shift.get("cashier_ref")

        events = []
        breaks = []

        # Build event timeline
        for txn in transactions:
            ts = txn.get("timestamp")
            if isinstance(ts, str):
                ts = datetime.fromisoformat(ts)

            # Detect transaction outside shift window
            if ts < opened_at - timedelta(minutes=5) or ts > closed_at + timedelta(minutes=5):
                breaks.append({
                    "break_type": "txn_outside_shift",
                    "severity": "high",
                    "description": f"Transaction {txn.get('receipt_ref')} at {ts} is outside shift window {opened_at}–{closed_at}",
                    "event_timestamp": ts.isoformat() if ts else None,
                    "cashier_ref": cashier_ref,
                    "terminal_ref": txn.get("terminal_ref"),
                    "amount": str(txn.get("receipt_total", 0)),
                    "transaction_ref": txn.get("receipt_ref"),
                })

            # Drawer open events with no corresponding sale
            if txn.get("event_type") == "drawer_open" and not txn.get("receipt_ref"):
                # Check if any sale within NO_SALE_WINDOW_SEC seconds
                nearby_sales = [
                    t for t in transactions
                    if t.get("event_type") == "sale_complete"
                    and t.get("timestamp")
                    and abs((t["timestamp"] - ts).total_seconds()) <= NO_SALE_WINDOW_SEC
                ]
                if not nearby_sales:
                    breaks.append({
                        "break_type": "cash_drawer_no_sale",
                        "severity": "high",
                        "description": f"Cash drawer opened at {ts} with no sale within ±{NO_SALE_WINDOW_SEC}s",
                        "event_timestamp": ts.isoformat() if ts else None,
                        "cashier_ref": cashier_ref,
                        "terminal_ref": txn.get("terminal_ref"),
                        "amount": None,
                    })

            events.append({
                "timestamp": ts.isoformat() if ts else None,
                "event_type": txn.get("event_type"),
                "receipt_ref": txn.get("receipt_ref"),
                "amount": str(txn.get("receipt_total", 0)),
            })

        logger.info(f"VideoTimelineAgent: {len(events)} events, {len(breaks)} breaks")
        return {"events": events, "breaks": breaks, "agent": self.NAME}
