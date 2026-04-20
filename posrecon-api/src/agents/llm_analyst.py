"""
LLMAnalystAgent
Claude-powered root cause analysis for the top-N breaks by severity.
Returns likely_cause, category, recommended_action, and video clip reference hint.
"""
import json, logging, httpx
from typing import Dict, List, Optional
from src.config import settings

logger = logging.getLogger("posrecon.llm_analyst")

SYSTEM_PROMPT = """You are POSRecon's LLM Analyst — an expert in POS transaction fraud, 
cash handling discrepancies, and M-Pesa payment verification for Kenyan retail and banking.

When given a POS reconciliation break, perform root cause analysis and return ONLY a JSON object:
{
  "likely_cause": "one concise sentence",
  "category": "one of: cashier_error | deliberate_fraud | system_glitch | mpesa_delay | float_miscalculation | void_abuse | timing_issue | data_entry | unknown",
  "confidence": 0.0-1.0,
  "recommended_action": "specific next step for the investigator",
  "escalate": true/false,
  "video_review_priority": "one of: immediate | within_4h | eod | optional",
  "reasoning": "2-3 sentences of chain of thought"
}

Context:
- M-Pesa float delays of 2-4 minutes are normal; longer = investigate
- CBK requires break resolution within 24h for amounts >KES 100,000
- Void patterns: >3 voids/shift per cashier is a red flag
- Cash shortage <KES 50 is likely a counting error
- Cash shortage >KES 1,000 requires manager sign-off
"""


class LLMAnalystAgent:
    NAME = "LLMAnalystAgent"

    def __init__(self):
        self.enabled = bool(settings.ANTHROPIC_API_KEY)
        if not self.enabled:
            logger.warning("LLMAnalystAgent disabled — ANTHROPIC_API_KEY not set")

    async def analyze_break(self, break_data: Dict) -> Dict:
        if not self.enabled:
            return self._fallback(break_data)

        prompt = self._build_prompt(break_data)
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": settings.ANTHROPIC_API_KEY,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": "claude-sonnet-4-20250514",
                        "max_tokens": 512,
                        "system": SYSTEM_PROMPT,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                resp.raise_for_status()
                text = resp.json()["content"][0]["text"].strip()
                clean = text.replace("```json", "").replace("```", "").strip()
                return json.loads(clean)
        except Exception as e:
            logger.error(f"LLMAnalystAgent error: {e}")
            return self._fallback(break_data)

    def _build_prompt(self, b: Dict) -> str:
        return f"""Analyze this POS reconciliation break:

Break Type    : {b.get('break_type')}
Severity      : {b.get('severity')}
Amount        : {b.get('amount')} {b.get('currency', 'KES')}
Cashier       : {b.get('cashier_ref', 'N/A')}
Terminal      : {b.get('terminal_ref', 'N/A')}
Transaction   : {b.get('transaction_ref', 'N/A')}
Timestamp     : {b.get('event_timestamp', 'N/A')}
Description   : {b.get('description', 'N/A')}

Return root cause analysis as JSON only."""

    def _fallback(self, b: Dict) -> Dict:
        return {
            "likely_cause": "LLM analysis unavailable — manual review required",
            "category": "unknown",
            "confidence": 0.0,
            "recommended_action": "Assign to senior investigator for manual review",
            "escalate": b.get("severity") in ("critical", "high"),
            "video_review_priority": "within_4h" if b.get("severity") == "critical" else "eod",
            "reasoning": "LLM analyst not configured. Rule-based escalation applied.",
        }

    async def batch_analyze(self, breaks: List[Dict], max_concurrent: int = 5) -> List[Dict]:
        import asyncio
        sem = asyncio.Semaphore(max_concurrent)

        async def limited(b):
            async with sem:
                result = await self.analyze_break(b)
                return {**b, "llm_analysis": result}

        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        sorted_breaks = sorted(breaks, key=lambda x: severity_order.get(x.get("severity", "low"), 3))
        top = sorted_breaks[:10]

        return await asyncio.gather(*[limited(b) for b in top])
