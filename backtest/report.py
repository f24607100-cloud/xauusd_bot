"""
Analytics Engine — calculates performance metrics for signals.
"""

import logging
from sqlalchemy import select, func
from db.session import AsyncSessionLocal
from db.models import Signal, OutcomeEnum

logger = logging.getLogger(__name__)

async def get_performance_summary():
    """
    Calculate platform-wide performance metrics.
    """
    async with AsyncSessionLocal() as db:
        # Total signals excluding "no_trade"
        total_q = select(func.count(Signal.id)).where(Signal.direction != "no_trade")
        total_res = await db.execute(total_q)
        total_signals = total_res.scalar()

        # Closed signals (win/loss/breakeven)
        closed_q = select(Signal).where(
            Signal.outcome.in_([OutcomeEnum.win, OutcomeEnum.loss, OutcomeEnum.breakeven])
        )
        closed_res = await db.execute(closed_q)
        closed_signals = list(closed_res.scalars().all())

        if not closed_signals:
            return {
                "win_rate": 0.0,
                "total_signals": total_signals,
                "closed_signals": 0,
                "total_r_profit": 0.0,
                "avg_rr": 0.0
            }

        wins = [s for s in closed_signals if s.outcome == OutcomeEnum.win]
        losses = [s for s in closed_signals if s.outcome == OutcomeEnum.loss]
        
        win_rate = (len(wins) / len(closed_signals)) * 100 if closed_signals else 0.0
        
        # Total R profit (Wins * RR - Losses * 1)
        # Assuming fixed 1R risk per trade
        total_r = sum([s.rr_ratio for s in wins]) - len(losses)
        
        avg_rr = sum([s.rr_ratio for s in closed_signals]) / len(closed_signals)

        return {
            "win_rate": round(win_rate, 2),
            "total_signals": total_signals,
            "closed_signals": len(closed_signals),
            "total_r_profit": round(total_r, 2),
            "avg_rr": round(avg_rr, 2)
        }
