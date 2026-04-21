"""
Outcome tracker — checks pending signals against current price.
"""

import logging
from datetime import datetime, timezone, timedelta

from sqlalchemy import select

from config.settings import settings
from db.session import AsyncSessionLocal
from db.models import Signal, OutcomeEnum
from db import crud
from backtest.scorer import record_result

logger = logging.getLogger(__name__)


import yfinance as yf
import pandas as pd


async def check_pending_outcomes():
    """
    Check all pending signals and determine outcomes using historical price action.
    """
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Signal).where(
                Signal.outcome == OutcomeEnum.pending,
                Signal.direction != "no_trade",
            )
        )
        pending_signals = list(result.scalars().all())

    if not pending_signals:
        logger.info("No pending signals to check")
        return

    logger.info("Checking %d pending signals with high precision...", len(pending_signals))

    for signal in pending_signals:
        try:
            result = await _check_historical_outcome(signal)
            if result:
                outcome, price = result
                async with AsyncSessionLocal() as db:
                    await crud.update_signal_outcome(db, signal.id, outcome, price)
                    await db.commit()
                    logger.info("Signal %s verified as: %s at %s", signal.id, outcome, price)
                    # Record result for agent scoring
                    await record_result(signal, outcome)
        except Exception as e:
            logger.error("Error checking signal %s: %s", signal.id, e)


async def _check_historical_outcome(signal: Signal) -> tuple[str, float] | None:
    """
    Fetch historical 1m bars and check for TP/SL hits.
    
    Returns:
        (outcome, trigger_price) or None.
    """
    # Use GC=F for Gold Futures (Proxy for XAU/USD)
    ticker = "GC=F"
    
    # Ensure start_time is UTC aware
    start_time = signal.created_at
    if start_time.tzinfo is None:
        start_time = start_time.replace(tzinfo=timezone.utc)
        
    end_time = datetime.now(timezone.utc)

    # Don't check signals less than 5 minutes old
    if (end_time - start_time).total_seconds() < 300:
        return None

    # Fetch 1m data
    df = yf.download(
        ticker,
        start=start_time.strftime("%Y-%m-%d"),
        end=(end_time + timedelta(days=1)).strftime("%Y-%m-%d"),
        interval="1m",
        progress=False
    )

    if df.empty:
        return None

    # Filter to exact signal window
    window = df[df.index >= start_time]
    if window.empty:
        return None

    direction = signal.direction.value if hasattr(signal.direction, 'value') else signal.direction
    tp = signal.take_profit
    sl = signal.stop_loss

    for _, row in window.iterrows():
        # Handle cases where yfinance returns MultiIndex (Column, Ticker)
        high = float(row['High'].iloc[0]) if isinstance(row['High'], pd.Series) else float(row['High'])
        low = float(row['Low'].iloc[0]) if isinstance(row['Low'], pd.Series) else float(row['Low'])

        if direction == "long":
            if high >= tp:
                return "win", tp
            if low <= sl:
                return "loss", sl
        elif direction == "short":
            if low <= tp:
                return "win", tp
            if high >= sl:
                return "loss", sl

    # If cutoff (4h) reached and no hit, check if in profit or loss
    cutoff = start_time + timedelta(hours=settings.BACKTEST_CHECK_HOURS)
    if datetime.now(timezone.utc) > cutoff:
        last_close = row['Close'].iloc[0] if isinstance(row['Close'], pd.Series) else row['Close']
        last_price = float(last_close)
        if direction == "long":
            outcome = "win" if last_price > signal.entry else "loss"
        else:
            outcome = "win" if last_price < signal.entry else "loss"
        return outcome, last_price

    return None


def start_scheduler():
    """Start the periodic outcome checker using APScheduler."""
    from apscheduler.schedulers.asyncio import AsyncIOScheduler

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        check_pending_outcomes,
        "interval",
        hours=settings.BACKTEST_CHECK_HOURS,
        id="outcome_checker",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        "Outcome checker scheduled every %d hours",
        settings.BACKTEST_CHECK_HOURS,
    )
