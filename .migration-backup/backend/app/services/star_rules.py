"""
Deterministic rule for `requires_star`.

The LLM decides category/subcategory/type/difficulty, but NEVER decides
whether an answer must follow the STAR structure — that's a fixed rule
so the UI behaves consistently across calls.
"""

from app.models.enums import Category, SreSubcategory

# SRE subcategories that are typically asked as "tell me about a time..."
# experience-based questions rather than pure concept questions.
_SRE_EXPERIENCE_SUBCATEGORIES = {
    SreSubcategory.INCIDENT_MANAGEMENT,
    SreSubcategory.POSTMORTEM_RCA,
    SreSubcategory.ON_CALL,
}

_EXPERIENCE_MARKERS = (
    "tell me about a time",
    "describe a situation",
    "give me an example",
    "have you ever",
    "walk me through a time",
    "احكيلي عن موقف",
    "احكيلي عن وقت",
    "قولي عن تجربة",
    "مر بيك موقف",
    "اديني مثال",
)


def requires_star(
    category: Category,
    subcategory: str | None = None,
    question_text: str = "",
) -> bool:
    """
    Deterministic STAR requirement.

    True when:
      - category is behavioral or soft_skills, OR
      - category is sre AND subcategory is an experience-based one
        (incident_management, postmortem_rca, on_call), OR
      - the raw question text itself contains an explicit
        experience-based marker ("tell me about a time...", "احكيلي عن موقف...").

    False for pure technical/conceptual questions (e.g. "What is a Pod?").
    """
    if category in (Category.BEHAVIORAL, Category.SOFT_SKILLS):
        return True

    if category == Category.SRE and subcategory is not None:
        try:
            sre_sub = SreSubcategory(subcategory)
        except ValueError:
            sre_sub = None
        if sre_sub in _SRE_EXPERIENCE_SUBCATEGORIES:
            return True

    lowered = question_text.lower()
    if any(marker in lowered for marker in _EXPERIENCE_MARKERS):
        return True

    return False
