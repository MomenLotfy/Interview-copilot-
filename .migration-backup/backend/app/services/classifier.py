"""
Classification service.

Orchestrates: LLM call (category/subcategory/type/difficulty) +
deterministic language detection + deterministic STAR rule, then
validates the combined result through the QuestionClassification schema.
"""

import logging

from app.config import Settings
from app.models.enums import CLOSED_SUBCATEGORIES, Category, Difficulty, QuestionType
from app.models.schemas import QuestionClassification
from app.prompts.classification import (
    build_classification_system_prompt,
    build_classification_user_prompt,
)
from app.services.json_utils import JSONParseError, extract_json_object
from app.services.language_detector import detect_response_language
from app.services.llm_provider import LLMProvider, LLMProviderError
from app.services.star_rules import requires_star as compute_requires_star

logger = logging.getLogger(__name__)


class ClassificationError(RuntimeError):
    """Raised when classification cannot produce a valid result."""


def _coerce_subcategory(category: Category, raw_subcategory: str | None) -> str | None:
    """Validate/normalize subcategory against the closed enum when one applies."""
    if raw_subcategory is None:
        return None
    enum_cls = CLOSED_SUBCATEGORIES.get(category)
    if enum_cls is None:
        # Free-text subcategory (e.g. under kubernetes) — just normalize.
        return raw_subcategory.strip().lower().replace(" ", "_") or None
    try:
        return enum_cls(raw_subcategory.strip().lower()).value
    except ValueError:
        logger.warning(
            "LLM returned subcategory '%s' outside the closed set for category '%s'; dropping it.",
            raw_subcategory,
            category.value,
        )
        return None


async def classify_question(
    question_text: str,
    llm: LLMProvider,
    settings: Settings,
    whisper_language: str | None = None,
) -> QuestionClassification:
    """
    Classify a question end-to-end:
      1. Ask the LLM for category / subcategory / type / difficulty.
      2. Resolve response_language deterministically (never from the LLM).
      3. Resolve requires_star deterministically (never from the LLM).
      4. Validate the combined object through QuestionClassification.
    """
    language = detect_response_language(question_text, whisper_language)

    system_prompt = build_classification_system_prompt()
    user_prompt = build_classification_user_prompt(question_text)

    try:
        raw_output = await llm.complete(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=settings.llm_temperature_classification,
            max_tokens=300,
        )
    except LLMProviderError as exc:
        raise ClassificationError(f"LLM call failed during classification: {exc}") from exc

    try:
        parsed = extract_json_object(raw_output)
    except JSONParseError as exc:
        raise ClassificationError(str(exc)) from exc

    try:
        category = Category(parsed.get("category", ""))
    except ValueError as exc:
        raise ClassificationError(f"LLM returned an invalid category: {parsed.get('category')!r}") from exc

    try:
        question_type = QuestionType(parsed.get("type", ""))
    except ValueError:
        question_type = QuestionType.TECHNICAL  # safe default

    try:
        difficulty = Difficulty(parsed.get("difficulty", Difficulty.JUNIOR.value))
    except ValueError:
        difficulty = Difficulty.JUNIOR

    subcategory = _coerce_subcategory(category, parsed.get("subcategory"))

    star_needed = compute_requires_star(
        category=category,
        subcategory=subcategory,
        question_text=question_text,
    )

    return QuestionClassification(
        category=category,
        subcategory=subcategory,
        type=question_type,
        difficulty=difficulty,
        language=language,
        requires_star=star_needed,
    )
