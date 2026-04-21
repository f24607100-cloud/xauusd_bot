"""
Parse and validate JSON output from LLM agent responses.
"""

import json
import re
import logging

logger = logging.getLogger(__name__)


class AgentOutputParseError(Exception):
    """Raised when agent output cannot be parsed or validated."""

    def __init__(self, message: str, raw: str):
        super().__init__(message)
        self.raw = raw


def parse_agent_output(raw: str, schema: dict) -> dict:
    """
    Parse agent output as JSON, validating required keys.

    Args:
        raw: Raw string response from LLM.
        schema: Dict mapping required key names to expected types (used for presence check).

    Returns:
        Parsed and validated dict.

    Raises:
        AgentOutputParseError: If parsing or validation fails.
    """
    parsed = None

    # Attempt 1: direct JSON parse
    try:
        parsed = json.loads(raw.strip())
    except json.JSONDecodeError:
        pass

    # Attempt 2: extract JSON block from markdown fences
    if parsed is None:
        match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", raw, re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                pass

    # Attempt 3: find first { ... } block
    if parsed is None:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group(0))
            except json.JSONDecodeError:
                pass

    if parsed is None:
        raise AgentOutputParseError(
            "Could not parse any JSON from agent output", raw=raw
        )

    # Validate required keys
    missing_keys = [key for key in schema if key not in parsed]
    if missing_keys:
        raise AgentOutputParseError(
            f"Missing required keys: {missing_keys}", raw=raw
        )

    return parsed
