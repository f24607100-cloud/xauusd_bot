"""
Backtest summary endpoint.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from db import crud
from api.models import BacktestSummaryOut

router = APIRouter(tags=["backtest"])


@router.get("/backtest/summary", response_model=BacktestSummaryOut)
async def backtest_summary(
    db: AsyncSession = Depends(get_db),
):
    """Per-agent accuracy statistics."""
    summary = await crud.get_backtest_summary(db)
    return BacktestSummaryOut(**summary)
