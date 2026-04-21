"""
Risk Manager agent — challenges confluences and gates trade execution.
"""

import json
import logging

from agents.base_agent import BaseAgent
from graph.state import AgentState
from config.settings import settings
from llm.parser import AgentOutputParseError

logger = logging.getLogger(__name__)

RISK_SCHEMA = {
    "verdict": str,
    "rr_ratio": float,
    "position_size_lots": float,
    "risk_usd": float,
    "confluence_score": float,
    "top_risk": str,
    "debate_note": str,
    "reasoning": str,
}


class RiskManager(BaseAgent):
    name = "risk"

    async def run(self, state: AgentState) -> AgentState:
        """Review macro + SMC setup, compute risk, decide proceed/abort."""
        user_data = {
            "macro_output": state.get("macro_output", {}),
            "smc_output": state.get("smc_output", {}),
            "account_balance_usd": 10000.0,
            "risk_per_trade_pct": 1.0,
        }

        try:
            result = await self._call_llm(json.dumps(user_data), RISK_SCHEMA)
            state["risk_output"] = result

            # Force abort if R:R is below minimum threshold
            rr = result.get("rr_ratio")
            if rr is None:
                rr = 0.0
                
            if rr < settings.MIN_RR_RATIO:
                result["verdict"] = "abort"
                result["debate_note"] = (
                    f"R:R ratio {rr:.2f} below minimum threshold "
                    f"{settings.MIN_RR_RATIO}. Trade rejected."
                )
                logger.warning("[risk] Forced abort — R:R %.2f < %.2f", rr, settings.MIN_RR_RATIO)

            if result.get("verdict") == "abort":
                state["abort"] = True
                state["abort_reason"] = result.get("debate_note", "Risk manager aborted")
                logger.info("[risk] ABORT — %s", state["abort_reason"])
            else:
                state["abort"] = False
                logger.info(
                    "[risk] PROCEED — R:R=%.2f Confluence=%.2f",
                    rr,
                    result.get("confluence_score", 0),
                )

        except AgentOutputParseError as e:
            logger.error("[risk] Parse error: %s", e)
            state["error"] = f"Risk agent parse error: {e}"
            state["abort"] = True
            state["abort_reason"] = "Risk agent failed to produce valid output"
            state["risk_output"] = {
                "verdict": "abort",
                "rr_ratio": 0.0,
                "position_size_lots": 0.0,
                "risk_usd": 0.0,
                "confluence_score": 0.0,
                "top_risk": "Agent parse failure",
                "debate_note": f"Parse error: {e}",
                "reasoning": "Aborting due to parse failure — capital protection.",
            }

        return state
