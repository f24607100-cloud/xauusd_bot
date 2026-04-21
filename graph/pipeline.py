"""
LangGraph multi-agent pipeline for XAU/USD signal generation.

Pipeline flow:
  START → macro → smc → risk → [abort | publish] → save → END
"""

import logging
import asyncio

from langgraph.graph import StateGraph, END

from graph.state import AgentState
from graph.conditions import should_abort
from agents.macro_agent import MacroAgent
from agents.smc_technician import LiquidityTechnician
from agents.risk_manager import RiskManager
from agents.signal_publisher import SignalPublisher
from db.session import AsyncSessionLocal
from discord.sender import send_discord_signal
from db import crud
from state_store import debate_store
from logic.execution import open_paper_trade

logger = logging.getLogger(__name__)

# Instantiate agents
_macro = MacroAgent()
_smc = LiquidityTechnician()
_risk = RiskManager()
_publisher = SignalPublisher()


async def _macro_node(state: AgentState) -> AgentState:
    return await _macro.run(state)


async def _smc_node(state: AgentState) -> AgentState:
    return await _smc.run(state)


async def _risk_node(state: AgentState) -> AgentState:
    return await _risk.run(state)


async def _publish_node(state: AgentState) -> AgentState:
    return await _publisher.run(state)


async def _save_and_dispatch(state: AgentState) -> AgentState:
    """
    Post-publish: persist signal to DB, checkpoint to Redis, notify Telegram.
    """
    signal_data = state.get("signal_output", {})
    run_id = state.get("run_id", "unknown")

    # Build signal record
    record = {
        "direction": signal_data.get("direction", "no_trade"),
        "entry": signal_data.get("entry", 0.0),
        "stop_loss": signal_data.get("stop_loss", 0.0),
        "take_profit": signal_data.get("take_profit", 0.0),
        "rr_ratio": signal_data.get("rr_ratio", 0.0),
        "confidence_score": signal_data.get("confidence_score", 0.0),
        "macro_bias": state.get("macro_output", {}).get("bias"),
        "smc_setup": state.get("smc_output", {}).get("setup_type"),
        "risk_verdict": state.get("risk_output", {}).get("verdict"),
        "debate_log": {
            "macro": state.get("macro_output"),
            "smc": state.get("smc_output"),
            "risk": state.get("risk_output"),
            "publisher": state.get("signal_output"),
        },
    }

    # 1. Write to PostgreSQL
    try:
        async with AsyncSessionLocal() as db:
            signal = await crud.create_signal(db, record)
            await db.commit()
            logger.info("Signal saved to DB: id=%s", signal.id)
    except Exception as e:
        logger.error("Failed to save signal to DB: %s", e)

    # 2. Checkpoint to Redis
    try:
        await debate_store.save(run_id, dict(state))
        logger.info("State checkpointed to Redis: run_id=%s", run_id)
    except Exception as e:
        logger.error("Failed to checkpoint to Redis: %s", e)

    # 3. Send to Telegram & Discord in parallel
    broadcast_tasks = []
    
    # Telegram task
    try:
        from telegram.sender import send_signal
        broadcast_tasks.append(send_signal(signal_data))
    except Exception as e:
        logger.warning("Telegram task setup failed: %s", e)

    # Discord task
    broadcast_tasks.append(send_discord_signal(signal_data))

    if broadcast_tasks:
        logger.info("Broadcasting to %d platforms...", len(broadcast_tasks))
        await asyncio.gather(*broadcast_tasks, return_exceptions=True)

    return state


async def _abort_handler(state: AgentState) -> AgentState:
    """Handle aborted trades — log reason, save aborted signal to DB."""
    run_id = state.get("run_id", "unknown")
    reason = state.get("abort_reason", "Unknown reason")
    logger.warning("Pipeline ABORTED for run_id=%s — %s", run_id, reason)

    # Save aborted signal to DB for tracking
    smc = state.get("smc_output", {})
    record = {
        "direction": "no_trade",
        "entry": smc.get("entry", 0.0),
        "stop_loss": smc.get("stop_loss", 0.0),
        "take_profit": smc.get("take_profit", 0.0),
        "rr_ratio": state.get("risk_output", {}).get("rr_ratio", 0.0),
        "confidence_score": 0.0,
        "macro_bias": state.get("macro_output", {}).get("bias"),
        "smc_setup": smc.get("setup_type"),
        "risk_verdict": "abort",
        "debate_log": {
            "macro": state.get("macro_output"),
            "smc": state.get("smc_output"),
            "risk": state.get("risk_output"),
            "abort_reason": reason,
        },
    }

    try:
        async with AsyncSessionLocal() as db:
            await crud.create_signal(db, record)
            await db.commit()
    except Exception as e:
        logger.error("Failed to save aborted signal: %s", e)

    # Checkpoint
    try:
        await debate_store.save(run_id, dict(state))
    except Exception as e:
        logger.error("Failed to checkpoint abort state: %s", e)

    return state


# === Build LangGraph ===
async def _pre_flight_node(state: AgentState) -> AgentState:
    """Check for hard blocks like the Economic Kill-Switch before running LLMs."""
    if state.get("kill_switch_active"):
        state["abort_reason"] = state.get("kill_switch_reason", "News Kill-Switch Active")
    return state

def should_abort_pre_flight(state: AgentState) -> str:
    if state.get("kill_switch_active"):
        return "abort"
    return "continue"

def _build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("pre_flight", _pre_flight_node)
    graph.add_node("macro", _macro_node)
    graph.add_node("smc", _smc_node)
    graph.add_node("risk", _risk_node)
    graph.add_node("publish", _publish_node)
    graph.add_node("save", _save_and_dispatch)
    graph.add_node("abort", _abort_handler)

    # Add edges
    graph.set_entry_point("pre_flight")
    
    graph.add_conditional_edges(
        "pre_flight",
        should_abort_pre_flight,
        {
            "abort": "abort",
            "continue": "macro",
        }
    )
    
    graph.add_edge("macro", "smc")
    graph.add_edge("smc", "risk")

    # Conditional edge after risk
    graph.add_conditional_edges(
        "risk",
        should_abort,
        {
            "abort": "abort",
            "continue": "publish",
        },
    )
    graph.add_edge("publish", "save")
    graph.add_edge("save", END)
    graph.add_edge("abort", END)

    return graph


# Compile the graph
_graph = _build_graph()
app = _graph.compile()


async def run_pipeline(state: AgentState) -> AgentState:
    """Execute the full multi-agent pipeline."""
    logger.info("=== Pipeline START (run_id=%s) ===", state.get("run_id"))
    result = await app.ainvoke(state)
    logger.info("=== Pipeline END (run_id=%s) ===", state.get("run_id"))
    return result
