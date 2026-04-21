# Testing Patterns

## Backend Testing
- **Framework**: `pytest`
- **Async Support**: `pytest-asyncio`
- **Directory**: `tests/`
- **Patterns**:
  - Unit tests for agent logic (mocking LLM calls).
  - Integration tests for API endpoints.
  - Verification tests for signal tracking logic.

## Frontend Testing
- (No setup found yet - Vitest or Jest recommended for future phases).

## Verification Strategy
- Use the `health` endpoint for quick service validation.
- End-to-end testing via TradingView webhook simulator.
