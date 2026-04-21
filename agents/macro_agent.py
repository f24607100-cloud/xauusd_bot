"""
Macro Analyst agent — assesses macro environment impact on gold.
"""

import json
import logging

from agents.base_agent import BaseAgent
from graph.state import AgentState
from llm.parser import AgentOutputParseError

logger = logging.getLogger(__name__)

MACRO_SCHEMA = {
    "bias": str,
    "score": float,
    "dxy_assessment": str,
    "event_risk": str,
    "key_factor": str,
    "reasoning": str,
}


class MacroAgent(BaseAgent):
    name = "macro"

    async def run(self, state: AgentState) -> AgentState:
        """Analyse macro environment and set macro_output."""
        user_data = {
            "dxy_price": state.get("dxy_price", 0.0),
            "dxy_change_pct": state.get("dxy_change_pct", 0.0),
            "finnhub_news": state.get("recent_news", []),
            "xag_usd_price": state.get("xag_usd_price", 0.0),
            "htf_data": state.get("htf_data", {}), # H1 and H4 candles
        }

        try:
            result = await self._call_llm(json.dumps(user_data), MACRO_SCHEMA)
            state["macro_output"] = result
            logger.info("[macro] Bias=%s Score=%.2f", result.get("bias"), result.get("score", 0))
        except AgentOutputParseError as e:
            logger.error("[macro] Parse error: %s", e)
            state["error"] = f"Macro agent parse error: {e}"
            state["macro_output"] = {
                "bias": "neutral",
                "score": 0.5,
                "dxy_assessment": "Parse error — defaulting to neutral",
                "event_risk": "medium",
                "key_factor": "unknown",
                "reasoning": f"Parse error: {e}",
            }

        return state
