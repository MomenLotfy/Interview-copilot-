"""
Speech-to-text service using faster-whisper (local, offline — no audio ever
leaves the machine).

The model is loaded lazily and cached process-wide: the first transcription
request pays the model-load cost, every request after that reuses it. This
keeps startup fast and avoids loading a model the user might never need if
they only use the typed-transcript flow.
"""

import asyncio
import logging
import tempfile
from pathlib import Path

from app.config import Settings

logger = logging.getLogger(__name__)


class TranscriptionError(RuntimeError):
    """Raised when audio cannot be transcribed."""


class WhisperTranscriber:
    """
    Thin wrapper around faster-whisper. Kept as a class (rather than bare
    module functions) so tests can substitute a fake transcriber without
    monkeypatching module internals.
    """

    def __init__(self, settings: Settings):
        self._settings = settings
        self._model = None  # lazy-loaded on first use

    def _load_model(self):
        if self._model is not None:
            return self._model
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:  # pragma: no cover
            raise TranscriptionError(
                "The 'faster-whisper' package is not installed. Add it to requirements.txt."
            ) from exc

        logger.info(
            "Loading Whisper model '%s' (device=%s, compute_type=%s)...",
            self._settings.whisper_model,
            self._settings.whisper_device,
            self._settings.whisper_compute_type,
        )
        try:
            self._model = WhisperModel(
                self._settings.whisper_model,
                device=self._settings.whisper_device,
                compute_type=self._settings.whisper_compute_type,
            )
        except Exception as exc:  # noqa: BLE001 - covers network failures downloading model weights,
            # missing local cache, unsupported device/compute_type, etc. — all should be a
            # clean 502 to the caller, never an unhandled 500.
            raise TranscriptionError(
                f"Could not load Whisper model '{self._settings.whisper_model}': {exc}. "
                "If this is the first run, the model weights need to download from Hugging Face "
                "(requires internet access once); after that it's cached locally and works offline."
            ) from exc
        return self._model

    def _transcribe_sync(self, audio_path: str) -> tuple[str, str]:
        """Blocking transcription call — run in a thread from async code."""
        model = self._load_model()
        try:
            segments, info = model.transcribe(audio_path, beam_size=5)
            text = " ".join(segment.text.strip() for segment in segments).strip()
        except Exception as exc:  # noqa: BLE001 - surface as our typed error
            raise TranscriptionError(f"Whisper transcription failed: {exc}") from exc

        if not text:
            raise TranscriptionError("Transcription produced no text — the audio may be silent or too short.")

        return text, info.language

    async def transcribe(self, audio_bytes: bytes, filename_hint: str = "audio.webm") -> tuple[str, str]:
        """
        Transcribe raw audio bytes. Returns (transcript, whisper_language).
        Runs the blocking faster-whisper call in a worker thread so it
        doesn't block the FastAPI event loop.
        """
        suffix = Path(filename_hint).suffix or ".webm"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
            tmp.write(audio_bytes)
            tmp.flush()
            return await asyncio.to_thread(self._transcribe_sync, tmp.name)


_transcriber_instance: WhisperTranscriber | None = None


def get_transcriber(settings: Settings) -> WhisperTranscriber:
    """Process-wide singleton so the (potentially large) model loads only once."""
    global _transcriber_instance
    if _transcriber_instance is None:
        _transcriber_instance = WhisperTranscriber(settings)
    return _transcriber_instance
