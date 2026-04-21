# Project Roadmap

## Milestone 1: MVP - Intelligence Core & Signal Delivery
*Goal: Successfully generate and broadcast XAU/USD signals via SMC analysis.*

- **Phase 1: Foundation & Infrastructure** (CURRENT)
  - [x] Environment configuration (`.env` setup)
  - [x] Docker orchestration setup
  - [/] Base service verification (Postgres, Redis, API, Dashboard)
- **Phase 2: Signal Ingestion & Logic**
  - [ ] Implement TradingView webhook handlers
  - [ ] Refine SMC analysis agent logic (LangGraph)
  - [ ] Integrate real-time price feeds for context
- **Phase 3: Delivery & UI**
  - [ ] Telegram bot integration for real-time alerts
  - [ ] Signal dashboard refinement (live updates via WebSocket)
- **Phase 4: Outcome & Verification**
  - [ ] Automated signal tracking (TP/SL hits)
  - [ ] Signal performance reporting (Win Rate, RR)
