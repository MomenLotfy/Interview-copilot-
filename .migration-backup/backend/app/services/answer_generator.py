"""
Answer generation service.

Takes an already-resolved QuestionClassification (category, subcategory,
type, difficulty, language, requires_star are all decided upstream) and
produces a validated InterviewAnswer.
"""

from app.config import Settings
from app.models.enums import AnswerMode
from app.models.schemas import InterviewAnswer, QuestionClassification
from app.prompts.answer_generation import (
    ANSWER_GENERATION_SYSTEM_PROMPT,
    build_answer_generation_user_prompt,
)
from app.services.json_utils import JSONParseError, extract_json_object
from app.services.knowledge_base import find_best_match, format_context
from app.services.llm_provider import LLMProvider, LLMProviderError


class AnswerGenerationError(RuntimeError):
    """Raised when answer generation cannot produce a valid result."""


async def generate_answer(
    question_text: str,
    classification: QuestionClassification,
    llm: LLMProvider,
    settings: Settings,
    answer_mode: AnswerMode = AnswerMode.SHORT,
) -> InterviewAnswer:
    kb_match = find_best_match(
        question_text,
        category=classification.category,
        subcategory=classification.subcategory,
    )
    context = format_context(kb_match)

    user_prompt = build_answer_generation_user_prompt(
        question=question_text,
        category=classification.category.value,
        subcategory=classification.subcategory,
        type_=classification.type.value,
        difficulty=classification.difficulty.value,
        language=classification.language.value,
        requires_star=classification.requires_star,
        answer_mode=answer_mode.value,
        knowledge_base_context=context,
    )

    try:
        raw_output = await llm.complete(
            system_prompt=ANSWER_GENERATION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=settings.llm_temperature_generation,
            max_tokens=settings.llm_max_tokens,
        )
    except LLMProviderError as exc:
        raise AnswerGenerationError(f"LLM call failed during answer generation: {exc}") from exc

    try:
        parsed = extract_json_object(raw_output)
    except JSONParseError as exc:
        raise AnswerGenerationError(str(exc)) from exc

    try:
        return InterviewAnswer(
            category=classification.category,
            subcategory=classification.subcategory,
            type=classification.type,
            language=classification.language,
            difficulty=classification.difficulty,
            requires_star=classification.requires_star,
            answer=parsed.get("answer", ""),
            key_points=parsed.get("key_points", []),
            follow_up_questions=parsed.get("follow_up_questions", []),
            common_mistakes=parsed.get("common_mistakes", []),
            strong_interview_point=parsed.get("strong_interview_point"),
        )
    except Exception as exc:  # noqa: BLE001 - convert any Pydantic error to our typed error
        raise AnswerGenerationError(f"LLM output failed schema validation: {exc}") from exc
