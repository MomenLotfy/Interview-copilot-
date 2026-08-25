import pytest
from fastapi.testclient import TestClient

from app.services.llm_provider import LLMProvider


class FakeLLMProvider(LLMProvider):
    """
    Returns pre-programmed responses in call order, so tests never hit a
    real LLM API. Each call to `.complete()` pops the next response off
    the queue.
    """

    def __init__(self, responses: list[str]):
        self._responses = list(responses)
        self.calls: list[dict] = []

    async def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.0, max_tokens: int = 1500) -> str:
        self.calls.append({"system_prompt": system_prompt, "user_prompt": user_prompt})
        if not self._responses:
            raise AssertionError("FakeLLMProvider ran out of programmed responses")
        return self._responses.pop(0)


@pytest.fixture
def client_with_fake_llm(monkeypatch):
    """
    Returns a (TestClient, set_responses) pair. Call set_responses([...])
    before making a request to program what the fake LLM returns, in order.
    """
    import app.main as main_module

    fake_provider_holder: dict = {"provider": None}

    def _fake_get_llm_provider(settings):
        return fake_provider_holder["provider"]

    monkeypatch.setattr(main_module, "get_llm_provider", _fake_get_llm_provider)

    def set_responses(responses: list[str]) -> FakeLLMProvider:
        provider = FakeLLMProvider(responses)
        fake_provider_holder["provider"] = provider
        return provider

    client = TestClient(main_module.app)
    return client, set_responses


class FakeTranscriber:
    """Programmed (transcript, language) pairs, popped in call order — no real Whisper model loaded."""

    def __init__(self, results: list[tuple[str, str]] | None = None, error: Exception | None = None):
        self._results = list(results or [])
        self._error = error
        self.calls: list[bytes] = []

    async def transcribe(self, audio_bytes: bytes, filename_hint: str = "audio.webm") -> tuple[str, str]:
        self.calls.append(audio_bytes)
        if self._error is not None:
            raise self._error
        if not self._results:
            raise AssertionError("FakeTranscriber ran out of programmed results")
        return self._results.pop(0)


@pytest.fixture
def client_with_fake_transcriber(monkeypatch):
    """
    Returns a (TestClient, set_result) pair for testing /api/interview/transcribe
    without loading a real Whisper model or touching the network.
    """
    import app.main as main_module

    fake_transcriber_holder: dict = {"transcriber": None}

    def _fake_get_transcriber(settings):
        return fake_transcriber_holder["transcriber"]

    monkeypatch.setattr(main_module, "get_transcriber", _fake_get_transcriber)

    def set_result(transcript: str, language: str) -> FakeTranscriber:
        fake = FakeTranscriber(results=[(transcript, language)])
        fake_transcriber_holder["transcriber"] = fake
        return fake

    def set_error(error: Exception) -> FakeTranscriber:
        fake = FakeTranscriber(error=error)
        fake_transcriber_holder["transcriber"] = fake
        return fake

    client = TestClient(main_module.app)
    return client, set_result, set_error
