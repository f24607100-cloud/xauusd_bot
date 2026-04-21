"""
FastAPI application — XAU Intelligence API.
"""

import logging
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from db.session import engine
from db.models import Base
from api.routes import webhook, signals, backtest, health, analytics, portfolio, market
from ingest.watcher import watcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# WebSocket connection manager
_ws_clients: list[WebSocket] = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    # Create DB tables on startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created/verified")

    # Start backtest scheduler
    try:
        from backtest.outcome_tracker import start_scheduler
        start_scheduler()
        logger.info("Backtest scheduler started")
    except Exception as e:
        logger.warning("Backtest scheduler failed to start: %s", e)

    # Start market watcher
    asyncio.create_task(watcher.start())
    logger.info("Market Watcher background task started")

    yield

    # Cleanup
    await engine.dispose()
    logger.info("Database engine disposed")


app = FastAPI(
    title="XAU Intelligence",
    description="Multi-agent LLM system for XAU/USD trade signal generation",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, prefix="/api/v1")
app.include_router(webhook.router, prefix="/api/v1")
app.include_router(signals.router, prefix="/api/v1")
app.include_router(backtest.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1/analytics")
app.include_router(portfolio.router, prefix="/api/v1")
app.include_router(market.router, prefix="/api/v1")


@app.websocket("/ws/signals")
async def websocket_signals(websocket: WebSocket):
    """
    WebSocket endpoint for real-time signal push to the dashboard.
    Clients connect and receive new signals as they are generated.
    """
    await websocket.accept()
    _ws_clients.append(websocket)
    logger.info("WebSocket client connected (total=%d)", len(_ws_clients))

    try:
        while True:
            # Keep connection alive — client can send pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        _ws_clients.remove(websocket)
        logger.info("WebSocket client disconnected (total=%d)", len(_ws_clients))


async def broadcast_signal(signal_data: dict):
    """Broadcast a new signal to all connected WebSocket clients."""
    import json
    message = json.dumps(signal_data, default=str)
    disconnected = []
    for ws in _ws_clients:
        try:
            await ws.send_text(message)
        except Exception:
            disconnected.append(ws)

    for ws in disconnected:
        _ws_clients.remove(ws)
