"""
Agent accuracy scorer — records per-agent results.
"""

import logging
from datetime import date

from db.session import AsyncSessionLocal
from db import crud
from db.models import Signal

logger = logging.getLogger(__name__)

AGENT_NAMES = ["macro", "smc", "risk", "publisher"]


async def record_result(signal: Signal, outcome: str):
    """
    Record win/loss for each agent based on signal outcome.

    - Publisher always gets credit for wins (it's the aggregator).
    - Macro, SMC, Risk get credit if outcome == 'win'.
    """
    is_win = outcome == "win"
    today = date.today()

    async with AsyncSessionLocal() as db:
        for agent_name in AGENT_NAMES:
            try:
                # Publisher always credited for wins
                # Other agents: credited if win
                correct = is_win
                await crud.upsert_agent_score(db, agent_name, today, correct)
            except Exception as e:
                logger.error("Failed to update score for %s: %s", agent_name, e)

        await db.commit()
        logger.info("Recorded %s for all agents (date=%s)", outcome, today)
