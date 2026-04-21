# Project Concerns & Technical Debt

## Known Issues
- **Missing Credentials**: The system is running with placeholder keys for Anthropic and Telegram. Real keys are required for core functionality.
- **Docker Context**: The build context is currently large (260MB+) as it includes local virtual environments. A `.dockerignore` should be added.
- **Pydantic Validation**: Fixed an issue where extra environment variables (Postgres credentials) were causing the API to crash.

## Technical Debt
- **Frontend Testing**: Currently no automated tests for the dashboard UI.
- **Webhook Security**: Relies on a simple secret string. Could be enhanced with IP restriction or signature verification.
- **LLM Cost Tracking**: No monitoring for token usage or costs associated with the SMC analysis.

## Security
- Secrets are currently in a plain `.env` file (standard for dev, needs management for production).
