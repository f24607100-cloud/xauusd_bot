"""
Application settings loaded from environment variables via Pydantic BaseSettings.
"""

from typing import Literal, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """XAU Intelligence platform configuration."""

    # LLM
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_BACKEND: Literal["claude", "ollama", "openai"] = "claude"
    OLLAMA_MODEL: str = "qwen2.5-coder:7b"
    CLAUDE_MODEL: str = "claude-3-5-sonnet-latest"
    OPENAI_MODEL: str = "gpt-4o"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://xau:xau@localhost:5432/xau_intelligence"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # Telegram
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHANNEL_ID: str = ""
    TELEGRAM_PROXY_URL: Optional[str] = None
    DISCORD_WEBHOOK_URL: Optional[str] = None

    # TradingView
    TV_WEBHOOK_SECRET: str = ""

    # Trading thresholds
    SIGNAL_CONFIDENCE_THRESHOLD: float = 0.60
    MIN_RR_RATIO: float = 1.5
    BACKTEST_CHECK_HOURS: int = 4

    # Real-Time APIs
    TWELVE_DATA_API_KEY: Optional[str] = None
    FINNHUB_API_KEY: Optional[str] = None
    DEFAULT_INTERVAL: str = "5min"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "extra": "ignore",
    }


settings = Settings()
