"""
Twelve Data Client — fetches real-time and historical candles for XAU/USD.
"""

import logging
import httpx
from typing import List, Dict, Any
from config.settings import settings

logger = logging.getLogger(__name__)

BASE_URL = "https://api.twelvedata.com"

async def fetch_ohlc(symbol: str = "XAU/USD", interval: str = "5min", outputsize: int = 50) -> List[Dict[str, Any]]:
    """
    Fetch the latest OHLC candles for a symbol.
    """
    if not settings.TWELVE_DATA_API_KEY:
        logger.error("TWELVE_DATA_API_KEY not set")
        return []

    params = {
        "symbol": symbol,
        "interval": interval,
        "outputsize": outputsize,
        "apikey": settings.TWELVE_DATA_API_KEY,
        "order": "DESC" # Newest first
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{BASE_URL}/time_series", params=params)
            resp.raise_for_status()
            data = resp.json()

            if "values" not in data:
                logger.error("Twelve Data error: %s", data.get("message", "Unknown error"))
                return []

            return data["values"] # List of {datetime, open, high, low, close}
    except Exception as e:
        logger.error("Failed to fetch OHLC from Twelve Data: %s", e)
        return []

async def fetch_current_price(symbol: str = "XAU/USD") -> float:
    """
    Fetch the absolute latest spot price.
    """
    params = {
        "symbol": symbol,
        "apikey": settings.TWELVE_DATA_API_KEY
    }
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{BASE_URL}/price", params=params)
            resp.raise_for_status()
            data = resp.json()
            return float(data.get("price", 0.0))
    except Exception as e:
        logger.error("Failed to fetch live price from Twelve Data: %s", e)
        return 0.0
