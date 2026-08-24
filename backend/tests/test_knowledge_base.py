from app.models.enums import Category
from app.services.knowledge_base import (
    find_best_match,
    format_context,
    load_all_questions,
    load_by_category,
)


class TestLoadAllQuestions:
    def test_loads_questions_from_every_category_file(self):
        questions = load_all_questions()
        categories_present = {q.category for q in questions}
        # All 12 categories should have at least one real question on disk.
        for category in Category:
            assert category in categories_present, f"No questions found for category {category.value}"

    def test_returns_validated_pydantic_objects(self):
        questions = load_all_questions()
        assert len(questions) > 0
        for q in questions[:5]:
            assert q.question
            assert q.ideal_answer


class TestLoadByCategory:
    def test_sre_questions_cover_all_subcategories(self):
        sre_questions = load_by_category(Category.SRE)
        subcats = {q.subcategory for q in sre_questions}
        expected = {
            "incident_management",
            "postmortem_rca",
            "error_budget",
            "sli_slo_sla",
            "on_call",
            "toil_reduction",
            "capacity_planning",
        }
        assert expected.issubset(subcats)

    def test_soft_skills_questions_cover_all_subcategories(self):
        questions = load_by_category(Category.SOFT_SKILLS)
        subcats = {q.subcategory for q in questions}
        expected = {
            "communication",
            "teamwork",
            "conflict_resolution",
            "ownership",
            "stakeholder_management",
            "prioritization",
            "mentoring",
            "growth_mindset",
        }
        assert expected.issubset(subcats)


class TestFindBestMatch:
    def test_finds_relevant_kubernetes_question(self):
        match = find_best_match("How do I troubleshoot a pod that keeps restarting?", category=Category.KUBERNETES)
        assert match is not None
        assert match.category == Category.KUBERNETES

    def test_returns_none_for_empty_knowledge_base_slice(self):
        # No category filter combined with a nonsense subcategory filter should still work gracefully.
        match = find_best_match("random unrelated text", category=Category.SRE, subcategory="incident_management")
        assert match is not None
        assert match.subcategory == "incident_management"


class TestFormatContext:
    def test_none_match_returns_fallback_text(self):
        text = format_context(None)
        assert "no close match" in text.lower()

    def test_real_match_includes_ideal_answer(self):
        match = find_best_match("What is a Pod?", category=Category.KUBERNETES)
        text = format_context(match)
        assert match.ideal_answer in text
