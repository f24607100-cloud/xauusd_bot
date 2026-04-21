"""
The Watcher — Orchestrates the continuous real-time analysis loop.
"""

import asyncio
import logging
from datetime import datetime, timezone
from ingest.twelve_client import fetch_ohlc, fetch_current_price
from ingest.news_search import fetch_gold_news
from graph.pipeline import run_pipeline
from config.settings import settings
from logic.execution import check_and_close_trades, open_paper_trade

logger = logging.getLogger(__name__)

class MarketWatcher:
    def __init__(self):
        self.last_candle_time = None
        self.is_running = False

    async def start(self):
        """Start the continuous market monitoring loop."""
        if self.is_running:
            return
        
        self.is_running = True
        logger.info("Market Watcher started (Interval: %s)", settings.DEFAULT_INTERVAL)

        while self.is_running:
            try:
                # Continuous price check for running trades
                live_price = await fetch_current_price()
                if live_price > 0:
                    await check_and_close_trades(live_price)
                
                await self.tick()
            except Exception as e:
                logger.error("Error in watcher tick: %s", e)
            
            # Sleep for a bit before next check
            await asyncio.sleep(30) # check price every 30 seconds

    async def stop(self):
        self.is_running = False

    async def tick(self):
        """Perform a single market health check."""
        # 1. Fetch latest candles
        candles = await fetch_ohlc(interval=settings.DEFAULT_INTERVAL, outputsize=10)
        if not candles:
            return

        latest_candle = candles[0]
        current_time = latest_candle["datetime"]

        # 2. Check if this is a NEW candle
        if current_time == self.last_candle_time:
            return # Already processed this candle
        
        self.last_candle_time = current_time
        logger.info("New candle detected: %s. Triggering Real-Time Analysis...", current_time)

        # 3. Build state for pipeline
        price = float(latest_candle["close"])
        news = await fetch_gold_news()

        state = {
            "run_id": f"rt_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M')}",
            "current_price": price,
            "alert_price": price,
            "alert_type": "realtime_monitor",
            "daily_bias": "neutral", # To be determined by Macro
            "session": self._get_market_session(),
            "structure_notes": f"Real-time scan at {current_time}. Candles: {candles[:3]}",
        }

        # 4. Run the multi-agent pipeline
        await run_pipeline(state)

    def _get_market_session(self) -> str:
        """Determine current trading session based on UTC time."""
        hour = datetime.now(timezone.utc).hour
        if 0 <= hour < 8: return "asian"
        if 8 <= hour < 16: return "london"
        return "new_york"

# Singleton instance
watcher = MarketWatcher()
