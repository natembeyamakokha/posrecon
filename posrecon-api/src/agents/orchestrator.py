"""
ReconOrchestrator
Coordinates the full 5-agent POSRecon pipeline:
  1. VideoTimelineAgent  — cashier/drawer event timeline + breaks
  2. SalesMatcherAgent   — SKU vs receipt matching
  3. PaymentVerifierAgent — cash/M-Pesa three-way match
  4. ShiftBalancerAgent  — EOD cash balance vs GL
  5. LLMAnalystAgent     — Claude AI root cause on top breaks
"""
import uuid, logging
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Any

from src.agents.video_timeline import VideoTimelineAgent
from src.agents.sales_matcher import SalesMatcherAgent
from src.agents.payment_verifier import PaymentVerifierAgent
from src.agents.shift_balancer import ShiftBalancerAgent
from src.agents.llm_analyst import LLMAnalystAgent

logger = logging.getLogger("posrecon.orchestrator")

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def _session_ref() -> str:
    ts = datetime.utcnow().strftime("%Y%m%d%H%M")
    return f"RECON-POS-{ts}-{uuid.uuid4().hex[:6].upper()}"


def _risk_rating(match_rate: float, breaks: List[Dict]) -> str:
    critical = sum(1 for b in breaks if b.get("severity") == "critical")
    high = sum(1 for b in breaks if b.get("severity") == "high")
    if match_rate >= 99 and critical == 0 and high == 0:
        return "GREEN"
    if match_rate >= 95 and critical == 0:
        return "AMBER"
    if match_rate >= 85:
        return "AMBER_HIGH"
    return "RED"


class ReconOrchestrator:
    def __init__(self):
        self.video_agent   = VideoTimelineAgent()
        self.sales_agent   = SalesMatcherAgent()
        self.payment_agent = PaymentVerifierAgent()
        self.shift_agent   = ShiftBalancerAgent()
        self.llm_agent     = LLMAnalystAgent()

    async def run(self, shift: Dict, transactions: List[Dict], payment_events: List[Dict]) -> Dict[str, Any]:
        start = datetime.utcnow()
        session_ref = _session_ref()
        logger.info(f"[{session_ref}] Starting recon for shift {shift.get('shift_ref')}")

        all_breaks: List[Dict] = []

        # ── Step 1: Video timeline ────────────────────────────────────────────
        video_result = self.video_agent.analyze(shift, transactions)
        all_breaks.extend(video_result["breaks"])

        # ── Step 2: Sales matching ────────────────────────────────────────────
        sales_result = self.sales_agent.analyze(transactions)
        all_breaks.extend(sales_result["breaks"])
        matched_txns = sales_result["matched"]

        # ── Step 3: Payment verification ──────────────────────────────────────
        payment_result = self.payment_agent.analyze(transactions, payment_events)
        all_breaks.extend(payment_result["breaks"])
        cash_total  = Decimal(payment_result["cash_total"])
        mpesa_total = Decimal(payment_result["mpesa_total"])

        # ── Step 4: Shift balance ─────────────────────────────────────────────
        balance_result = self.shift_agent.analyze(shift, transactions, cash_total, mpesa_total)
        all_breaks.extend(balance_result["breaks"])

        # Deduplicate by (break_type + transaction_ref)
        seen = set()
        unique_breaks = []
        for b in all_breaks:
            key = f"{b['break_type']}:{b.get('transaction_ref', '')}:{b.get('event_timestamp', '')}"
            if key not in seen:
                seen.add(key)
                unique_breaks.append(b)

        # ── Step 5: LLM root cause (top 10 by severity) ───────────────────────
        llm_results = await self.llm_agent.batch_analyze(unique_breaks)
        llm_map = {b.get("transaction_ref", str(i)): b.get("llm_analysis") for i, b in enumerate(llm_results)}

        for b in unique_breaks:
            key = b.get("transaction_ref", "")
            if key in llm_map and llm_map[key]:
                b["root_cause"] = llm_map[key].get("likely_cause")
                b["recommended_action"] = llm_map[key].get("recommended_action")
                b["llm_category"] = llm_map[key].get("category")
                b["video_review_priority"] = llm_map[key].get("video_review_priority", "eod")
                b["llm_escalate"] = llm_map[key].get("escalate", False)

        # ── Summary ───────────────────────────────────────────────────────────
        total_txns  = len([t for t in transactions if not t.get("is_void")])
        match_rate  = round(((total_txns - len(unique_breaks)) / max(total_txns, 1)) * 100, 2)
        match_rate  = max(0.0, match_rate)
        risk_rating = _risk_rating(match_rate, unique_breaks)

        elapsed_ms  = int((datetime.utcnow() - start).total_seconds() * 1000)
        logger.info(f"[{session_ref}] Done in {elapsed_ms}ms: "
                    f"match_rate={match_rate}%, {len(unique_breaks)} breaks, risk={risk_rating}")

        return {
            "session_ref":   session_ref,
            "shift_ref":     shift.get("shift_ref"),
            "status":        "completed",
            "total_txns":    total_txns,
            "matched_txns":  matched_txns,
            "match_rate":    match_rate,
            "break_count":   len(unique_breaks),
            "risk_rating":   risk_rating,
            "processing_ms": elapsed_ms,
            "breaks":        unique_breaks,
            "balance_summary": balance_result["summary"],
            "summary": {
                "risk_rating":          risk_rating,
                "match_rate":           match_rate,
                "total_txns":           total_txns,
                "break_count":          len(unique_breaks),
                "breaks_by_severity":   self._count_by(unique_breaks, "severity"),
                "breaks_by_type":       self._count_by(unique_breaks, "break_type"),
                "requires_escalation":  any(b.get("severity") in ("critical", "high") for b in unique_breaks),
                "cash_collected":       str(cash_total),
                "mpesa_collected":      str(mpesa_total),
            },
        }

    def _count_by(self, breaks: List[Dict], key: str) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for b in breaks:
            v = b.get(key, "unknown")
            counts[v] = counts.get(v, 0) + 1
        return counts
