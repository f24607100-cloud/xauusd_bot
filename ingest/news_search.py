"""
Market News Fetcher — uses Finnhub for real-time gold market sentiment.
"""

import logging
import httpx
from typing import List
from config.settings import settings

logger = logging.getLogger(__name__)

async def fetch_realtime_news(category: str = "general") -> List[str]:
    """
    Fetch the latest market news from Finnhub.
    """
    if not settings.FINNHUB_API_KEY:
        logger.warning("FINNHUB_API_KEY not set - skipping news search")
        return []

    url = "https://finnhub.io/api/v1/news"
    params = {
        "category": category,
        "token": settings.FINNHUB_API_KEY
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            news_items = resp.json()

            # Extract headlines
            headlines = [
                f"{item.get('headline')} ({item.get('source')})"
                for item in news_items[:10]
            ]
            return headlines
    except Exception as e:
        logger.error("Finnhub news fetch failed: %s", e)
        return []

async def fetch_gold_news() -> List[str]:
    """
    Fetch news specifically related to Gold/Commodities.
    """
    return await fetch_realtime_news(category="commodity")
