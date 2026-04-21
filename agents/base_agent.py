"""
Abstract base agent class for all LLM agents in the pipeline.
"""

import json
import logging
from abc import ABC, abstractmethod
from pathlib import Path

from graph.state import AgentState
from llm.client import llm_client
from llm.parser import parse_agent_output, AgentOutputParseError

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Abstract base class for pipeline agents."""

    name: str = "base"

    def __init__(self):
        prompt_path = Path(__file__).parent.parent / "llm" / "prompts" / f"{self.name}.txt"
        if prompt_path.exists():
            self.system_prompt = prompt_path.read_text(encoding="utf-8")
        else:
            logger.warning("Prompt file not found: %s", prompt_path)
            self.system_prompt = ""

    @abstractmethod
    async def run(self, state: AgentState) -> AgentState:
        """Execute this agent's logic and return updated state."""
        ...

    async def _call_llm(self, user_content: str, schema: dict) -> dict:
        """
        Call the LLM and parse the output.

        Args:
            user_content: User message (typically JSON).
            schema: Required keys for validation.

        Returns:
            Parsed dict from LLM response.

        Raises:
            AgentOutputParseError: If output can't be parsed.
        """
        raw = await llm_client.complete(self.system_prompt, user_content)
        logger.info("[%s] Raw LLM response length: %d", self.name, len(raw))
        return parse_agent_output(raw, schema)
