"""
Speech-to-text service using faster-whisper (local, offline — no audio ever
leaves the machine).

The model is loaded lazily and cached process-wide: the first transcription
request pays the model-load cost, every request after that reuses it.

Silence/short audio handling
----------------------------
Earlier versions of this service raised `TranscriptionError` whenever Whisper
returned no text. That made silence look identical to a real failure, which
caused two problems:

1. The frontend had to special-case "no speech" errors just to avoid
   spamming the user with red error panels during normal quiet stretches.
2. Operators could not tell from the logs whether the pipeline broke or the
   user just wasn't speaking.

We now distinguish the two cases explicitly:

- **Silent / too short to recognise** → return `("", info.language)`. The
  caller (and the UI) treats an empty transcript as "no question yet" — the
  normal Copilot behavior of keep-listening, not an error.
- **Anything else that goes wrong** (model won't load, file unreadable,
  Whisper crashes mid-decoding) → still raise `TranscriptionError` so the
  FastAPI layer returns a clean 502 with a useful message.
"""

import asyncio
import logging
import tempfile
from pathlib import Path

from app.config import Settings

logger = logging.getLogger(__name__)


class TranscriptionError(RuntimeError):
    """Raised when audio cannot be transcribed for a *real* reason.

    Silent / too-short audio is NOT a TranscriptionError — it returns an
    empty transcript so the caller can treat it as "no speech detected yet".
    """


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

        # NOTE: empty text is *expected* for silent / very short audio. We
        # return it as-is (with the detected language, defaulting to "en"
        # if Whisper didn't commit to one) so the frontend can treat
        # "nothing to analyze yet" as a normal keep-listening state instead
        # of a red error panel.
        language = getattr(info, "language", None) or "en"
        return text, language

    async def transcribe(self, audio_bytes: bytes, filename_hint: str = "audio.webm") -> tuple[str, str]:
        """
        Transcribe raw audio bytes. Returns (transcript, whisper_language).

        Returns `("", "<lang>")` for silent audio — that is NOT an error.
        Raises `TranscriptionError` only for genuine transcription failures.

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
