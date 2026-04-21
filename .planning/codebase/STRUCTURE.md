# Project Structure

```text
.
├── .planning/          # GSD planning documents
├── agents/             # LangGraph agent definitions
│   ├── context.py      # Market context agent
│   ├── smc.py          # SMC analysis agent
│   └── risk.py         # Risk management agent
├── api/                # FastAPI application
│   ├── main.py         # Entry point & lifespan
│   └── routes/         # API endpoints (webhook, signals)
├── backtest/           # Outcome tracking & verification
├── config/             # Settings and environment loading
├── dashboard/          # React + Vite frontend
├── db/                 # Database models and session management
├── docker-compose.yml  # Orchestration
├── Dockerfile          # API build
├── graph/              # LangGraph state and workflow logic
├── ingest/            # Webhook processors
├── llm/                # LLM service wrappers (Claude, Ollama)
├── requirements.txt    # Python dependencies
└── telegram/           # Bot and broadcast logic
```
