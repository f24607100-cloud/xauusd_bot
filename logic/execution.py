"""
Paper Trading Execution Engine — Manages open positions and PnL.
"""

import logging
from uuid import UUID
from datetime import datetime, timezone
from sqlalchemy import select, update
from db.session import AsyncSessionLocal
from db.models import Trade, TradeStatus, DirectionEnum

logger = logging.getLogger(__name__)

async def open_paper_trade(signal_data: dict, signal_id: UUID):
    """
    Open a new simulated trade based on an AI signal.
    """
    async with AsyncSessionLocal() as db:
        new_trade = Trade(
            signal_id=signal_id,
            direction=signal_data["direction"],
            entry_price=signal_data["entry"],
            stop_loss=signal_data["stop_loss"],
            take_profit=signal_data["take_profit"],
            quantity=1.0, # Default to 1 unit for simplified PnL
            status=TradeStatus.open
        )
        db.add(new_trade)
        await db.commit()
        logger.info("Paper trade opened for signal %s", signal_id)

async def check_and_close_trades(current_price: float):
    """
    Scan all open trades and close them if TP or SL is hit.
    """
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Trade).where(Trade.status == TradeStatus.open)
        )
        open_trades = result.scalars().all()

        for trade in open_trades:
            close_price = None
            pnl = 0.0

            if trade.direction == DirectionEnum.long:
                if current_price >= trade.take_profit:
                    close_price = trade.take_profit
                    pnl = (close_price - trade.entry_price) * trade.quantity
                elif current_price <= trade.stop_loss:
                    close_price = trade.stop_loss
                    pnl = (close_price - trade.entry_price) * trade.quantity
            
            elif trade.direction == DirectionEnum.short:
                if current_price <= trade.take_profit:
                    close_price = trade.take_profit
                    pnl = (trade.entry_price - close_price) * trade.quantity
                elif current_price >= trade.stop_loss:
                    close_price = trade.stop_loss
                    pnl = (trade.entry_price - close_price) * trade.quantity

            if close_price:
                trade.status = TradeStatus.closed
                trade.exit_price = close_price
                trade.pnl = pnl
                trade.closed_at = datetime.utcnow()
                logger.info("Closed trade %s at %s. PnL: %s", trade.id, close_price, pnl)

        await db.commit()
