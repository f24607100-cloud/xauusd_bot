"""
Fetch upcoming high-impact USD economic events.
"""

import logging
import httpx
import re

logger = logging.getLogger(__name__)


async def fetch_upcoming_events() -> list[str]:
    """
    Fetch upcoming high-impact USD economic calendar events (next 24h).

    Returns:
        List of "<time UTC> — <event name>" strings.
    """
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
                headers={"User-Agent": "XAU-Intelligence/1.0"},
            )
            resp.raise_for_status()
            events = resp.json()

        # Filter for USD high-impact events
        usd_high = []
        for event in events:
            if event.get("country") == "USD" and event.get("impact") == "High":
                title = event.get("title", "Unknown Event")
                date_str = event.get("date", "TBD")
                usd_high.append(f"{date_str} — {title}")

        logger.info("Found %d high-impact USD events", len(usd_high))
        return usd_high[:10]  # cap at 10

    except Exception as e:
        logger.warning("Economic calendar fetch failed: %s — returning empty", e)
        return []
