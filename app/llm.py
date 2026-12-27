"""DeepSeek chat client."""

from __future__ import annotations

from typing import Any

from openai import OpenAI


class LLM:
    """Thin OpenAI-compatible wrapper."""

    def __init__(self, cfg: dict[str, Any]) -> None:
        llm = cfg.get("llm") or {}
        self.model = str(llm.get("model") or "deepseek-chat")
        self.client = OpenAI(
            api_key=str(llm.get("api_key") or ""),
            base_url=str(llm.get("base_url") or "https://api.deepseek.com"),
        )

    def chat(self, messages: list[dict[str, str]], *, temperature: float = 0.4) -> str:
        """Return the assistant text for a chat completion."""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
        )
        choice = response.choices[0].message
        return str(choice.content or "").strip()
