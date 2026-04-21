"""
Portfolio API — tracking paper trades and overall performance.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from db.session import AsyncSessionLocal
from db.models import Trade, TradeStatus

router = APIRouter(tags=["portfolio"])

async def get_db():
    async with AsyncSessionLocal() as db:
        yield db

@router.get("/portfolio/summary")
async def get_portfolio_summary(db: AsyncSession = Depends(get_db)):
    """Get active and closed trade statistics."""
    # Active trades
    active_result = await db.execute(
        select(func.count(Trade.id)).where(Trade.status == TradeStatus.open)
    )
    active_count = active_result.scalar() or 0

    # Closed PnL
    pnl_result = await db.execute(
        select(func.sum(Trade.pnl)).where(Trade.status == TradeStatus.closed)
    )
    total_pnl = pnl_result.scalar() or 0.0

    return {
        "active_trades": active_count,
        "total_pnl": round(total_pnl, 2),
        "starting_balance": 10000.0,
        "current_balance": round(10000.0 + total_pnl, 2)
    }

@router.get("/portfolio/active")
async def get_active_trades(db: AsyncSession = Depends(get_db)):
    """List current open positions."""
    result = await db.execute(
        select(Trade).where(Trade.status == TradeStatus.open)
    )
    return result.scalars().all()

from logic.execution import open_paper_trade
from uuid import UUID
from fastapi import HTTPException

@router.post("/portfolio/trade/{signal_id}/enter")
async def enter_trade_manually(signal_id: UUID):
    """Manually enter a paper trade from the dashboard."""
    success = await open_paper_trade(signal_id)
    if not success:
        raise HTTPException(status_code=400, detail="Trade already active or signal invalid.")
    return {"status": "success", "message": "Trade executed"}

