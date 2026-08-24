"""
Language detection utility.

Deliberately NOT delegated to the LLM. The response_language passed to
the LLM must already be decided before the LLM sees the question — the
LLM only has to obey it.

Design (v2 — Whisper-primary):
    Whisper already ran full acoustic language detection on the actual
    audio, which is a fundamentally stronger signal than guessing from
    a handful of transcribed characters — especially for short
    questions or Arabic sentences that happen to contain one long
    English technical term (e.g. "CrashLoopBackOff"), which can skew a
    pure character-ratio heuristic.

    1. If a Whisper-reported language is available and resolves to
       "ar" or "en", trust it directly.
    2. Only when no usable Whisper hint exists (e.g. testing directly
       against typed transcript text, or an unrecognized Whisper code)
       does the Arabic-character-ratio heuristic take over as a
       fallback.
"""

import re

from app.models.enums import Language

# Arabic block + Arabic presentation forms (covers standard Arabic text).
_ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
# Count only alphabetic-ish characters (Arabic + Latin) as the denominator,
# so punctuation/numbers/whitespace don't dilute the ratio.
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")

ARABIC_RATIO_HIGH = 0.6
ARABIC_RATIO_LOW = 0.2


def arabic_character_ratio(text: str) -> float:
    """Return the fraction of letter characters (Arabic + Latin) that are Arabic."""
    arabic_count = len(_ARABIC_CHAR_RE.findall(text))
    latin_count = len(_LATIN_CHAR_RE.findall(text))
    total_letters = arabic_count + latin_count
    if total_letters == 0:
        return 0.0
    return arabic_count / total_letters


def _resolve_whisper_hint(whisper_language: str | None) -> Language | None:
    """Normalize a Whisper language code to our closed Language enum, if possible."""
    if not whisper_language:
        return None
    normalized = whisper_language.strip().lower()
    if normalized.startswith("ar"):
        return Language.AR
    if normalized.startswith("en"):
        return Language.EN
    return None  # Whisper reported something else (or nothing usable) — fall through


def detect_response_language(transcript: str, whisper_language: str | None = None) -> Language:
    """
    Resolve the response_language for a given transcript.

    Whisper is the primary signal: it ran acoustic language detection on
    the real audio, which handles Arabic/English code-switching far more
    reliably than a character-count heuristic on the transcript text ever
    could. The text-ratio heuristic is a fallback for when no Whisper hint
    is available (e.g. this function being called directly on typed text,
    or in tests) — it is never used to override a valid Whisper hint.
    """
    whisper_hint = _resolve_whisper_hint(whisper_language)
    if whisper_hint is not None:
        return whisper_hint

    # No usable Whisper hint — fall back to the character-ratio heuristic.
    ratio = arabic_character_ratio(transcript)
    if ratio >= ARABIC_RATIO_HIGH:
        return Language.AR
    if ratio <= ARABIC_RATIO_LOW:
        return Language.EN
    # Mixed band with no Whisper hint to break the tie — lean with the ratio.
    return Language.AR if ratio >= 0.5 else Language.EN
