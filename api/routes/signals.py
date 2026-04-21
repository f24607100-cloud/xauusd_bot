"""
Signal retrieval endpoints.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from db import crud
from api.models import SignalOut, DebateLogOut

router = APIRouter(tags=["signals"])


@router.get("/signals", response_model=list[SignalOut])
async def list_signals(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """List signals with pagination, newest first."""
    signals = await crud.get_signals(db, limit=limit, offset=offset)
    return signals


@router.get("/signals/{signal_id}", response_model=SignalOut)
async def get_signal(
    signal_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a single signal with full debate log."""
    signal = await crud.get_signal_by_id(db, signal_id)
    if signal is None:
        raise HTTPException(status_code=404, detail="Signal not found")
    return signal


@router.get("/signals/{signal_id}/debate", response_model=DebateLogOut)
async def get_debate_log(
    signal_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get just the debate log for a signal."""
    signal = await crud.get_signal_by_id(db, signal_id)
    if signal is None:
        raise HTTPException(status_code=404, detail="Signal not found")
    return DebateLogOut(signal_id=signal.id, debate_log=signal.debate_log)
