"""
Evaluation service (Training Mode).

Comparative scoring: question + reference_answer + user_answer go in,
a rubric-based EvaluationResult comes out.
"""

from app.config import Settings
from app.models.enums import Language
from app.models.schemas import EvaluationResult
from app.prompts.evaluation import EVALUATION_SYSTEM_PROMPT, build_evaluation_user_prompt
from app.services.json_utils import JSONParseError, extract_json_object
from app.services.llm_provider import LLMProvider, LLMProviderError


class EvaluationError(RuntimeError):
    """Raised when evaluation cannot produce a valid result."""


async def evaluate_answer(
    question: str,
    reference_answer: str,
    user_answer: str,
    language: Language,
    llm: LLMProvider,
    settings: Settings,
) -> EvaluationResult:
    user_prompt = build_evaluation_user_prompt(
        question=question,
        reference_answer=reference_answer,
        user_answer=user_answer,
        language=language.value,
    )

    try:
        raw_output = await llm.complete(
            system_prompt=EVALUATION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=settings.llm_temperature_evaluation,
            max_tokens=settings.llm_max_tokens,
        )
    except LLMProviderError as exc:
        raise EvaluationError(f"LLM call failed during evaluation: {exc}") from exc

    try:
        parsed = extract_json_object(raw_output)
    except JSONParseError as exc:
        raise EvaluationError(str(exc)) from exc

    try:
        return EvaluationResult.model_validate(parsed)
    except Exception as exc:  # noqa: BLE001 - convert any Pydantic error to our typed error
        raise EvaluationError(f"LLM output failed schema validation: {exc}") from exc
