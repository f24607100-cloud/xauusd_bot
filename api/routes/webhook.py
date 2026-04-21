"""
TradingView webhook endpoint — ingests alerts and launches the pipeline.
"""

import logging
from uuid import uuid4
from datetime import datetime, timezone

from fastapi import APIRouter, Request, HTTPException, BackgroundTasks

from config.settings import settings
from api.models import WebhookResponse
from ingest.tradingview_webhook import TVWebhookPayload
from ingest.dxy_fetcher import fetch_market_context
from ingest.news_search import fetch_gold_news
from ingest.macro_events import fetch_upcoming_events
from graph.pipeline import run_pipeline
from state_store import debate_store

logger = logging.getLogger(__name__)

router = APIRouter(tags=["webhook"])


async def _execute_pipeline(state: dict):
    """Background task: run the full agent pipeline."""
    try:
        await run_pipeline(state)
    except Exception as e:
        logger.error("Pipeline execution failed: %s", e, exc_info=True)


@router.post("/webhook/tv", response_model=WebhookResponse)
async def tradingview_webhook(
    payload: TVWebhookPayload,
    request: Request,
    background_tasks: BackgroundTasks,
):
    """
    Receive a TradingView alert, fetch market context,
    and launch the multi-agent pipeline in the background.
    """
    # Verify webhook secret
    secret = request.headers.get("X-TV-Secret", "")
    if secret != settings.TV_WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    # Fetch market context
    try:
        market = await fetch_market_context()
    except Exception as e:
        logger.warning("Market context fetch failed: %s", e)
        market = {"dxy_price": 0.0, "dxy_change_pct": 0.0, "xag_usd_price": 0.0}

    try:
        news = await fetch_gold_news()
    except Exception:
        news = []

    try:
        events = await fetch_upcoming_events()
    except Exception:
        events = []

    # Build initial pipeline state
    run_id = str(uuid4())
    state = {
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "current_price": payload.current_price,
        "session": payload.session,
        "alert_type": payload.alert_type,
        "alert_price": payload.alert_price,
        "daily_bias": payload.daily_bias,
        "structure_notes": payload.structure_notes or "",
        "dxy_price": market["dxy_price"],
        "dxy_change_pct": market["dxy_change_pct"],
        "xag_usd_price": market["xag_usd_price"],
        "recent_news": news,
        "upcoming_events": events,
        "macro_output": None,
        "smc_output": None,
        "risk_output": None,
        "signal_output": None,
        "abort": False,
        "abort_reason": "",
        "error": None,
    }

    # Checkpoint initial state
    try:
        await debate_store.save(run_id, state)
    except Exception as e:
        logger.warning("Initial checkpoint failed: %s", e)

    # Launch pipeline in background
    background_tasks.add_task(_execute_pipeline, state)
    logger.info("Pipeline launched — run_id=%s", run_id)

    return WebhookResponse(run_id=run_id, status="pipeline_started")
