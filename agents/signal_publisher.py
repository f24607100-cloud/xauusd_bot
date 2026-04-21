"""
Signal Publisher agent — aggregates all outputs into a final signal card.
"""

import json
import logging

from agents.base_agent import BaseAgent
from graph.state import AgentState
from config.settings import settings
from llm.parser import AgentOutputParseError

logger = logging.getLogger(__name__)

PUBLISHER_SCHEMA = {
    "direction": str,
    "pair": str,
    "entry": float,
    "stop_loss": float,
    "take_profit": float,
    "rr_ratio": float,
    "confidence_score": float,
    "telegram_headline": str,
    "summary": str,
    "key_levels": dict,
}


class SignalPublisher(BaseAgent):
    name = "publisher"

    async def run(self, state: AgentState) -> AgentState:
        """Produce final signal card from all prior agent outputs."""
        user_data = {
            "macro_output": state.get("macro_output", {}),
            "smc_output": state.get("smc_output", {}),
            "risk_output": state.get("risk_output", {}),
            "current_price": state.get("current_price", 0.0),
            "timestamp_utc": state.get("timestamp_utc", ""),
        }

        try:
            result = await self._call_llm(json.dumps(user_data), PUBLISHER_SCHEMA)

            # Override confidence if below threshold
            confidence = result.get("confidence_score", 0.0)
            if confidence < settings.SIGNAL_CONFIDENCE_THRESHOLD:
                result["direction"] = "no_trade"
                result["summary"] = (
                    f"Confidence {confidence:.0%} below threshold "
                    f"{settings.SIGNAL_CONFIDENCE_THRESHOLD:.0%}. "
                    + result.get("summary", "")
                )
                logger.info("[publisher] NO TRADE — confidence %.2f < %.2f",
                            confidence, settings.SIGNAL_CONFIDENCE_THRESHOLD)

            state["signal_output"] = result
            logger.info(
                "[publisher] Direction=%s Confidence=%.2f R:R=%.2f",
                result.get("direction"),
                confidence,
                result.get("rr_ratio", 0),
            )

        except AgentOutputParseError as e:
            logger.error("[publisher] Parse error: %s", e)
            state["error"] = f"Publisher agent parse error: {e}"
            smc = state.get("smc_output", {})
            state["signal_output"] = {
                "direction": "no_trade",
                "pair": "XAU/USD",
                "entry": smc.get("entry", 0.0),
                "stop_loss": smc.get("stop_loss", 0.0),
                "take_profit": smc.get("take_profit", 0.0),
                "rr_ratio": 0.0,
                "confidence_score": 0.0,
                "telegram_headline": "⚠️ Signal generation error",
                "summary": f"Publisher parse error: {e}",
                "key_levels": {},
            }

        return state
