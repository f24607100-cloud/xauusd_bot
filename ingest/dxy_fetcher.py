"""
Fetch DXY and XAG/USD market context via Yahoo Finance.
"""

import logging
import httpx

logger = logging.getLogger(__name__)

YAHOO_QUOTE_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
HEADERS = {"User-Agent": "Mozilla/5.0 (XAU-Intelligence/1.0)"}


async def _fetch_quote(symbol: str) -> dict:
    """Fetch a single quote from Yahoo Finance."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            YAHOO_QUOTE_URL.format(symbol=symbol),
            headers=HEADERS,
            params={"interval": "1d", "range": "2d"},
        )
        resp.raise_for_status()
        data = resp.json()

    chart = data.get("chart", {}).get("result", [{}])[0]
    meta = chart.get("meta", {})
    price = meta.get("regularMarketPrice", 0.0)
    prev_close = meta.get("chartPreviousClose", price)
    change_pct = ((price - prev_close) / prev_close * 100) if prev_close else 0.0

    return {"price": price, "prev_close": prev_close, "change_pct": round(change_pct, 3)}


async def fetch_market_context() -> dict:
    """
    Fetch DXY and XAG/USD market data.

    Returns:
        {"dxy_price", "dxy_change_pct", "xag_usd_price"}
    """
    try:
        dxy = await _fetch_quote("DX-Y.NYB")
    except Exception as e:
        logger.warning("DXY fetch failed: %s — using defaults", e)
        dxy = {"price": 104.0, "change_pct": 0.0}

    try:
        xag = await _fetch_quote("SI=F")
    except Exception as e:
        logger.warning("XAG fetch failed: %s — using defaults", e)
        xag = {"price": 30.0}

    return {
        "dxy_price": dxy["price"],
        "dxy_change_pct": dxy["change_pct"],
        "xag_usd_price": xag["price"],
    }
