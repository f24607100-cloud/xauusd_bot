"""
Unified async LLM client — routes to Claude API or Ollama based on settings.
"""

import logging
from typing import Optional

import httpx
from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from config.settings import settings

logger = logging.getLogger(__name__)


class LLMClient:
    """Dual-backend LLM client: Anthropic Claude or local Ollama."""

    def __init__(self):
        self.backend = settings.LLM_BACKEND
        if self.backend == "claude":
            self.claude_client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        elif self.backend == "openai":
            self.openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.http_client = httpx.AsyncClient(timeout=120.0)

    async def complete(self, system: str, user: str) -> str:
        """
        Send a system + user message pair and return the assistant text.

        Args:
            system: The system prompt.
            user: The user message (typically JSON context).

        Returns:
            Raw string response from the LLM.
        """
        if self.backend == "claude":
            return await self._call_claude(system, user)
        elif self.backend == "ollama":
            return await self._call_ollama(system, user)
        elif self.backend == "openai":
            return await self._call_openai(system, user)
        else:
            raise ValueError(f"Unknown LLM backend: {self.backend}")

    async def _call_claude(self, system: str, user: str) -> str:
        """Call the Anthropic Claude API."""
        logger.info("Calling Claude API (model=%s)", settings.CLAUDE_MODEL)
        response = await self.claude_client.messages.create(
            model=settings.CLAUDE_MODEL,
            max_tokens=1500,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return response.content[0].text

    async def _call_openai(self, system: str, user: str) -> str:
        """Call the OpenAI API."""
        logger.info("Calling OpenAI API (model=%s)", settings.OPENAI_MODEL)
        response = await self.openai_client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_tokens=1500,
        )
        return response.choices[0].message.content

    async def _call_ollama(self, system: str, user: str) -> str:
        """Call local Ollama API."""
        logger.info("Calling Ollama (model=%s)", settings.OLLAMA_MODEL)
        url = f"{settings.OLLAMA_BASE_URL}/api/generate"
        payload = {
            "model": settings.OLLAMA_MODEL,
            "system": system,
            "prompt": user,
            "stream": False,
        }
        response = await self.http_client.post(url, json=payload)
        response.raise_for_status()
        return response.json()["response"]

    async def close(self):
        """Cleanup HTTP client."""
        await self.http_client.aclose()


# Module-level singleton
llm_client = LLMClient()
