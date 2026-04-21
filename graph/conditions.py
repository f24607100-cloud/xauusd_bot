"""
Conditional edge functions for the LangGraph pipeline.
"""

from graph.state import AgentState


def should_abort(state: AgentState) -> str:
    """Route to 'abort' or 'continue' based on risk manager verdict."""
    if state.get("abort"):
        return "abort"
    return "continue"
