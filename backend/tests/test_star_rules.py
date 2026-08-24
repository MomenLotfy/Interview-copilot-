from app.models.enums import Category
from app.services.star_rules import requires_star


class TestRequiresStar:
    def test_behavioral_always_true(self):
        assert requires_star(Category.BEHAVIORAL, subcategory="motivation") is True

    def test_soft_skills_always_true(self):
        assert requires_star(Category.SOFT_SKILLS, subcategory="communication") is True

    def test_sre_incident_management_true(self):
        assert requires_star(Category.SRE, subcategory="incident_management") is True

    def test_sre_postmortem_rca_true(self):
        assert requires_star(Category.SRE, subcategory="postmortem_rca") is True

    def test_sre_on_call_true(self):
        assert requires_star(Category.SRE, subcategory="on_call") is True

    def test_sre_error_budget_false(self):
        # error_budget is a concept question by default, not experience-based.
        assert requires_star(Category.SRE, subcategory="error_budget") is False

    def test_sre_capacity_planning_false(self):
        assert requires_star(Category.SRE, subcategory="capacity_planning") is False

    def test_pure_technical_conceptual_question_false(self):
        assert requires_star(Category.KUBERNETES, subcategory="pods", question_text="What is a Pod?") is False

    def test_experience_marker_overrides_technical_category_english(self):
        text = "Tell me about a time you dealt with a production incident."
        assert requires_star(Category.SRE, subcategory="error_budget", question_text=text) is True

    def test_experience_marker_overrides_technical_category_arabic(self):
        text = "احكيلي عن موقف اختلفت فيه مع زميلك في قرار تقني."
        assert requires_star(Category.LINUX, subcategory="processes", question_text=text) is True

    def test_unknown_sre_subcategory_does_not_crash(self):
        # A subcategory string that isn't a valid SreSubcategory should be handled gracefully.
        assert requires_star(Category.SRE, subcategory="not_a_real_subcategory") is False

    def test_no_subcategory_no_marker_false(self):
        assert requires_star(Category.DOCKER, subcategory=None, question_text="What is a Docker image layer?") is False
