# External Integrations

## LLM Backends
- **Anthropic API**: Primary intelligence source for SMC analysis.
- **Ollama**: Local fallback/agentic coding assistant (current default for testing).

## Data Sources
- **Yahoo Finance (`yfinance`)**: Used for historical price data and outcome tracking verification.
- **TradingView**: Source of real-time market alerts via webhooks.

## Communication
- **Telegram Bot API**: Used for automated signal broadcasting and notifications.

## Infrastructure
- **PostgreSQL**: Perpetual data store for signals, logs, and state.
- **Redis**: In-memory store for task scheduling and WebSocket broadcasting state.
