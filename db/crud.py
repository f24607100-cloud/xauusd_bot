"""
CRUD operations for the XAU Intelligence database.
"""

from uuid import UUID
from datetime import date, datetime
from typing import Optional

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Signal, AgentScore, BacktestRun, DirectionEnum, OutcomeEnum


async def create_signal(db: AsyncSession, signal_data: dict) -> Signal:
    """Create a new signal record."""
    # Map string direction to enum
    direction = signal_data.get("direction", "no_trade")
    if isinstance(direction, str):
        direction = DirectionEnum(direction)

    signal = Signal(
        pair=signal_data.get("pair", "XAU/USD"),
        direction=direction,
        entry=signal_data["entry"],
        stop_loss=signal_data["stop_loss"],
        take_profit=signal_data["take_profit"],
        rr_ratio=signal_data.get("rr_ratio", 0.0),
        confidence_score=signal_data.get("confidence_score", 0.0),
        macro_bias=signal_data.get("macro_bias"),
        smc_setup=signal_data.get("smc_setup"),
        risk_verdict=signal_data.get("risk_verdict"),
        debate_log=signal_data.get("debate_log"),
    )
    db.add(signal)
    await db.flush()
    await db.refresh(signal)
    return signal


async def get_signals(
    db: AsyncSession, limit: int = 50, offset: int = 0
) -> list[Signal]:
    """Retrieve paginated signals, newest first."""
    result = await db.execute(
        select(Signal)
        .order_by(Signal.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def get_signal_by_id(db: AsyncSession, signal_id: UUID) -> Optional[Signal]:
    """Retrieve a single signal by UUID."""
    result = await db.execute(select(Signal).where(Signal.id == signal_id))
    return result.scalar_one_or_none()


async def update_signal_outcome(
    db: AsyncSession,
    signal_id: UUID,
    outcome: str,
    price: float,
) -> Signal:
    """Update signal outcome after backtest check."""
    signal = await get_signal_by_id(db, signal_id)
    if signal is None:
        raise ValueError(f"Signal {signal_id} not found")

    signal.outcome = OutcomeEnum(outcome)
    signal.outcome_checked_at = datetime.utcnow()

    # Also create a backtest run record
    backtest_run = BacktestRun(
        signal_id=signal_id,
        price_at_check=price,
        result=OutcomeEnum(outcome),
        notes=f"Auto-checked at price {price}",
    )
    db.add(backtest_run)
    await db.flush()
    await db.refresh(signal)
    return signal


async def upsert_agent_score(
    db: AsyncSession,
    agent_name: str,
    score_date: date,
    correct: bool,
) -> AgentScore:
    """Upsert daily agent accuracy score."""
    result = await db.execute(
        select(AgentScore).where(
            AgentScore.agent_name == agent_name,
            AgentScore.date == score_date,
        )
    )
    score = result.scalar_one_or_none()

    if score is None:
        score = AgentScore(
            agent_name=agent_name,
            date=score_date,
            signals_evaluated=1,
            correct_calls=1 if correct else 0,
            accuracy=1.0 if correct else 0.0,
        )
        db.add(score)
    else:
        score.signals_evaluated += 1
        if correct:
            score.correct_calls += 1
        score.accuracy = (
            score.correct_calls / score.signals_evaluated
            if score.signals_evaluated > 0
            else 0.0
        )

    await db.flush()
    await db.refresh(score)
    return score


async def get_backtest_summary(db: AsyncSession) -> dict:
    """Get per-agent accuracy statistics."""
    result = await db.execute(
        select(
            AgentScore.agent_name,
            func.sum(AgentScore.signals_evaluated).label("total"),
            func.sum(AgentScore.correct_calls).label("correct"),
        ).group_by(AgentScore.agent_name)
    )
    rows = result.all()

    agents = {}
    for row in rows:
        total = row.total or 0
        correct = row.correct or 0
        agents[row.agent_name] = {
            "accuracy": correct / total if total > 0 else 0.0,
            "total": total,
            "correct": correct,
        }

    # Overall win rate from signals
    sig_result = await db.execute(
        select(
            func.count(Signal.id).label("total"),
            func.count(Signal.id).filter(Signal.outcome == OutcomeEnum.win).label("wins"),
        ).where(Signal.outcome != OutcomeEnum.pending)
    )
    sig_row = sig_result.one()
    overall_total = sig_row.total or 0
    overall_wins = sig_row.wins or 0

    return {
        "overall_winrate": overall_wins / overall_total if overall_total > 0 else 0.0,
        "total_signals_resolved": overall_total,
        "agents": agents,
        "best_agent": max(agents, key=lambda k: agents[k]["accuracy"]) if agents else None,
        "worst_agent": min(agents, key=lambda k: agents[k]["accuracy"]) if agents else None,
    }
