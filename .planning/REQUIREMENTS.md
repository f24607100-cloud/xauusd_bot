# Project Requirements

## REQ-001: TradingView Webhook Ingestion
- **Description**: The system must receive and validate HTTP POST webhooks from TradingView.
- **Priority**: Must
- **Status**: Pending implementation refinement.

## REQ-002: Multi-Agent Analysis Pipeline
- **Description**: Use LangGraph to coordinate between Market Context, SMC Analyst, and Risk Manager agents.
- **Priority**: Must
- **Status**: Implemented, needs verification.

## REQ-003: Real-Time Signal Dashboard
- **Description**: A React dashboard that displays new signals as they are generated via WebSockets.
- **Priority**: Must
- **Status**: Implemented and verified (Infrastructure up).

## REQ-004: Telegram Integration
- **Description**: Broadcast finalized signals to a configured Telegram channel.
- **Priority**: Should
- **Status**: Pending credentials and integration test.

## REQ-005: Signal Outcome Tracking
- **Description**: Monitor price action after a signal is sent to verify if TP or SL is hit.
- **Priority**: Should
- **Status**: Implemented, needs live testing.
