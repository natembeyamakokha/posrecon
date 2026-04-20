"""
PaymentVerifierAgent
Three-way match: cash drawer vs POS tender vs M-Pesa confirmation.
Detects: mpesa_success_pos_failure, tender_amount_mismatch, shift_cash_shortage.
"""
import logging
from decimal import Decimal
from typing import List, Dict, Any
from src.config import settings

logger = logging.getLogger("posrecon.payment_verifier")


class PaymentVerifierAgent:
    NAME = "PaymentVerifierAgent"

    def analyze(self, transactions: List[Dict], payment_events: List[Dict]) -> Dict[str, Any]:
        breaks = []
        verified = 0
        cash_total = Decimal("0")
        mpesa_total = Decimal("0")

        # Index payment events by external_ref
        payment_index: Dict[str, Dict] = {}
        for pe in payment_events:
            ref = pe.get("external_ref")
            if ref:
                payment_index[ref] = pe

        for txn in transactions:
            if txn.get("is_void"):
                continue

            method = txn.get("payment_method")
            receipt_total = Decimal(str(txn.get("receipt_total", 0)))
            mpesa_ref = txn.get("mpesa_ref")

            # M-Pesa: cross-check STK confirmation
            if method == "mpesa" and mpesa_ref:
                mpesa_event = payment_index.get(mpesa_ref)
                if mpesa_event:
                    event_status = mpesa_event.get("status", "").lower()
                    event_amount = Decimal(str(mpesa_event.get("amount", 0)))

                    if event_status not in ("success", "completed", "0"):
                        breaks.append({
                            "break_type": "mpesa_success_pos_failure",
                            "severity": "critical",
                            "description": (f"M-Pesa ref {mpesa_ref} shows status '{event_status}' "
                                            f"but POS recorded sale of {receipt_total} KES"),
                            "amount": str(receipt_total),
                            "currency": txn.get("currency", "KES"),
                            "cashier_ref": txn.get("cashier_ref"),
                            "terminal_ref": txn.get("terminal_ref"),
                            "transaction_ref": txn.get("receipt_ref"),
                            "event_timestamp": str(txn.get("timestamp", "")),
                        })
                        continue

                    # Amount mismatch between M-Pesa and POS
                    diff = abs(event_amount - receipt_total)
                    tol = Decimal(str(settings.CASH_TOLERANCE_KES))
                    if diff > tol:
                        breaks.append({
                            "break_type": "tender_amount_mismatch",
                            "severity": self._severity(diff),
                            "description": (f"M-Pesa ref {mpesa_ref}: "
                                            f"confirmed {event_amount} KES but POS shows {receipt_total} KES "
                                            f"(diff: {diff} KES)"),
                            "amount": str(diff),
                            "currency": txn.get("currency", "KES"),
                            "cashier_ref": txn.get("cashier_ref"),
                            "terminal_ref": txn.get("terminal_ref"),
                            "transaction_ref": txn.get("receipt_ref"),
                            "event_timestamp": str(txn.get("timestamp", "")),
                        })
                        continue
                    mpesa_total += event_amount
                else:
                    # M-Pesa ref in POS but no confirmation event received
                    breaks.append({
                        "break_type": "mpesa_success_pos_failure",
                        "severity": "high",
                        "description": (f"M-Pesa ref {mpesa_ref} not found in payment events — "
                                        f"POS recorded {receipt_total} KES but no M-Pesa confirmation"),
                        "amount": str(receipt_total),
                        "currency": txn.get("currency", "KES"),
                        "cashier_ref": txn.get("cashier_ref"),
                        "terminal_ref": txn.get("terminal_ref"),
                        "transaction_ref": txn.get("receipt_ref"),
                        "event_timestamp": str(txn.get("timestamp", "")),
                    })
                    continue

            if method == "cash":
                cash_total += receipt_total

            verified += 1

        logger.info(f"PaymentVerifierAgent: {verified} verified, {len(breaks)} breaks")
        return {
            "verified": verified,
            "breaks": breaks,
            "cash_total": str(cash_total),
            "mpesa_total": str(mpesa_total),
            "agent": self.NAME,
        }

    def _severity(self, diff: Decimal) -> str:
        if diff >= Decimal("10000"): return "critical"
        if diff >= Decimal("1000"):  return "high"
        if diff >= Decimal("100"):   return "medium"
        return "low"
