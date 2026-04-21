"""
Tests for the LangGraph pipeline flow.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from graph.state import AgentState


def _mock_state() -> AgentState:
    return {
        "run_id": "test-pipeline-001",
        "timestamp_utc": "2024-01-01T12:00:00Z",
        "current_price": 3310.0,
        "session": "london",
        "alert_type": "OB_touch",
        "alert_price": 3310.0,
        "daily_bias": "bullish",
        "structure_notes": "Clean OB retest at H4 demand",
        "dxy_price": 104.2,
        "dxy_change_pct": -0.35,
        "xag_usd_price": 30.8,
        "recent_news": ["DXY drops to 2-week low"],
        "upcoming_events": ["No major events in 24h"],
        "macro_output": None,
        "smc_output": None,
        "risk_output": None,
        "signal_output": None,
        "abort": False,
        "abort_reason": "",
        "error": None,
    }


@pytest.mark.asyncio
async def test_pipeline_proceed_flow():
    """Full pipeline should run macro → smc → risk → publish → save when not aborted."""
    macro_resp = '{"bias":"bullish","score":0.8,"dxy_assessment":"Weak DXY","event_risk":"low","key_factor":"DXY","reasoning":"Bullish"}'
    smc_resp = '{"setup_valid":true,"setup_type":"OB_long","entry":3310.0,"stop_loss":3295.0,"take_profit":3345.0,"is_kill_zone":true,"structure_assessment":"Valid","invalidation":"Below 3290"}'
    risk_resp = '{"verdict":"proceed","rr_ratio":2.3,"position_size_lots":0.05,"risk_usd":100,"confluence_score":0.8,"top_risk":"None","debate_note":"Good setup","reasoning":"Proceed"}'
    pub_resp = '{"direction":"long","pair":"XAU/USD","entry":3310.0,"stop_loss":3295.0,"take_profit":3345.0,"rr_ratio":2.3,"confidence_score":0.78,"telegram_headline":"GOLD LONG | OB | 2.3R","summary":"Strong setup","key_levels":{"macro_factor":"DXY weak","smc_setup":"OB_long","risk_note":"Clean"}}'

    call_count = {"n": 0}
    responses = [macro_resp, smc_resp, risk_resp, pub_resp]

    async def mock_complete(system, user):
        idx = min(call_count["n"], len(responses) - 1)
        call_count["n"] += 1
        return responses[idx]

    with patch("agents.base_agent.llm_client") as mock_llm, \
         patch("graph.pipeline.AsyncSessionLocal") as mock_db_factory, \
         patch("graph.pipeline.debate_store") as mock_redis, \
         patch("graph.pipeline.send_signal", new_callable=AsyncMock) as mock_tg:

        mock_llm.complete = mock_complete
        mock_redis.save = AsyncMock()

        # Mock DB session
        mock_session = AsyncMock()
        mock_signal = MagicMock()
        mock_signal.id = "test-id"
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        mock_session.commit = AsyncMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        mock_db_factory.return_value = mock_session

        with patch("db.crud.create_signal", new_callable=AsyncMock, return_value=mock_signal):
            from graph.pipeline import run_pipeline
            state = _mock_state()
            result = await run_pipeline(state)

    assert result.get("macro_output") is not None
    assert result.get("smc_output") is not None
    assert result.get("risk_output") is not None
    assert result.get("signal_output") is not None
    assert result.get("abort") is False


@pytest.mark.asyncio
async def test_pipeline_abort_flow():
    """Pipeline should abort after risk manager rejects the trade."""
    macro_resp = '{"bias":"bearish","score":0.3,"dxy_assessment":"Strong DXY","event_risk":"high","key_factor":"NFP tomorrow","reasoning":"Bearish macro"}'
    smc_resp = '{"setup_valid":true,"setup_type":"OB_long","entry":3310.0,"stop_loss":3305.0,"take_profit":3315.0,"is_kill_zone":false,"structure_assessment":"Weak","invalidation":"Below 3300"}'
    risk_resp = '{"verdict":"abort","rr_ratio":1.0,"position_size_lots":0.01,"risk_usd":50,"confluence_score":0.2,"top_risk":"NFP in 12h","debate_note":"Macro-technical conflict + event risk","reasoning":"Abort"}'

    call_count = {"n": 0}
    responses = [macro_resp, smc_resp, risk_resp]

    async def mock_complete(system, user):
        idx = min(call_count["n"], len(responses) - 1)
        call_count["n"] += 1
        return responses[idx]

    with patch("agents.base_agent.llm_client") as mock_llm, \
         patch("graph.pipeline.AsyncSessionLocal") as mock_db_factory, \
         patch("graph.pipeline.debate_store") as mock_redis:

        mock_llm.complete = mock_complete
        mock_redis.save = AsyncMock()

        mock_session = AsyncMock()
        mock_signal = MagicMock()
        mock_signal.id = "test-abort-id"
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        mock_session.commit = AsyncMock()
        mock_db_factory.return_value = mock_session

        with patch("db.crud.create_signal", new_callable=AsyncMock, return_value=mock_signal):
            from graph.pipeline import run_pipeline
            state = _mock_state()
            result = await run_pipeline(state)

    assert result.get("abort") is True
    assert result.get("signal_output") is None  # publish node should not run
