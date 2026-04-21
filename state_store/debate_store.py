"""
Debate state checkpointing to Redis.
"""

import json
import logging

from state_store.client import redis_client

logger = logging.getLogger(__name__)

DEBATE_KEY_PREFIX = "xau:debate:"
DEBATE_TTL_SECONDS = 86400  # 24 hours


async def save(run_id: str, state: dict) -> None:
    """Checkpoint the full pipeline state to Redis."""
    key = f"{DEBATE_KEY_PREFIX}{run_id}"
    # Convert state to JSON-safe format
    serializable = {}
    for k, v in state.items():
        try:
            json.dumps(v)
            serializable[k] = v
        except (TypeError, ValueError):
            serializable[k] = str(v)

    await redis_client.set(key, json.dumps(serializable), ex=DEBATE_TTL_SECONDS)
    logger.info("Checkpointed state for run_id=%s", run_id)


async def load(run_id: str) -> dict | None:
    """Load a previously checkpointed state."""
    key = f"{DEBATE_KEY_PREFIX}{run_id}"
    data = await redis_client.get(key)
    if data:
        return json.loads(data)
    return None


async def delete(run_id: str) -> None:
    """Remove a checkpoint."""
    key = f"{DEBATE_KEY_PREFIX}{run_id}"
    await redis_client.delete(key)
