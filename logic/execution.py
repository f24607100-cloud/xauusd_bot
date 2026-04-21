"""
Paper Trading Execution Engine — Manages open positions and PnL.
"""

import logging
from uuid import UUID
from datetime import datetime, timezone
from sqlalchemy import select, update
from db.session import AsyncSessionLocal
from db.models import Trade, TradeStatus, DirectionEnum, Signal

logger = logging.getLogger(__name__)

async def open_paper_trade(signal_id: UUID) -> bool:
    """
    Open a new simulated trade based on a DB signal.
    """
    async with AsyncSessionLocal() as db:
        # Check if already active
        existing = await db.execute(select(Trade).where(Trade.signal_id == signal_id))
        if existing.scalar_one_or_none():
            logger.warning("Trade for signal %s already exists.", signal_id)
            return False

        # Get Signal
        sig_result = await db.execute(select(Signal).where(Signal.id == signal_id))
        signal = sig_result.scalar_one_or_none()
        if not signal or signal.direction == DirectionEnum.no_trade:
            return False

        new_trade = Trade(
            signal_id=signal_id,
            direction=signal.direction,
            entry_price=signal.entry,
            stop_loss=signal.stop_loss,
            take_profit=signal.take_profit,
            quantity=1.0, # Default to 1 unit for simplified PnL
            status=TradeStatus.open
        )
        db.add(new_trade)
        await db.commit()
        logger.info("Paper trade manually opened for signal %s", signal_id)
        return True

async def check_and_close_trades(current_price: float):
    """
    Scan all open trades, trail stop losses, and close if TP or SL is hit.
    """
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Trade).where(Trade.status == TradeStatus.open)
        )
        open_trades = result.scalars().all()

        for trade in open_trades:
            close_price = None
            pnl = 0.0

            # Dynamic Risk Management: Trailing Stops
            if trade.signal:
                initial_sl = trade.signal.stop_loss
                if trade.direction == DirectionEnum.long:
                    r_value = trade.entry_price - initial_sl
                    if r_value > 0:
                        profit = current_price - trade.entry_price
                        # +2R: Lock +1R
                        if profit >= 2 * r_value and trade.stop_loss < trade.entry_price + r_value:
                            trade.stop_loss = trade.entry_price + r_value
                            logger.info("Trade %s: Trailing SL to +1R (%.2f)", trade.id, trade.stop_loss)
                        # +1R: Breakeven
                        elif profit >= r_value and trade.stop_loss < trade.entry_price:
                            trade.stop_loss = trade.entry_price
                            logger.info("Trade %s: SL moved to Breakeven (%.2f)", trade.id, trade.stop_loss)
                            
                elif trade.direction == DirectionEnum.short:
                    r_value = initial_sl - trade.entry_price
                    if r_value > 0:
                        profit = trade.entry_price - current_price
                        # +2R: Lock +1R
                        if profit >= 2 * r_value and trade.stop_loss > trade.entry_price - r_value:
                            trade.stop_loss = trade.entry_price - r_value
                            logger.info("Trade %s: Trailing SL to +1R (%.2f)", trade.id, trade.stop_loss)
                        # +1R: Breakeven
                        elif profit >= r_value and trade.stop_loss > trade.entry_price:
                            trade.stop_loss = trade.entry_price
                            logger.info("Trade %s: SL moved to Breakeven (%.2f)", trade.id, trade.stop_loss)

            # Check SL/TP Hits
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
