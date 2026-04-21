"""
SMC Technician agent — evaluates Smart Money Concepts setups.
"""

import json
import logging

from agents.base_agent import BaseAgent
from graph.state import AgentState
from llm.parser import AgentOutputParseError

logger = logging.getLogger(__name__)

SMC_SCHEMA = {
    "setup_valid": bool,
    "setup_type": str,
    "entry": float,
    "stop_loss": float,
    "take_profit": float,
    "is_kill_zone": bool,
    "structure_assessment": str,
    "invalidation": str,
}


class SMCTechnician(BaseAgent):
    name = "smc"

    async def run(self, state: AgentState) -> AgentState:
        """Evaluate SMC setup and set smc_output."""
        # Use macro bias if available and stronger than the TV daily_bias
        daily_bias = state.get("daily_bias", "neutral")
        macro_output = state.get("macro_output")
        if macro_output and macro_output.get("score", 0.5) > 0.7:
            daily_bias = macro_output.get("bias", daily_bias)

        user_data = {
            "current_price": state.get("current_price", 0.0),
            "session": state.get("session", "unknown"),
            "alert_type": state.get("alert_type", ""),
            "alert_price": state.get("alert_price", 0.0),
            "daily_bias": daily_bias,
            "ohlc_candles": state.get("structure_notes", "No candles available"), # We pass the candles here
        }

        try:
            result = await self._call_llm(json.dumps(user_data), SMC_SCHEMA)
            state["smc_output"] = result
            logger.info(
                "[smc] Valid=%s Type=%s Entry=%.2f",
                result.get("setup_valid"),
                result.get("setup_type"),
                result.get("entry", 0),
            )
        except AgentOutputParseError as e:
            logger.error("[smc] Parse error: %s", e)
            state["error"] = f"SMC agent parse error: {e}"
            state["smc_output"] = {
                "setup_valid": False,
                "setup_type": "parse_error",
                "entry": state.get("alert_price", 0.0),
                "stop_loss": 0.0,
                "take_profit": 0.0,
                "is_kill_zone": False,
                "structure_assessment": f"Parse error: {e}",
                "invalidation": "N/A",
            }

        return state
