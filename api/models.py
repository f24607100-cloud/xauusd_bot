"""
Pydantic schemas for API responses.
"""

from uuid import UUID
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class SignalOut(BaseModel):
    """Signal response schema."""

    id: UUID
    created_at: datetime
    pair: str = "XAU/USD"
    direction: str
    entry: float
    stop_loss: float
    take_profit: float
    rr_ratio: float
    confidence_score: float
    macro_bias: Optional[str] = None
    smc_setup: Optional[str] = None
    risk_verdict: Optional[str] = None
    debate_log: Optional[dict] = None
    telegram_sent: bool = False
    outcome: str = "pending"
    outcome_checked_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DebateLogOut(BaseModel):
    """Debate log response schema."""

    signal_id: UUID
    debate_log: Optional[dict] = None


class BacktestSummaryOut(BaseModel):
    """Backtest summary response schema."""

    overall_winrate: float
    total_signals_resolved: int = 0
    agents: dict = Field(default_factory=dict)
    best_agent: Optional[str] = None
    worst_agent: Optional[str] = None


class WebhookResponse(BaseModel):
    """Response for webhook ingestion."""

    run_id: str
    status: str = "pipeline_started"


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    version: str = "1.0.0"
    service: str = "xau-intelligence"
