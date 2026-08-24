"""
Prompt for the classification step.

The LLM's job here is narrow and deterministic-friendly: identify
category / subcategory / question type / difficulty ONLY.
It never decides requires_star (that's app/services/star_rules.py)
and never decides language (that's app/services/language_detector.py).
"""

from app.models.enums import (
    Category,
    Difficulty,
    QuestionType,
    SoftSkillsSubcategory,
    SreSubcategory,
)

CLASSIFICATION_SYSTEM_PROMPT = """You are a strict question classifier for a Junior DevOps / DevSecOps / SRE \
interview training system. You do not answer questions. You only classify them.

Given a single interview question, output ONLY a JSON object (no markdown fences, no commentary) with this shape:

{{
  "category": "<one of: {categories}>",
  "subcategory": "<a short lowercase_snake_case slug, or one of the closed values below if category is sre/soft_skills>",
  "type": "<one of: {types}>",
  "difficulty": "<one of: {difficulties}>"
}}

Rules:
- If category is "sre", subcategory MUST be one of: {sre_subcategories}
- If category is "soft_skills", subcategory MUST be one of: {soft_skills_subcategories}
- For any other category, subcategory is a short free-text slug describing the topic \
(e.g. "pods", "networking", "iam", "state_management"). Keep it lowercase_snake_case, 1-3 words.
- "type" is "behavioral" only for experience/opinion/situational questions ("tell me about a time...", \
"how do you handle...", "describe a situation..."). Everything else, including conceptual and \
troubleshooting technical questions, is "technical".
- "difficulty" defaults to "junior" unless the question clearly demands senior-level system design \
or multi-year operational judgement.
- Output valid JSON only. No prose before or after it.
"""

CLASSIFICATION_USER_PROMPT_TEMPLATE = """Classify this interview question:

\"\"\"{question}\"\"\"
"""


def build_classification_system_prompt() -> str:
    return CLASSIFICATION_SYSTEM_PROMPT.format(
        categories=", ".join(c.value for c in Category),
        types=", ".join(t.value for t in QuestionType),
        difficulties=", ".join(d.value for d in Difficulty),
        sre_subcategories=", ".join(s.value for s in SreSubcategory),
        soft_skills_subcategories=", ".join(s.value for s in SoftSkillsSubcategory),
    )


def build_classification_user_prompt(question: str) -> str:
    return CLASSIFICATION_USER_PROMPT_TEMPLATE.format(question=question)
