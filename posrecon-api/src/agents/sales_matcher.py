"""
SalesMatcherAgent
Matches POS line items against receipt totals.
Detects: receipt_total_mismatch, item_void_after_payment, price_override_no_approval.
"""
import logging
from decimal import Decimal
from typing import List, Dict, Any

logger = logging.getLogger("posrecon.sales_matcher")

TOLERANCE = Decimal("0.50")  # 50 cents tolerance on receipt total


class SalesMatcherAgent:
    NAME = "SalesMatcherAgent"

    def analyze(self, transactions: List[Dict]) -> Dict[str, Any]:
        breaks = []
        matched = 0

        for txn in transactions:
            if txn.get("event_type") != "sale_complete":
                continue

            items = txn.get("items", [])
            receipt_total = Decimal(str(txn.get("receipt_total", 0)))

            # Check item total vs receipt total
            if items:
                item_total = sum(Decimal(str(i.get("total", 0))) for i in items)
                diff = abs(item_total - receipt_total)
                if diff > TOLERANCE:
                    breaks.append({
                        "break_type": "receipt_total_mismatch",
                        "severity": self._severity(diff),
                        "description": (f"Items sum {item_total} KES ≠ receipt total {receipt_total} KES "
                                        f"(diff: {diff} KES)"),
                        "amount": str(diff),
                        "currency": txn.get("currency", "KES"),
                        "cashier_ref": txn.get("cashier_ref"),
                        "terminal_ref": txn.get("terminal_ref"),
                        "transaction_ref": txn.get("receipt_ref"),
                        "event_timestamp": str(txn.get("timestamp", "")),
                    })
                    continue

            # Detect void after payment
            if txn.get("is_void") and txn.get("payment_method") in ("mpesa", "card"):
                breaks.append({
                    "break_type": "item_void_after_payment",
                    "severity": "high",
                    "description": (f"Transaction {txn.get('receipt_ref')} voided after "
                                    f"{txn.get('payment_method')} payment of {receipt_total} KES. "
                                    f"Reason: {txn.get('void_reason', 'not provided')}"),
                    "amount": str(receipt_total),
                    "currency": txn.get("currency", "KES"),
                    "cashier_ref": txn.get("cashier_ref"),
                    "terminal_ref": txn.get("terminal_ref"),
                    "transaction_ref": txn.get("receipt_ref"),
                    "event_timestamp": str(txn.get("timestamp", "")),
                })
                continue

            # Price override without approval
            for item in items:
                if item.get("is_override") and not txn.get("approved_by"):
                    breaks.append({
                        "break_type": "price_override_no_approval",
                        "severity": "medium",
                        "description": (f"Price override on SKU {item.get('sku')} "
                                        f"without manager approval on {txn.get('receipt_ref')}"),
                        "amount": str(item.get("total", 0)),
                        "currency": txn.get("currency", "KES"),
                        "cashier_ref": txn.get("cashier_ref"),
                        "terminal_ref": txn.get("terminal_ref"),
                        "transaction_ref": txn.get("receipt_ref"),
                        "event_timestamp": str(txn.get("timestamp", "")),
                    })
                    break

            matched += 1

        logger.info(f"SalesMatcherAgent: {matched} matched, {len(breaks)} breaks")
        return {"matched": matched, "breaks": breaks, "agent": self.NAME}

    def _severity(self, diff: Decimal) -> str:
        if diff >= Decimal("10000"): return "critical"
        if diff >= Decimal("1000"):  return "high"
        if diff >= Decimal("100"):   return "medium"
        return "low"
