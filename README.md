# XAU Intelligence 🏆

> Multi-Agent LLM system for XAU/USD (Gold) trade signal generation using
> Smart Money Concepts (SMC) methodology.

Four specialised AI agents **debate** each trade setup — Macro Analyst,
SMC Technician, Risk Manager, and Signal Publisher — producing
high-confidence signals published to Telegram and a real-time React dashboard.

---

## Architecture

```
TradingView Alert
       │
       ▼
  ┌─────────────────────────────────┐
  │  FastAPI Webhook  (/webhook/tv) │
  └──────────┬──────────────────────┘
             │
             ▼
  ┌──────────────────────┐
  │   LangGraph Pipeline │
  │                      │
  │  ┌───────────────┐   │
  │  │ Macro Analyst  │──┐│
  │  └───────────────┘  ││
  │  ┌───────────────┐  ││
  │  │ SMC Technician │──┤│
  │  └───────────────┘  ││
  │  ┌───────────────┐  ││
  │  │ Risk Manager  │──┤│
  │  └───────┬───────┘  ││
  │          │          ││
  │    ┌─────┴─────┐   ││
  │    │  Abort?   │   ││
  │    └─┬───────┬─┘   ││
  │      │       │     ││
  │   abort   publish  ││
  │      │       │     ││
  │      │  ┌────▼───┐ ││
  │      │  │Publisher│ ││
  │      │  └────┬───┘ ││
  │      │       │     ││
  │      ▼       ▼     ││
  │   ┌──────────────┐ ││
  │   │  Save + Emit │ ││
  │   └──────────────┘ ││
  └──────────────────────┘
             │
     ┌───────┼───────┐
     ▼       ▼       ▼
  Postgres  Redis  Telegram
     │
     ▼
  React Dashboard
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, FastAPI, LangGraph |
| LLM | Anthropic Claude (primary) + Ollama (local fallback) |
| Database | PostgreSQL 15, SQLAlchemy async |
| State | Redis (debate checkpointing) |
| Frontend | React 18, Vite, Recharts |
| Telegram | aiogram 3.x |
| Infra | Docker Compose |

## Quick Start

### 1. Clone & Configure

```bash
git clone https://github.com/your-org/xauusd-intelligence.git
cd xauusd-intelligence
cp config/.env.example .env
# Edit .env with your API keys
```

### 2. Docker Compose (Recommended)

```bash
docker compose up --build
```

This starts:
- **PostgreSQL** on port 5432
- **Redis** on port 6379
- **API** on port 8000
- **Dashboard** on port 5173

### 3. Local Development

```bash
# Backend
pip install -r requirements.txt
uvicorn api.main:app --reload

# Dashboard
cd dashboard
npm install
npm run dev
```

### 4. Test the Pipeline

```bash
curl -X POST http://localhost:8000/api/v1/webhook/tv \
  -H "X-TV-Secret: YOUR_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "alert_type": "OB_touch",
    "alert_price": 3310.0,
    "daily_bias": "bullish",
    "session": "london",
    "structure_notes": "Clean OB retest at H4 demand",
    "current_price": 3311.5
  }'
```

### 5. Run Tests

```bash
python -m pytest tests/ -v
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/health` | Health check |
| `POST` | `/api/v1/webhook/tv` | TradingView webhook ingestion |
| `GET` | `/api/v1/signals` | List signals (paginated) |
| `GET` | `/api/v1/signals/{id}` | Signal detail with debate log |
| `GET` | `/api/v1/signals/{id}/debate` | Debate log only |
| `GET` | `/api/v1/backtest/summary` | Per-agent accuracy stats |
| `WS` | `/ws/signals` | Real-time signal WebSocket |

## Agents

| Agent | Role | Output |
|-------|------|--------|
| **Macro Analyst** | DXY, news sentiment, event calendar | Bias + confidence |
| **SMC Technician** | Order blocks, FVGs, Kill Zone timing | Entry/SL/TP + setup type |
| **Risk Manager** | R:R validation, position sizing, confluence | Proceed or abort |
| **Signal Publisher** | Aggregate + final confidence score | Signal card + Telegram |

## Dashboard

- **Real-time signal feed** via WebSocket
- **Signal cards** with direction badges, confidence bars, outcome tracking
- **Debate trace** — expandable per-agent reasoning
- **Backtest page** — per-agent accuracy chart + performance table

## License

MIT
