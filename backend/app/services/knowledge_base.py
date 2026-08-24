"""
Loads the question database (JSON files under app/data/questions/) and
provides simple retrieval so the answer-generation step can ground its
output in real, curated reference material instead of hallucinating.

Retrieval is intentionally simple (keyword overlap) — this is a local
MVP knowledge base, not a vector store. Good enough to surface a
relevant reference question for grounding.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

from app.models.enums import Category
from app.models.schemas import KnowledgeBaseQuestion

_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "questions"
_WORD_RE = re.compile(r"[a-zA-Z\u0600-\u06FF]+")


def _tokenize(text: str) -> set[str]:
    return {w.lower() for w in _WORD_RE.findall(text) if len(w) > 2}


@lru_cache
def load_all_questions() -> list[KnowledgeBaseQuestion]:
    """Load and validate every question file in the data directory."""
    questions: list[KnowledgeBaseQuestion] = []
    if not _DATA_DIR.exists():
        return questions

    for file_path in sorted(_DATA_DIR.glob("*.json")):
        with file_path.open("r", encoding="utf-8") as f:
            raw_items = json.load(f)
        for raw in raw_items:
            questions.append(KnowledgeBaseQuestion.model_validate(raw))

    return questions


def load_by_category(category: Category) -> list[KnowledgeBaseQuestion]:
    return [q for q in load_all_questions() if q.category == category]


def find_best_match(
    question_text: str,
    category: Category | None = None,
    subcategory: str | None = None,
) -> KnowledgeBaseQuestion | None:
    """
    Return the single most relevant knowledge-base question for grounding
    the LLM's answer, using simple token-overlap scoring.

    Filters by category/subcategory first when available (cheap, precise),
    then ranks candidates by overlap with the incoming question's tokens.
    """
    candidates = load_all_questions()
    if category is not None:
        candidates = [q for q in candidates if q.category == category]
    if subcategory:
        subcat_matches = [q for q in candidates if q.subcategory == subcategory]
        if subcat_matches:
            candidates = subcat_matches

    if not candidates:
        return None

    query_tokens = _tokenize(question_text)
    if not query_tokens:
        return candidates[0]

    best: KnowledgeBaseQuestion | None = None
    best_score = -1
    for candidate in candidates:
        candidate_tokens = _tokenize(candidate.question) | _tokenize(" ".join(candidate.expected_concepts))
        score = len(query_tokens & candidate_tokens)
        if score > best_score:
            best_score = score
            best = candidate

    return best


def format_context(kb_question: KnowledgeBaseQuestion | None) -> str:
    """Render a knowledge-base match as compact context text for the prompt."""
    if kb_question is None:
        return "(no close match found in local knowledge base — answer from general knowledge)"

    return (
        f"Reference question: {kb_question.question}\n"
        f"Expected concepts: {', '.join(kb_question.expected_concepts)}\n"
        f"Ideal answer: {kb_question.ideal_answer}\n"
        f"Key points: {', '.join(kb_question.key_points)}\n"
        f"Common mistakes: {', '.join(kb_question.common_mistakes)}"
    )
