"""
Redis client for state checkpointing.
"""

import redis.asyncio as redis

from config.settings import settings

redis_client = redis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
)
