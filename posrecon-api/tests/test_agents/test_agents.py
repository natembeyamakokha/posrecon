"""Unit tests for POSRecon agents."""
import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from src.agents.sales_matcher import SalesMatcherAgent
from src.agents.payment_verifier import PaymentVerifierAgent
from src.agents.shift_balancer import ShiftBalancerAgent
from src.agents.video_timeline import VideoTimelineAgent

BASE = datetime(2025, 4, 1, 10, 0, 0)


def txn(**kwargs):
    defaults = {
        "event_type": "sale_complete",
        "receipt_ref": "RCP-001",
        "items": [],
        "receipt_total": Decimal("1000"),
        "payment_method": "cash",
        "mpesa_ref": None,
        "currency": "KES",
        "timestamp": BASE,
        "is_void": False,
        "void_reason": None,
        "approved_by": None,
        "cashier_ref": "CSH-001",
        "terminal_ref": "TRM-001",
    }
    defaults.update(kwargs)
    return defaults


# ── SalesMatcherAgent ─────────────────────────────────────────────────────────
class TestSalesMatcherAgent:
    def setup_method(self): self.agent = SalesMatcherAgent()

    def test_clean_match(self):
        txns = [txn(items=[{"sku": "A", "qty": 1, "unit_price": 100, "total": 100}], receipt_total=Decimal("100"))]
        r = self.agent.analyze(txns)
        assert r["matched"] == 1
        assert len(r["breaks"]) == 0

    def test_receipt_mismatch(self):
        txns = [txn(items=[{"sku": "A", "qty": 1, "unit_price": 100, "total": 100}], receipt_total=Decimal("200"))]
        r = self.agent.analyze(txns)
        breaks = r["breaks"]
        assert any(b["break_type"] == "receipt_total_mismatch" for b in breaks)

    def test_void_after_mpesa_payment(self):
        txns = [txn(is_void=True, payment_method="mpesa", receipt_total=Decimal("500"))]
        r = self.agent.analyze(txns)
        assert any(b["break_type"] == "item_void_after_payment" for b in r["breaks"])

    def test_no_items_no_break(self):
        txns = [txn(items=[], receipt_total=Decimal("0"))]
        r = self.agent.analyze(txns)
        assert r["matched"] == 1


# ── PaymentVerifierAgent ──────────────────────────────────────────────────────
class TestPaymentVerifierAgent:
    def setup_method(self): self.agent = PaymentVerifierAgent()

    def test_mpesa_confirmed(self):
        txns = [txn(payment_method="mpesa", mpesa_ref="REF001", receipt_total=Decimal("1000"))]
        events = [{"external_ref": "REF001", "amount": Decimal("1000"), "status": "success",
                   "payment_method": "mpesa", "timestamp": BASE}]
        r = self.agent.analyze(txns, events)
        assert len(r["breaks"]) == 0
        assert r["verified"] == 1

    def test_mpesa_not_found(self):
        txns = [txn(payment_method="mpesa", mpesa_ref="REF-MISSING", receipt_total=Decimal("500"))]
        r = self.agent.analyze(txns, [])
        breaks = r["breaks"]
        assert any(b["break_type"] == "mpesa_success_pos_failure" for b in breaks)

    def test_mpesa_amount_mismatch(self):
        txns = [txn(payment_method="mpesa", mpesa_ref="REF002", receipt_total=Decimal("1000"))]
        events = [{"external_ref": "REF002", "amount": Decimal("800"), "status": "success",
                   "payment_method": "mpesa", "timestamp": BASE}]
        r = self.agent.analyze(txns, events)
        breaks = r["breaks"]
        assert any(b["break_type"] == "tender_amount_mismatch" for b in breaks)

    def test_cash_collected_correctly(self):
        txns = [txn(payment_method="cash", receipt_total=Decimal("2000"))]
        r = self.agent.analyze(txns, [])
        assert r["cash_total"] == "2000"
        assert len(r["breaks"]) == 0


# ── ShiftBalancerAgent ────────────────────────────────────────────────────────
class TestShiftBalancerAgent:
    def setup_method(self): self.agent = ShiftBalancerAgent()

    def test_balanced_shift(self):
        shift = {"shift_ref": "S1", "cashier_ref": "C1", "terminal_ref": "T1",
                 "opening_float": Decimal("5000"), "closing_float": Decimal("7000"),
                 "expected_cash": None}
        txns = [txn(receipt_total=Decimal("2000"), payment_method="cash")]
        r = self.agent.analyze(shift, txns, Decimal("2000"), Decimal("0"))
        assert len(r["breaks"]) == 0

    def test_cash_shortage(self):
        shift = {"shift_ref": "S2", "cashier_ref": "C1", "terminal_ref": "T1",
                 "opening_float": Decimal("5000"), "closing_float": Decimal("6000"),
                 "expected_cash": None}
        txns = [txn(receipt_total=Decimal("2000"), payment_method="cash")]
        r = self.agent.analyze(shift, txns, Decimal("2000"), Decimal("0"))
        breaks = r["breaks"]
        assert any(b["break_type"] == "shift_cash_shortage" for b in breaks)

    def test_gl_gap(self):
        shift = {"shift_ref": "S3", "cashier_ref": "C1", "terminal_ref": "T1",
                 "opening_float": Decimal("0"), "closing_float": None,
                 "expected_cash": Decimal("10000")}
        txns = [txn(receipt_total=Decimal("5000"))]
        r = self.agent.analyze(shift, txns, Decimal("5000"), Decimal("0"))
        breaks = r["breaks"]
        assert any(b["break_type"] == "gl_posting_gap" for b in breaks)


# ── VideoTimelineAgent ────────────────────────────────────────────────────────
class TestVideoTimelineAgent:
    def setup_method(self): self.agent = VideoTimelineAgent()

    def test_clean_timeline(self):
        shift = {"shift_ref": "S1", "cashier_ref": "C1",
                 "opened_at": BASE, "closed_at": BASE + timedelta(hours=8)}
        txns = [txn(event_type="sale_complete", timestamp=BASE + timedelta(hours=1))]
        r = self.agent.analyze(shift, txns)
        assert len(r["breaks"]) == 0

    def test_txn_outside_shift(self):
        shift = {"shift_ref": "S2", "cashier_ref": "C1",
                 "opened_at": BASE + timedelta(hours=2),
                 "closed_at": BASE + timedelta(hours=8)}
        txns = [txn(event_type="sale_complete", timestamp=BASE)]  # before shift opened
        r = self.agent.analyze(shift, txns)
        assert any(b["break_type"] == "txn_outside_shift" for b in r["breaks"])

    def test_drawer_no_sale(self):
        shift = {"shift_ref": "S3", "cashier_ref": "C1",
                 "opened_at": BASE, "closed_at": BASE + timedelta(hours=8)}
        txns = [txn(event_type="drawer_open", receipt_ref=None,
                    timestamp=BASE + timedelta(hours=1))]
        r = self.agent.analyze(shift, txns)
        assert any(b["break_type"] == "cash_drawer_no_sale" for b in r["breaks"])
