"""
Pydantic schemas. Every LLM output passes through one of these before it
reaches the frontend — no raw LLM output is ever returned directly.
"""

from pydantic import BaseModel, Field, field_validator

from app.models.enums import (
    AnswerMode,
    Category,
    Difficulty,
    Language,
    QuestionType,
)


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------

class AnalyzeRequest(BaseModel):
    transcript: str = Field(..., min_length=1, description="Question text (from Whisper or typed directly)")
    whisper_language: str | None = Field(
        default=None,
        description="Language reported by Whisper's acoustic detection (e.g. 'ar', 'en'). "
                     "This is the primary signal for response_language when present; "
                     "the transcript's Arabic-character ratio is used only as a fallback "
                     "when no Whisper hint is available.",
    )
    mode: AnswerMode = Field(default=AnswerMode.SHORT, description="short | detailed | star")

    @field_validator("transcript")
    @classmethod
    def transcript_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("transcript must not be empty or whitespace-only")
        return v.strip()


class EvaluateRequest(BaseModel):
    question: str = Field(..., min_length=1)
    reference_answer: str = Field(..., min_length=1)
    user_answer: str = Field(..., min_length=1)
    language: Language = Field(default=Language.EN)

    @field_validator("question", "reference_answer", "user_answer")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("field must not be empty or whitespace-only")
        return v.strip()


# ---------------------------------------------------------------------------
# Transcription
# ---------------------------------------------------------------------------

class TranscribeResponse(BaseModel):
    transcript: str
    whisper_language: str


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------

class QuestionClassification(BaseModel):
    category: Category
    subcategory: str | None = Field(
        default=None,
        description="Closed enum value for sre/soft_skills, free-text slug otherwise (e.g. 'pods').",
    )
    type: QuestionType
    difficulty: Difficulty = Difficulty.JUNIOR
    language: Language
    requires_star: bool = Field(
        ..., description="Set by the deterministic STAR rule, never chosen freely by the LLM."
    )


# ---------------------------------------------------------------------------
# Answer generation
# ---------------------------------------------------------------------------

class InterviewAnswer(BaseModel):
    category: Category
    subcategory: str | None = None
    type: QuestionType
    language: Language
    difficulty: Difficulty
    requires_star: bool
    answer: str
    key_points: list[str] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list)
    common_mistakes: list[str] = Field(default_factory=list)
    strong_interview_point: str | None = None


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------

class EvaluationResult(BaseModel):
    score: int = Field(..., ge=0, le=10)
    technical_correctness: int = Field(..., ge=0, le=10)
    completeness: int = Field(..., ge=0, le=10)
    communication: int = Field(..., ge=0, le=10)
    key_points_covered: list[str] = Field(default_factory=list)
    missing_points: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    better_answer: str


# ---------------------------------------------------------------------------
# Knowledge base record (internal representation, not an API response)
# ---------------------------------------------------------------------------

class KnowledgeBaseQuestion(BaseModel):
    question: str
    category: Category
    subcategory: str
    difficulty: Difficulty = Difficulty.JUNIOR
    expected_concepts: list[str] = Field(default_factory=list)
    ideal_answer: str
    key_points: list[str] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list)
    common_mistakes: list[str] = Field(default_factory=list)
