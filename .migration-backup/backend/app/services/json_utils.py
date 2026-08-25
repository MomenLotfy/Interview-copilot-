"""
Safe parsing of LLM text output into a JSON dict.

LLMs occasionally wrap JSON in markdown fences or add stray whitespace
even when explicitly told not to. This utility strips that defensively
and raises a clear, typed error on genuine failure so callers can
handle it gracefully instead of crashing.
"""

import json
import re

_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


class JSONParseError(ValueError):
    """Raised when LLM output cannot be parsed as a JSON object."""


def extract_json_object(raw_text: str) -> dict:
    """
    Strip markdown code fences (if present) and parse the remaining text
    as a single JSON object. Raises JSONParseError with the offending
    text included for debugging/logging if parsing fails.
    """
    cleaned = _FENCE_RE.sub("", raw_text).strip()

    # If there's leading/trailing prose around the JSON object, try to
    # isolate the outermost {...} block as a last resort.
    if not cleaned.startswith("{"):
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise JSONParseError(f"Could not parse LLM output as JSON: {exc}. Raw output: {raw_text!r}") from exc

    if not isinstance(parsed, dict):
        raise JSONParseError(f"Expected a JSON object, got {type(parsed).__name__}. Raw output: {raw_text!r}")

    return parsed
