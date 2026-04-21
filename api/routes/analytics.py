"""
API Routes for performance analytics.
"""

from fastapi import APIRouter, Depends, HTTPException
from backtest.report import get_performance_summary

router = APIRouter()

@router.get("/summary")
async def read_performance_summary():
    """
    Get a summary of platform-wide performance.
    """
    try:
        summary = await get_performance_summary()
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
