# Project Architecture

## System Overview
The XAU Intelligence Platform is a multi-agent system designed to analyze market data and generate trade signals.

## Core Components
1. **Webhook Ingest**: Entry point for TradingView alerts.
2. **Agent Graph (LangGraph)**:
   - **Market Context Agent**: Gathers recent price action and trend data.
   - **SMC Analyst Agent**: Identifies Order Blocks, Change of Character (ChoCh), and Fair Value Gaps (FVG).
   - **Risk Manager Agent**: Validates R:R ratios and trade positioning.
   - **Signal Generator**: Finalizes the trade setup and prepares the payload.
3. **Outcome Tracker**: Monitors generated signals against real-time data to verify TP/SL hits.

## Data Flow
- `TradingView Webhook` → `FastAPI` → `LangGraph` → `Signal Generation` → `Dashboard (WebSocket) & Telegram`.
- `PostgreSQL` stores historical signals and outcomes.
- `Redis` handles caching and background task state.

## Intelligence Layer
Uses LLMs (Claude-3.5 or Local Ollama) to interpret technical indicators and provide a "reasoning" narrative for each setup.
