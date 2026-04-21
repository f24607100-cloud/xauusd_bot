"""
LangGraph agent state definition for the XAU/USD pipeline.
"""

from typing import TypedDict, Optional


class AgentState(TypedDict, total=False):
    """Full state flowing through the multi-agent pipeline."""

    # === Ingest (set at pipeline start) ===
    run_id: str
    timestamp_utc: str
    current_price: float
    session: str
    alert_type: str
    alert_price: float
    daily_bias: str
    structure_notes: str

    # === Fetched context (populated by ingest) ===
    dxy_price: float
    dxy_change_pct: float
    xag_usd_price: float
    recent_news: list[str]
    upcoming_events: list[str]

    # === Agent outputs (populated as pipeline runs) ===
    macro_output: Optional[dict]
    smc_output: Optional[dict]
    risk_output: Optional[dict]
    signal_output: Optional[dict]

    # === Control ===
    abort: bool
    abort_reason: str
    error: Optional[str]
