"""
LLM provider abstraction.

Only Anthropic is actually implemented for the MVP, but the interface
allows adding OpenAI / Gemini later without touching classification,
answer_generation, or evaluation code.
"""

from abc import ABC, abstractmethod

from app.config import Settings


class LLMProviderError(RuntimeError):
    """Raised when the LLM call fails or returns something unusable."""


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


class AnthropicProvider(LLMProvider):
    def __init__(self, settings: Settings):
        self._settings = settings
        self._model = settings.llm_model or "claude-sonnet-4-6"

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1500,
    ) -> str:
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover
            raise LLMProviderError(
                "The 'anthropic' package is not installed. Add it to requirements.txt."
            ) from exc

        if not self._settings.llm_api_key:
            raise LLMProviderError("LLM_API_KEY is not set in the environment.")

        client = anthropic.AsyncAnthropic(api_key=self._settings.llm_api_key)
        try:
            response = await client.messages.create(
                model=self._model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )
        except Exception as exc:  # noqa: BLE001 - surface as a provider error
            raise LLMProviderError(f"Anthropic API call failed: {exc}") from exc

        text_blocks = [block.text for block in response.content if getattr(block, "type", None) == "text"]
        if not text_blocks:
            raise LLMProviderError("Anthropic response contained no text content.")
        return "".join(text_blocks)


class OpenAIProvider(LLMProvider):  # pragma: no cover - not wired up in MVP
    """Placeholder for future OpenAI support. Same interface as AnthropicProvider."""

    def __init__(self, settings: Settings):
        self._settings = settings

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1500,
    ) -> str:
        raise LLMProviderError("OpenAI provider is not implemented yet. Set LLM_PROVIDER=anthropic.")


class GeminiProvider(LLMProvider):  # pragma: no cover - not wired up in MVP
    """Placeholder for future Gemini support. Same interface as AnthropicProvider."""

    def __init__(self, settings: Settings):
        self._settings = settings

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1500,
    ) -> str:
        raise LLMProviderError("Gemini provider is not implemented yet. Set LLM_PROVIDER=anthropic.")


_PROVIDERS: dict[str, type[LLMProvider]] = {
    "anthropic": AnthropicProvider,
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
}


def get_llm_provider(settings: Settings) -> LLMProvider:
    provider_cls = _PROVIDERS.get(settings.llm_provider.lower())
    if provider_cls is None:
        raise LLMProviderError(
            f"Unknown LLM_PROVIDER '{settings.llm_provider}'. Valid options: {list(_PROVIDERS)}"
        )
    return provider_cls(settings)
