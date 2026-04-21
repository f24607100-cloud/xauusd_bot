"""
TradingView webhook payload handler.
"""

from pydantic import BaseModel, Field
from typing import Optional


class TVWebhookPayload(BaseModel):
    """Schema for incoming TradingView alert webhook."""

    alert_type: str = Field(..., description="OB_touch, FVG_fill, BOS_confirmed, CHoCH_detected")
    alert_price: float = Field(..., description="Price at which the alert triggered")
    daily_bias: str = Field(default="neutral", description="bullish or bearish")
    session: str = Field(default="unknown", description="london, new_york, asian, overlap")
    structure_notes: Optional[str] = Field(default="", description="Human notes from TV alert")
    current_price: float = Field(..., description="Current XAU/USD price")
