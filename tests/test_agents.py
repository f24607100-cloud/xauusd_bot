"""
Tests for individual agents.
"""

import pytest
from unittest.mock import AsyncMock, patch

from graph.state import AgentState


def _base_state() -> AgentState:
    return {
        "run_id": "test-001",
        "timestamp_utc": "2024-01-01T00:00:00Z",
        "current_price": 3310.0,
        "session": "london",
        "alert_type": "OB_touch",
        "alert_price": 3310.0,
        "daily_bias": "bullish",
        "structure_notes": "Clean OB retest",
        "dxy_price": 104.5,
        "dxy_change_pct": -0.3,
        "xag_usd_price": 30.5,
        "recent_news": ["Gold rises amid weak DXY"],
        "upcoming_events": ["14:30 UTC — CPI Release"],
        "macro_output": None,
        "smc_output": None,
        "risk_output": None,
        "signal_output": None,
        "abort": False,
        "abort_reason": "",
        "error": None,
    }


@pytest.mark.asyncio
async def test_macro_agent_sets_output():
    """Macro agent should populate macro_output in state."""
    from agents.macro_agent import MacroAgent

    mock_response = '{"bias":"bullish","score":0.75,"dxy_assessment":"DXY weak","event_risk":"medium","key_factor":"DXY weakness","reasoning":"Test"}'

    with patch("agents.base_agent.llm_client") as mock_client:
        mock_client.complete = AsyncMock(return_value=mock_response)
        agent = MacroAgent()
        state = _base_state()
        result = await agent.run(state)

    assert result["macro_output"] is not None
    assert result["macro_output"]["bias"] == "bullish"
    assert result["macro_output"]["score"] == 0.75


@pytest.mark.asyncio
async def test_smc_agent_sets_output():
    """SMC agent should populate smc_output in state."""
    from agents.smc_technician import SMCTechnician

    mock_response = '{"setup_valid":true,"setup_type":"OB_long","entry":3310.0,"stop_loss":3295.0,"take_profit":3345.0,"is_kill_zone":true,"structure_assessment":"Valid OB","invalidation":"Break below 3290"}'

    with patch("agents.base_agent.llm_client") as mock_client:
        mock_client.complete = AsyncMock(return_value=mock_response)
        agent = SMCTechnician()
        state = _base_state()
        result = await agent.run(state)

    assert result["smc_output"] is not None
    assert result["smc_output"]["setup_valid"] is True
    assert result["smc_output"]["entry"] == 3310.0


@pytest.mark.asyncio
async def test_risk_manager_abort_low_rr():
    """Risk manager should abort when R:R is below threshold."""
    from agents.risk_manager import RiskManager

    mock_response = '{"verdict":"proceed","rr_ratio":1.0,"position_size_lots":0.05,"risk_usd":100,"confluence_score":0.6,"top_risk":"Low R:R","debate_note":"R:R too low","reasoning":"Test"}'

    with patch("agents.base_agent.llm_client") as mock_client:
        mock_client.complete = AsyncMock(return_value=mock_response)
        agent = RiskManager()
        state = _base_state()
        state["macro_output"] = {"bias": "bullish", "score": 0.7}
        state["smc_output"] = {"setup_valid": True, "entry": 3310, "stop_loss": 3295, "take_profit": 3325}
        result = await agent.run(state)

    # R:R = 1.0 < 1.5 threshold → should force abort
    assert result["abort"] is True


@pytest.mark.asyncio
async def test_publisher_no_trade_low_confidence():
    """Publisher should set no_trade when confidence is below threshold."""
    from agents.signal_publisher import SignalPublisher

    mock_response = '{"direction":"long","pair":"XAU/USD","entry":3310.0,"stop_loss":3295.0,"take_profit":3345.0,"rr_ratio":2.3,"confidence_score":0.45,"telegram_headline":"GOLD LONG","summary":"Test","key_levels":{"macro_factor":"DXY","smc_setup":"OB","risk_note":"None"}}'

    with patch("agents.base_agent.llm_client") as mock_client:
        mock_client.complete = AsyncMock(return_value=mock_response)
        agent = SignalPublisher()
        state = _base_state()
        state["macro_output"] = {"bias": "bullish", "score": 0.7}
        state["smc_output"] = {"setup_valid": True}
        state["risk_output"] = {"verdict": "proceed", "confluence_score": 0.5}
        result = await agent.run(state)

    # 0.45 < 0.60 threshold → should override to no_trade
    assert result["signal_output"]["direction"] == "no_trade"
