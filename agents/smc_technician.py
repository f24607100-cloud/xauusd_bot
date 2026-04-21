"""
Liquidity & SMC Technician agent — identifies sweeps and inducement traps.
"""

import json
import logging
from typing import Dict, Any

from agents.base_agent import BaseAgent
from graph.state import AgentState
from llm.parser import AgentOutputParseError
from logic.liquidity import detect_liquidity_levels, detect_sweep

logger = logging.getLogger(__name__)

LIQUIDITY_SCHEMA = {
    "setup_valid": bool,
    "setup_type": str, # e.g., "EQH Sweep", "EQL Sweep", "Inducement"
    "liquidity_sweep_confirmed": bool,
    "entry": float,
    "stop_loss": float,
    "take_profit": float,
    "is_kill_zone": bool,
    "structure_assessment": str,
    "invalidation": str,
}

class LiquidityTechnician(BaseAgent):
    name = "smc" # Keep name 'smc' to load smc.txt prompt automatically

    def __init__(self):
        super().__init__()

    async def run(self, state: AgentState) -> AgentState:
        """Evaluate Liquidity and SMC setup."""
        candles = state.get("ohlc_candles", [])
        if not candles:
             state["smc_output"] = {"setup_valid": False, "setup_type": "no_data"}
             return state

        # 1. Mathematically Detect Liquidity
        liquidity_data = detect_liquidity_levels(candles)
        sweep_data = detect_sweep(candles, liquidity_data)
        
        # 2. Prepare Context for LLM
        context = {
            "current_price": state.get("current_price", 0.0),
            "alert_type": state.get("alert_type", ""),
            "macro_bias": state.get("macro_output", {}).get("bias", "neutral"),
            "liquidity": {
                "equal_highs": liquidity_data["eqh"],
                "equal_lows": liquidity_data["eql"],
                "sweep_high": sweep_data["sweep_high"],
                "sweep_low": sweep_data["sweep_low"]
            }
        }
        
        # 3. Build Prompt
        prompt = self._build_prompt(state)
        prompt += f"\n\nMARKET LIQUIDITY DATA:\n{json.dumps(context['liquidity'], indent=2)}"
        
        if sweep_data["sweep_high"]:
            prompt += "\n\n🚨 URGENT: A Liquidity Sweep of the EQUAL HIGHs has just occurred. This is a massive 'Sell' signal if structure breaks down."
        if sweep_data["sweep_low"]:
            prompt += "\n\n🚨 URGENT: A Liquidity Sweep of the EQUAL LOWs has just occurred. This is a massive 'Buy' signal if structure holds."

        # 4. Call LLM
        try:
            result = await self._call_llm(prompt, LIQUIDITY_SCHEMA)
            state["smc_output"] = result
            logger.info(
                "[liquidity] Valid=%s Sweep=%s Type=%s",
                result.get("setup_valid"),
                result.get("liquidity_sweep_confirmed"),
                result.get("setup_type"),
            )
        except AgentOutputParseError as e:
            logger.error("[liquidity] Parse error: %s", e)
            state["smc_output"] = {
                "setup_valid": False,
                "setup_type": "parse_error",
                "liquidity_sweep_confirmed": False,
                "entry": 0.0,
                "stop_loss": 0.0,
                "take_profit": 0.0,
                "is_kill_zone": False,
                "structure_assessment": str(e),
                "invalidation": "N/A"
            }

        return state
