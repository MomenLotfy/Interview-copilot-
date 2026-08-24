import pytest
from pydantic import ValidationError

from app.models.enums import (
    AnswerMode,
    Category,
    Difficulty,
    Language,
    QuestionType,
)
from app.models.schemas import (
    AnalyzeRequest,
    EvaluateRequest,
    EvaluationResult,
    InterviewAnswer,
    KnowledgeBaseQuestion,
    QuestionClassification,
)


class TestAnalyzeRequest:
    def test_valid_request(self):
        req = AnalyzeRequest(transcript="What is a Pod?")
        assert req.transcript == "What is a Pod?"
        assert req.mode == AnswerMode.SHORT  # default

    def test_blank_transcript_rejected(self):
        with pytest.raises(ValidationError):
            AnalyzeRequest(transcript="   ")

    def test_empty_transcript_rejected(self):
        with pytest.raises(ValidationError):
            AnalyzeRequest(transcript="")

    def test_transcript_is_stripped(self):
        req = AnalyzeRequest(transcript="  What is a Pod?  ")
        assert req.transcript == "What is a Pod?"


class TestEvaluateRequest:
    def test_valid_request(self):
        req = EvaluateRequest(
            question="What is a Pod?",
            reference_answer="A pod is...",
            user_answer="I think it's...",
        )
        assert req.language == Language.EN  # default

    def test_blank_field_rejected(self):
        with pytest.raises(ValidationError):
            EvaluateRequest(question="   ", reference_answer="x", user_answer="y")


class TestQuestionClassification:
    def test_valid(self):
        c = QuestionClassification(
            category=Category.SRE,
            subcategory="incident_management",
            type=QuestionType.BEHAVIORAL,
            difficulty=Difficulty.JUNIOR,
            language=Language.EN,
            requires_star=True,
        )
        assert c.category == Category.SRE

    def test_invalid_category_rejected(self):
        with pytest.raises(ValidationError):
            QuestionClassification(
                category="not_a_real_category",
                type=QuestionType.TECHNICAL,
                language=Language.EN,
                requires_star=False,
            )

    def test_requires_star_is_mandatory(self):
        with pytest.raises(ValidationError):
            QuestionClassification(
                category=Category.LINUX,
                type=QuestionType.TECHNICAL,
                language=Language.EN,
            )


class TestEvaluationResult:
    def test_valid(self):
        r = EvaluationResult(
            score=8,
            technical_correctness=8,
            completeness=7,
            communication=9,
            better_answer="A slightly improved answer.",
        )
        assert r.score == 8

    def test_score_above_ten_rejected(self):
        with pytest.raises(ValidationError):
            EvaluationResult(
                score=11,
                technical_correctness=8,
                completeness=7,
                communication=9,
                better_answer="x",
            )

    def test_score_below_zero_rejected(self):
        with pytest.raises(ValidationError):
            EvaluationResult(
                score=-1,
                technical_correctness=8,
                completeness=7,
                communication=9,
                better_answer="x",
            )

    def test_missing_better_answer_rejected(self):
        with pytest.raises(ValidationError):
            EvaluationResult(score=8, technical_correctness=8, completeness=7, communication=9)


class TestInterviewAnswer:
    def test_valid_minimal(self):
        a = InterviewAnswer(
            category=Category.KUBERNETES,
            type=QuestionType.TECHNICAL,
            language=Language.EN,
            difficulty=Difficulty.JUNIOR,
            requires_star=False,
            answer="A Pod is the smallest deployable unit in Kubernetes.",
        )
        assert a.key_points == []  # default factory


class TestKnowledgeBaseQuestion:
    def test_valid(self):
        q = KnowledgeBaseQuestion(
            question="What is a Pod?",
            category=Category.KUBERNETES,
            subcategory="pods",
            ideal_answer="A Pod is...",
        )
        assert q.difficulty == Difficulty.JUNIOR  # default
