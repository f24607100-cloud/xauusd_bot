# Architecture Decision Records — XAU Intelligence

This document captures the key technical decisions made during the design
and implementation of the XAU Intelligence multi-agent trading system.

---

## 1. Why LangGraph over CrewAI or AutoGen

**Decision:** Use LangGraph as the multi-agent orchestration framework.

**Context:** We evaluated three leading frameworks for building multi-agent
LLM systems: LangGraph, CrewAI, and AutoGen.

**Rationale:**

- **Explicit state machine control.** LangGraph models the pipeline as a
  directed graph with typed state (`AgentState`). Each node is a function
  that receives and returns state — no magic, no hidden control flow. For a
  trading system where the difference between "proceed" and "abort" is
  real money, explicit control is non-negotiable.

- **Conditional abort edges.** LangGraph's `add_conditional_edges()` lets
  us route from the Risk Manager node to either "publish" or "abort" based
  on a simple Python function. CrewAI would require custom task callbacks;
  AutoGen's conversation-based routing makes hard abort logic fragile.

- **Built-in checkpointing.** LangGraph supports state persistence out of
  the box. We use Redis as the checkpoint backend, which enables "resume
  from crash" and lets the dashboard show "debate in progress" live.

- **CrewAI's abstraction tax.** CrewAI's `Crew → Agent → Task` hierarchy
  is elegant for open-ended agentic workflows but hides too much for a
  system where abort logic is business-critical. We need the graph, not
  the abstraction.

- **AutoGen's conversation model.** AutoGen models agents as chat
  participants. The "debate" metaphor is appealing but introduces
  non-determinism in message ordering. In a trading pipeline, the sequence
  macro → SMC → risk → publish must be guaranteed.

---

## 2. Why Claude API + Ollama Dual-Backend

**Decision:** Support both Anthropic Claude and local Ollama as LLM backends,
switchable via a single environment variable (`LLM_BACKEND`).

**Rationale:**

- **Claude for production quality.** Claude's reasoning quality on
  structured financial analysis is best-in-class. The system prompts are
  tuned for Claude's instruction-following style and JSON output
  reliability.

- **Ollama for local development.** Running `qwen2.5-coder:7b` locally
  via Ollama costs zero API credits and works offline. Developers can
  iterate on prompt engineering, pipeline logic, and frontend features
  without burning API budget.

- **One env var to switch.** The `LLMClient` class abstracts the backend
  entirely. `LLM_BACKEND=ollama` for dev, `LLM_BACKEND=claude` for prod.
  No code changes required.

---

## 3. Why Redis for Debate State (Not Just In-Memory)

**Decision:** Persist pipeline state to Redis at every checkpoint, not just
hold it in Python process memory.

**Rationale:**

- **Resume from checkpoint on crash.** If the API process crashes
  mid-pipeline (e.g., after the SMC agent but before Risk), the state is
  recoverable from Redis. In-memory state would be lost permanently.

- **Dashboard live state.** The React dashboard can subscribe to Redis
  (or query via WebSocket) to show "debate in progress" with partial agent
  outputs. This is impossible with in-memory-only state.

- **TTL-based cleanup.** Checkpoints expire after 24 hours
  (`DEBATE_TTL_SECONDS = 86400`), preventing unbounded Redis growth.

- **Production-proven.** Redis is already in the stack for general caching.
  Adding debate checkpointing is zero additional infrastructure.

---

## 4. Why PostgreSQL over MongoDB

**Decision:** Use PostgreSQL 15 with SQLAlchemy async ORM for all persistent
data.

**Rationale:**

- **Highly relational data.** Signal → BacktestRun → AgentScore is a
  classic relational structure. Foreign keys, joins, and aggregations
  (per-agent accuracy, win rate) are natural in SQL.

- **JSONB for debate logs.** The `debate_log` column uses PostgreSQL's
  native JSONB type, giving us the "store arbitrary JSON" capability of
  MongoDB without sacrificing relational integrity. We get the best of
  both worlds.

- **Async driver ecosystem.** `asyncpg` is the fastest Python PostgreSQL
  driver, and SQLAlchemy 2.0+ has first-class async session support. The
  combination is battle-tested in production FastAPI applications.

- **Migration tooling.** Alembic provides robust schema migration
  management. MongoDB's schemaless nature is a liability when the Signal
  model evolves (e.g., adding new outcome types).

---

## 5. Why SMC Kill Zone Timing Matters

**Decision:** The SMC Technician agent evaluates whether a setup falls
within defined Kill Zone windows and treats out-of-zone setups as weaker
signals.

**Rationale:**

- **Institutional order flow concentration.** Smart Money (institutional
  traders, market makers) concentrates activity in specific windows:
  - **London Kill Zone:** 08:00–10:00 UTC
  - **New York Kill Zone:** 13:00–15:00 UTC
  - **NY Close:** 20:00–22:00 UTC

- **Reduced false setups.** During Asian session (00:00–07:00 UTC),
  XAU/USD typically ranges with low volume. Order blocks forming in these
  periods are statistically less reliable. Filtering by Kill Zone
  significantly improves the signal-to-noise ratio.

- **Confluence stacking.** A valid OB touch during London Kill Zone is
  a stronger signal than the same OB touch at 03:00 UTC. The agent's
  `is_kill_zone` flag feeds into the Risk Manager's confluence scoring.

---

## 6. Chunk Size / Token Budget Decisions

**Decision:** Each agent prompt + context fits within ~1,200 tokens.
The Publisher receives full prior outputs and is capped at 1,500
`max_tokens` for its response.

**Rationale:**

- **Prompt efficiency.** Each agent system prompt is ~300-400 tokens. The
  user context (market data, alert info) is ~200-400 tokens. Total input
  per agent call is ~600-800 tokens, well within efficient processing
  range.

- **Response budget.** Agents produce structured JSON responses of
  ~200-500 tokens. Setting `max_tokens=1500` provides headroom for the
  Publisher (which receives all three prior outputs) without encouraging
  verbose responses.

- **Cost control.** With Claude, each full pipeline run (4 agent calls)
  uses approximately:
  - Input: ~4,000 tokens
  - Output: ~2,000 tokens
  - Total: ~6,000 tokens per signal (~$0.09 at Claude Opus pricing)

- **Ollama compatibility.** The compact prompt design ensures that even
  7B parameter models (qwen2.5-coder:7b) can produce valid JSON responses.
  Larger context windows would degrade quality on smaller models.
