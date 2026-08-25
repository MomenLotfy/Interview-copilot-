"""
LLM provider abstraction.

Supports Anthropic and Groq providers behind a common interface.

Design goals:
- Keep provider-specific SDK code isolated.
- Never return empty/invalid text to the application.
- Normalize provider responses into a plain string.
- Provide useful errors for debugging.
"""

from abc import ABC, abstractmethod
from typing import Any

from app.config import Settings


class LLMProviderError(RuntimeError):
    """Raised when the LLM call fails or returns unusable output."""


class LLMProvider(ABC):
    """Common interface every concrete provider must implement."""

    @abstractmethod
    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1500,
    ) -> str:
        """Return the raw text completion for a single-turn prompt."""
        raise NotImplementedError


def _normalize_text(value: Any) -> str:
    """
    Convert a provider response content value into clean text.

    Groq/OpenAI-style responses normally return a string, but keeping
    normalization here makes the provider layer safer against SDK changes.
    """
    if value is None:
        return ""

    if isinstance(value, str):
        return value.strip()

    # Defensive support for content represented as a list of blocks.
    if isinstance(value, list):
        parts: list[str] = []

        for item in value:
            if isinstance(item, str):
                parts.append(item)
                continue

            if isinstance(item, dict):
                text = item.get("text")
                if isinstance(text, str):
                    parts.append(text)

        return "".join(parts).strip()

    return str(value).strip()


class AnthropicProvider(LLMProvider):
    """Anthropic provider using the official Anthropic Python SDK."""

    def __init__(self, settings: Settings):
        self._settings = settings
        # No silent fallback. The previous `claude-sonnet-4-6` hardcoding
        # could mask a misconfigured env. Surface the problem instead.
        self._model = settings.llm_model.strip()
        if not self._model:
            raise LLMProviderError(
                "LLM_MODEL is not set. Configure it in backend/.env "
                "(e.g. LLM_MODEL=claude-sonnet-4-6) or via Replit Secrets."
            )

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1500,
    ) -> str:
        try:
            import anthropic
        except ImportError as exc:
            raise LLMProviderError(
                "The 'anthropic' package is not installed. "
                "Add it to requirements.txt."
            ) from exc

        if not self._settings.llm_api_key:
            raise LLMProviderError(
                "LLM_API_KEY is not set in the environment."
            )

        client = anthropic.AsyncAnthropic(
            api_key=self._settings.llm_api_key
        )

        try:
            response = await client.messages.create(
                model=self._model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": user_prompt,
                    }
                ],
            )
        except Exception as exc:
            raise LLMProviderError(
                f"Anthropic API call failed: {exc}"
            ) from exc

        text_blocks: list[str] = []

        for block in response.content:
            if getattr(block, "type", None) != "text":
                continue

            text = getattr(block, "text", None)

            if isinstance(text, str) and text.strip():
                text_blocks.append(text.strip())

        text = "".join(text_blocks).strip()

        if not text:
            raise LLMProviderError(
                "Anthropic response contained no usable text content."
            )

        return text


class GroqProvider(LLMProvider):
    """Groq provider using the official Groq Python SDK."""

    def __init__(self, settings: Settings):
        self._settings = settings

        # The model must come from the environment. We refuse to silently
        # substitute a hardcoded model — the previously used
        # `llama-3.1-8b-instant` was retired by Groq and would 404.
        self._model = settings.llm_model.strip()

        if not self._model:
            raise LLMProviderError(
                "LLM_MODEL is not set. Configure it in backend/.env "
                "(e.g. LLM_MODEL=llama-3.3-70b-versatile) or via Replit Secrets."
            )

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1500,
    ) -> str:
        try:
            from groq import AsyncGroq
        except ImportError as exc:
            raise LLMProviderError(
                "The 'groq' package is not installed. "
                "Run: pip install groq"
            ) from exc

        api_key = self._settings.llm_api_key.strip()

        if not api_key:
            raise LLMProviderError(
                "LLM_API_KEY is not set in the environment."
            )

        client = AsyncGroq(api_key=api_key)

        try:
            response = await client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": user_prompt,
                    },
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception as exc:
            # Surface a useful category (auth, rate limit, network, model) so
            # the frontend can show a meaningful error and the operator can
            # diagnose without a stack trace.
            raise LLMProviderError(
                f"Groq API call failed "
                f"(model={self._model}, provider=groq): {exc}"
            ) from exc

        if response is None:
            raise LLMProviderError(
                f"Groq returned a null response (model={self._model})."
            )

        if not response.choices:
            raise LLMProviderError(
                f"Groq returned no choices "
                f"(model={self._model})."
            )

        choice = response.choices[0]

        message = getattr(choice, "message", None)

        if message is None:
            raise LLMProviderError(
                f"Groq returned a choice without a message "
                f"(model={self._model})."
            )

        raw_content = getattr(message, "content", None)
        text = _normalize_text(raw_content)

        if not text:
            finish_reason = getattr(choice, "finish_reason", None)

            raise LLMProviderError(
                "Groq response contained no usable text content. "
                f"model={self._model}, "
                f"finish_reason={finish_reason!r}"
            )

        return text


class OpenAIProvider(LLMProvider):
    """Placeholder for future OpenAI support."""

    def __init__(self, settings: Settings):
        self._settings = settings

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1500,
    ) -> str:
        raise LLMProviderError(
            "OpenAI provider is not implemented yet."
        )


class GeminiProvider(LLMProvider):
    """Placeholder for future Gemini support."""

    def __init__(self, settings: Settings):
        self._settings = settings

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1500,
    ) -> str:
        raise LLMProviderError(
            "Gemini provider is not implemented yet."
        )


_PROVIDERS: dict[str, type[LLMProvider]] = {
    "anthropic": AnthropicProvider,
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
    "groq": GroqProvider,
}


def get_llm_provider(settings: Settings) -> LLMProvider:
    """
    Return the configured LLM provider.

    Provider is selected using LLM_PROVIDER from .env.
    """

    provider_name = settings.llm_provider.strip().lower()

    provider_cls = _PROVIDERS.get(provider_name)

    if provider_cls is None:
        raise LLMProviderError(
            f"Unknown LLM_PROVIDER '{settings.llm_provider}'. "
            f"Valid options: {list(_PROVIDERS)}"
        )

    return provider_cls(settings)
