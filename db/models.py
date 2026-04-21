"""
SQLAlchemy async ORM models for the XAU Intelligence platform.
"""

import uuid
import enum
from datetime import datetime, date

from sqlalchemy import (
    Column, String, Float, Boolean, DateTime, Date,
    Integer, Enum as SAEnum, ForeignKey, Text, JSON
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class DirectionEnum(str, enum.Enum):
    long = "long"
    short = "short"
    no_trade = "no_trade"


class OutcomeEnum(str, enum.Enum):
    win = "win"
    loss = "loss"
    breakeven = "breakeven"
    pending = "pending"


class Signal(Base):
    """Trade signal produced by the multi-agent pipeline."""

    __tablename__ = "signals"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    pair = Column(String, default="XAU/USD", nullable=False)
    direction = Column(SAEnum(DirectionEnum), nullable=False)
    entry = Column(Float, nullable=False)
    stop_loss = Column(Float, nullable=False)
    take_profit = Column(Float, nullable=False)
    rr_ratio = Column(Float, nullable=False)
    confidence_score = Column(Float, nullable=False)
    macro_bias = Column(String, nullable=True)
    smc_setup = Column(String, nullable=True)
    risk_verdict = Column(String, nullable=True)
    debate_log = Column(JSON, nullable=True)
    telegram_sent = Column(Boolean, default=False, nullable=False)
    outcome = Column(SAEnum(OutcomeEnum), default=OutcomeEnum.pending, nullable=False)
    outcome_checked_at = Column(DateTime, nullable=True)

    # Relationships
    backtest_runs = relationship("BacktestRun", back_populates="signal", lazy="selectin")


class AgentScore(Base):
    """Daily accuracy tracking per agent."""

    __tablename__ = "agent_scores"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_name = Column(String, nullable=False)  # macro | smc | risk | publisher
    date = Column(Date, default=date.today, nullable=False)
    signals_evaluated = Column(Integer, default=0, nullable=False)
    correct_calls = Column(Integer, default=0, nullable=False)
    accuracy = Column(Float, default=0.0, nullable=False)


class BacktestRun(Base):
    """Outcome check record for a signal."""

    __tablename__ = "backtest_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    signal_id = Column(UUID(as_uuid=True), ForeignKey("signals.id"), nullable=False)
    checked_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    price_at_check = Column(Float, nullable=False)
    result = Column(SAEnum(OutcomeEnum), nullable=False)
    notes = Column(Text, nullable=True)

    # Relationships
    signal = relationship("Signal", back_populates="backtest_runs")

class TradeStatus(str, enum.Enum):
    open = "open"
    closed = "closed"


class Trade(Base):
    """Paper trade record for tracking real-time PnL."""

    __tablename__ = "trades"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    signal_id = Column(UUID(as_uuid=True), ForeignKey("signals.id"), nullable=False)
    status = Column(SAEnum(TradeStatus), default=TradeStatus.open, nullable=False)
    direction = Column(SAEnum(DirectionEnum), nullable=False)
    
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float, nullable=True)
    stop_loss = Column(Float, nullable=False)
    take_profit = Column(Float, nullable=False)
    
    quantity = Column(Float, default=1.0, nullable=False) # Lots / units
    pnl = Column(Float, default=0.0, nullable=False)
    
    opened_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    closed_at = Column(DateTime, nullable=True)

    # Relationships
    signal = relationship("Signal", lazy="selectin")
