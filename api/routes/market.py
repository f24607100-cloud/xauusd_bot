"""
Market Data API — providing candles for the live chart.
"""

from fastapi import APIRouter
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from config.settings import settings
from ingest.twelve_client import fetch_ohlc, fetch_current_price

router = APIRouter(tags=["market"])

# Simple in-memory cache
_candle_cache: Dict[str, Any] = {
    "data": None,
    "expiry": datetime.min
}
_price_cache: Dict[str, Any] = {
    "data": 0.0,
    "expiry": datetime.min
}

@router.get("/market/candles")
async def get_candles(symbol: str = "XAU/USD", interval: str = settings.DEFAULT_INTERVAL):
    """Fetch cached candles for chart."""
    now = datetime.now()
    if _candle_cache["data"] and now < _candle_cache["expiry"]:
        return _candle_cache["data"]

    candles = await fetch_ohlc(symbol=symbol, interval=interval, outputsize=300)
    formatted = []
    for c in reversed(candles):
        formatted.append({
            "time": c["datetime"],
            "open": float(c["open"]),
            "high": float(c["high"]),
            "low": float(c["low"]),
            "close": float(c["close"])
        })
    
    _candle_cache["data"] = formatted
    _candle_cache["expiry"] = now + timedelta(seconds=60)
    return formatted

@router.get("/market/price")
async def get_price(symbol: str = "XAU/USD"):
    """Fetch cached spot price."""
    now = datetime.now()
    if _price_cache["data"] > 0 and now < _price_cache["expiry"]:
        return {"price": _price_cache["data"]}

    price = await fetch_current_price(symbol=symbol)
    if price > 0:
        _price_cache["data"] = price
        _price_cache["expiry"] = now + timedelta(seconds=30)
    
    return {"price": price}

@router.get("/market/status")
async def get_system_status():
    """Check if the Kill-Switch is active."""
    from ingest.macro_events import check_kill_switch
    is_killed, kill_reason = await check_kill_switch(buffer_minutes=15)
    return {
        "status": "paused" if is_killed else "active",
        "reason": kill_reason if is_killed else "System Nominal"
    }
