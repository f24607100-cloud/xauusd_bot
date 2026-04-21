"""
Fetch upcoming high-impact USD economic events and manage the Kill-Switch.
"""

import logging
import httpx
from datetime import datetime, timezone, timedelta

logger = logging.getLogger(__name__)

# Cache events to avoid constant API calls
_events_cache = {
    "data": [],
    "last_fetch": None
}

async def _get_cached_events() -> list[dict]:
    """Fetch and cache ForexFactory events."""
    now = datetime.now(timezone.utc)
    if _events_cache["data"] and _events_cache["last_fetch"]:
        if (now - _events_cache["last_fetch"]).total_seconds() < 3600: # 1 hr cache
            return _events_cache["data"]

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
                headers={"User-Agent": "XAU-Intelligence/1.0"},
            )
            resp.raise_for_status()
            events = resp.json()
            
            # Filter for high-impact USD events only
            usd_high = [e for e in events if e.get("country") == "USD" and e.get("impact") == "High"]
            
            _events_cache["data"] = usd_high
            _events_cache["last_fetch"] = now
            return usd_high

    except Exception as e:
        logger.warning("Economic calendar fetch failed: %s", e)
        return _events_cache["data"] # Return old cache if failed

async def fetch_upcoming_events() -> list[str]:
    """Used by Macro Agent to get a list of upcoming headlines."""
    events = await _get_cached_events()
    upcoming = []
    now = datetime.now(timezone.utc)
    
    for event in events:
        try:
            event_dt = datetime.fromisoformat(event.get("date")).astimezone(timezone.utc)
            if event_dt > now:
                title = event.get("title", "Unknown Event")
                upcoming.append(f"{event_dt.strftime('%Y-%m-%d %H:%M')} UTC — {title}")
        except Exception:
            pass
            
    return upcoming[:10]

async def check_kill_switch(buffer_minutes: int = 15) -> tuple[bool, str]:
    """
    Check if the current time is within 'buffer_minutes' of a high-impact event.
    Returns: (is_active, reason_string)
    """
    events = await _get_cached_events()
    now = datetime.now(timezone.utc)
    
    for event in events:
        try:
            event_dt = datetime.fromisoformat(event.get("date")).astimezone(timezone.utc)
            time_diff = abs((now - event_dt).total_seconds())
            
            # If we are within the buffer window (e.g., 15 mins = 900 seconds)
            if time_diff <= (buffer_minutes * 60):
                title = event.get("title", "High-Impact News")
                time_str = event_dt.strftime('%H:%M UTC')
                reason = f"Kill-Switch Active: {title} at {time_str} (±{buffer_minutes}m buffer)"
                return True, reason
                
        except Exception as e:
            logger.warning("Error parsing event date: %s", e)
            continue
            
    return False, ""
