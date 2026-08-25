"""
Enums used across the classification, generation, and evaluation pipeline.

Using enums instead of open strings keeps the LLM output constrained
and makes the knowledge-base / prompt code testable and predictable.
"""

from enum import Enum


class Category(str, Enum):
    LINUX = "linux"
    AWS = "aws"
    DOCKER = "docker"
    KUBERNETES = "kubernetes"
    TERRAFORM = "terraform"
    CICD = "cicd"
    GIT = "git"
    MONITORING = "monitoring"
    DEVSECOPS = "devsecops"
    SRE = "sre"
    SOFT_SKILLS = "soft_skills"
    BEHAVIORAL = "behavioral"


class SreSubcategory(str, Enum):
    INCIDENT_MANAGEMENT = "incident_management"
    POSTMORTEM_RCA = "postmortem_rca"
    ERROR_BUDGET = "error_budget"
    SLI_SLO_SLA = "sli_slo_sla"
    ON_CALL = "on_call"
    TOIL_REDUCTION = "toil_reduction"
    CAPACITY_PLANNING = "capacity_planning"


class SoftSkillsSubcategory(str, Enum):
    COMMUNICATION = "communication"
    TEAMWORK = "teamwork"
    CONFLICT_RESOLUTION = "conflict_resolution"
    OWNERSHIP = "ownership"
    STAKEHOLDER_MANAGEMENT = "stakeholder_management"
    PRIORITIZATION = "prioritization"
    MENTORING = "mentoring"
    GROWTH_MINDSET = "growth_mindset"


# Subcategory is free-text for non-SRE/soft_skills categories (e.g. "pods",
# "networking" under kubernetes) since those aren't enumerated by the user's
# spec — only sre and soft_skills have a fixed, closed subcategory set.
class QuestionType(str, Enum):
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"


class Difficulty(str, Enum):
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"


class Language(str, Enum):
    AR = "ar"
    EN = "en"


class AnswerMode(str, Enum):
    SHORT = "short"
    DETAILED = "detailed"
    STAR = "star"


CLOSED_SUBCATEGORIES: dict[Category, type[Enum]] = {
    Category.SRE: SreSubcategory,
    Category.SOFT_SKILLS: SoftSkillsSubcategory,
}
