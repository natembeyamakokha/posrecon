"""
ShiftBalancerAgent
Aggregates verified transactions into a shift total and reconciles against
expected cash float and GL posting.
Detects: shift_cash_shortage, shift_cash_excess, gl_posting_gap.
"""
import logging
from decimal import Decimal
from typing import List, Dict, Any
from src.config import settings

logger = logging.getLogger("posrecon.shift_balancer")


class ShiftBalancerAgent:
    NAME = "ShiftBalancerAgent"

    def analyze(
        self,
        shift: Dict,
        transactions: List[Dict],
        cash_total: Decimal,
        mpesa_total: Decimal,
    ) -> Dict[str, Any]:
        breaks = []
        tolerance = Decimal(str(settings.CASH_TOLERANCE_KES))

        opening_float = Decimal(str(shift.get("opening_float", 0)))
        closing_float = shift.get("closing_float")
        expected_cash = shift.get("expected_cash")

        # Sum all sale amounts
        total_sales = Decimal("0")
        total_void  = Decimal("0")
        for txn in transactions:
            if txn.get("is_void"):
                total_void += Decimal(str(txn.get("receipt_total", 0)))
            else:
                total_sales += Decimal(str(txn.get("receipt_total", 0)))

        net_sales = total_sales - total_void

        # Expected closing float
        expected_closing = opening_float + cash_total

        # If we know the actual closing float, check it
        if closing_float is not None:
            closing = Decimal(str(closing_float))
            cash_diff = closing - expected_closing

            if cash_diff < -tolerance:
                breaks.append({
                    "break_type": "shift_cash_shortage",
                    "severity": self._severity(abs(cash_diff)),
                    "description": (f"Closing float {closing} KES is SHORT by {abs(cash_diff):.2f} KES. "
                                    f"Expected: {expected_closing:.2f} KES "
                                    f"(opening {opening_float} + cash sales {cash_total})"),
                    "amount": str(abs(cash_diff)),
                    "currency": "KES",
                    "cashier_ref": shift.get("cashier_ref"),
                    "terminal_ref": shift.get("terminal_ref"),
                })
            elif cash_diff > tolerance:
                breaks.append({
                    "break_type": "shift_cash_excess",
                    "severity": "medium",
                    "description": (f"Closing float {closing} KES is OVER by {cash_diff:.2f} KES. "
                                    f"Expected: {expected_closing:.2f} KES"),
                    "amount": str(cash_diff),
                    "currency": "KES",
                    "cashier_ref": shift.get("cashier_ref"),
                    "terminal_ref": shift.get("terminal_ref"),
                })

        # If expected_cash was set externally (from GL), compare
        if expected_cash is not None:
            gl_expected = Decimal(str(expected_cash))
            gl_diff = abs(net_sales - gl_expected)
            if gl_diff > tolerance:
                breaks.append({
                    "break_type": "gl_posting_gap",
                    "severity": self._severity(gl_diff),
                    "description": (f"Net sales {net_sales:.2f} KES ≠ GL expected {gl_expected:.2f} KES "
                                    f"(gap: {gl_diff:.2f} KES)"),
                    "amount": str(gl_diff),
                    "currency": "KES",
                    "cashier_ref": shift.get("cashier_ref"),
                    "terminal_ref": shift.get("terminal_ref"),
                })

        summary = {
            "opening_float":    str(opening_float),
            "closing_float":    str(closing_float) if closing_float else None,
            "total_sales":      str(total_sales),
            "total_voids":      str(total_void),
            "net_sales":        str(net_sales),
            "cash_collected":   str(cash_total),
            "mpesa_collected":  str(mpesa_total),
            "expected_closing": str(expected_closing),
        }

        logger.info(f"ShiftBalancerAgent: net_sales={net_sales}, {len(breaks)} breaks")
        return {"breaks": breaks, "summary": summary, "agent": self.NAME}

    def _severity(self, diff: Decimal) -> str:
        if diff >= Decimal("10000"): return "critical"
        if diff >= Decimal("1000"):  return "high"
        if diff >= Decimal("100"):   return "medium"
        return "low"
