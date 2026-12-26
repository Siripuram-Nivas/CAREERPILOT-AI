"""Student profile request/response schemas and validation."""

import re
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.database.schemas import serialize_document

# Proficiency levels recognized by the scoring engine and DB design.
# "unknown" means the skill exists but has not been assessed yet.
PROFICIENCY_LEVELS = ("beginner", "intermediate", "advanced", "unknown")

# Required fields used to compute profile completion (12 fields).
REQUIRED_PROFILE_FIELDS = (
    "full_name",
    "email",
    "college",
    "academic_branch",
    "current_year",
    "education_level",
    "programming_languages",
    "technical_skills",
    "skill_proficiency",
    "career_preferences",
    "target_career",
    "available_hours_per_week",
)

# Numeric fields that only count as complete when greater than zero.
_POSITIVE_NUMERIC_FIELDS = {"current_year", "available_hours_per_week"}

SKILL_ID_REGEX = re.compile(r"^[a-z0-9][a-z0-9+#._-]{0,63}$")


def normalize_skill_id(value: str) -> str:
    """Normalize a skill identifier: lowercase, spaces -> hyphen, collapsed."""
    if not isinstance(value, str):
        raise ValueError("Skill identifier must be a string")
    normalized = value.strip().lower()
    normalized = re.sub(r"\s+", "-", normalized)
    normalized = re.sub(r"-{2,}", "-", normalized)
    if not normalized:
        raise ValueError("Skill identifier must not be empty")
    if not SKILL_ID_REGEX.match(normalized):
        raise ValueError(
            f"Malformed skill identifier '{value}'. Use letters, digits and - _ . + #"
        )
    return normalized


def normalize_string_list(
    values: Any,
    field_name: str,
    *,
    max_items: int = 100,
    max_length: int = 120,
) -> List[str]:
    """Validate, trim and case-insensitively de-duplicate a list of strings."""
    if not isinstance(values, list):
        raise ValueError(f"{field_name} must be a list of strings")
    if len(values) > max_items:
        raise ValueError(f"{field_name} may contain at most {max_items} items")
    seen = set()
    result: List[str] = []
    for item in values:
        if not isinstance(item, str):
            raise ValueError(f"{field_name} must contain only strings")
        cleaned = " ".join(item.split())
        if not cleaned:
            raise ValueError(f"{field_name} must not contain empty values")
        if len(cleaned) > max_length:
            raise ValueError(
                f"{field_name} entries must be at most {max_length} characters"
            )
        key = cleaned.casefold()
        if key in seen:
            continue
        seen.add(key)
        result.append(cleaned)
    return result


def normalize_skill_proficiency(value: Any) -> Dict[str, str]:
    """Validate a skill_id -> proficiency map.

    - Normalizes skill identifiers and proficiency values.
    - Rejects malformed identifiers, duplicates after normalization, and
      proficiency levels outside PROFICIENCY_LEVELS.
    """
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError("skill_proficiency must be an object mapping skill_id to level")
    if len(value) > 100:
        raise ValueError("skill_proficiency may contain at most 100 skills")
    normalized: Dict[str, str] = {}
    for raw_skill_id, raw_level in value.items():
        skill_id = normalize_skill_id(raw_skill_id)
        if not isinstance(raw_level, str):
            raise ValueError(f"Proficiency for '{raw_skill_id}' must be a string")
        level = raw_level.strip().lower()
        if level not in PROFICIENCY_LEVELS:
            raise ValueError(
                f"Invalid proficiency level '{raw_level}' for '{raw_skill_id}'. "
                f"Allowed levels: {', '.join(PROFICIENCY_LEVELS)}"
            )
        if skill_id in normalized:
            raise ValueError(f"Duplicate skill entry for '{skill_id}'")
        normalized[skill_id] = level
    return normalized


class ProjectItem(BaseModel):
    """A student project entry."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=150)
    description: str = Field(default="", max_length=2000)
    technologies: List[str] = Field(default_factory=list)
    link: Optional[str] = Field(default=None, max_length=500)

    @field_validator("technologies", mode="before")
    @classmethod
    def _clean_technologies(cls, value: Any) -> List[str]:
        if value is None:
            return []
        return normalize_string_list(value, "projects.technologies", max_items=30, max_length=60)

    @field_validator("link")
    @classmethod
    def _clean_link(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not (cleaned.startswith("http://") or cleaned.startswith("https://")):
            raise ValueError("Project link must start with http:// or https://")
        return cleaned


class ProfileUpdate(BaseModel):
    """Profile update payload for PUT and PATCH /api/v1/profile.

    All fields are optional; only explicitly supplied, non-null fields are
    applied (safe partial updates). ``user_id`` and ``email`` are intentionally
    not accepted from clients (extra fields are rejected).
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    # Personal information
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    college: Optional[str] = Field(default=None, max_length=150)
    academic_branch: Optional[str] = Field(default=None, max_length=100)
    current_year: Optional[int] = Field(default=None, ge=1, le=8)
    education_level: Optional[str] = Field(default=None, max_length=100)

    # Technical information
    programming_languages: Optional[List[str]] = None
    technical_skills: Optional[List[str]] = None
    skill_proficiency: Optional[Dict[str, str]] = None
    tools_and_frameworks: Optional[List[str]] = None
    projects: Optional[List[ProjectItem]] = None
    certifications: Optional[List[str]] = None

    # Career information
    interests: Optional[List[str]] = None
    target_career: Optional[str] = Field(default=None, max_length=100)
    preferred_learning_path: Optional[str] = Field(default=None, max_length=100)
    career_preferences: Optional[List[str]] = None

    # Learning information
    available_hours_per_week: Optional[int] = Field(default=None, ge=0, le=40)
    learning_preferences: Optional[str] = Field(default=None, max_length=500)
    completed_courses: Optional[List[str]] = None
    assessment_ids: Optional[List[str]] = None
    learning_goals: Optional[List[str]] = None

    @field_validator("full_name")
    @classmethod
    def _clean_full_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Full name must not be empty")
        return cleaned

    @field_validator("college", "academic_branch", "education_level")
    @classmethod
    def _clean_optional_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return " ".join(value.split())

    @field_validator("target_career", "preferred_learning_path")
    @classmethod
    def _clean_slugish_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return " ".join(value.split()).lower()

    @field_validator("programming_languages", "technical_skills", "tools_and_frameworks", "certifications", "interests", "career_preferences", "completed_courses", "assessment_ids", "learning_goals", mode="before")
    @classmethod
    def _clean_string_lists(cls, value: Any, info):
        if value is None:
            return None
        return normalize_string_list(value, info.field_name)

    @field_validator("skill_proficiency", mode="before")
    @classmethod
    def _clean_skill_proficiency(cls, value: Any) -> Dict[str, str]:
        if value is None:
            return None
        return normalize_skill_proficiency(value)

    @field_validator("projects", mode="before")
    @classmethod
    def _coerce_projects(cls, value: Any) -> Any:
        if value is None:
            return None
        if not isinstance(value, list):
            raise ValueError("projects must be a list")
        if len(value) > 50:
            raise ValueError("projects may contain at most 50 entries")
        coerced = []
        for item in value:
            if isinstance(item, str):
                cleaned = " ".join(item.split())
                if not cleaned:
                    raise ValueError("projects must not contain empty values")
                coerced.append({"title": cleaned[:150]})
            else:
                coerced.append(item)
        return coerced


class ProfileOut(BaseModel):
    """Safe public representation of a student profile."""

    model_config = ConfigDict(extra="allow")

    id: str
    user_id: str
    full_name: str = ""
    email: str = ""
    college: str = ""
    academic_branch: str = ""
    current_year: Optional[int] = None
    education_level: str = ""

    programming_languages: List[str] = Field(default_factory=list)
    technical_skills: List[str] = Field(default_factory=list)
    skill_proficiency: Dict[str, str] = Field(default_factory=dict)
    tools_and_frameworks: List[str] = Field(default_factory=list)
    projects: List[ProjectItem] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)

    interests: List[str] = Field(default_factory=list)
    target_career: Optional[str] = None
    preferred_learning_path: Optional[str] = None
    career_preferences: List[str] = Field(default_factory=list)

    available_hours_per_week: int = 0
    learning_preferences: Optional[str] = None
    completed_courses: List[str] = Field(default_factory=list)
    assessment_ids: List[str] = Field(default_factory=list)
    learning_goals: List[str] = Field(default_factory=list)

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @classmethod
    def from_document(cls, doc: Dict[str, Any], user: Optional[Dict[str, Any]] = None):
        data = serialize_document(doc or {}, include_id=True)
        data.setdefault("id", "")
        data["user_id"] = str(data.get("user_id", ""))
        # Fall back to the user's identity fields for older/partial profiles.
        if user:
            if not data.get("full_name") and user.get("full_name"):
                data["full_name"] = user.get("full_name")
            if not data.get("email") and user.get("email"):
                data["email"] = user.get("email")
        # Normalize legacy project strings into objects.
        projects = data.get("projects")
        if isinstance(projects, list):
            data["projects"] = [
                {"title": p} if isinstance(p, str) else p for p in projects
            ]
        # Drop nulls for fields with defaults (Pydantic rejects None for str/list).
        for field_name in (
            "full_name", "email", "college", "academic_branch", "education_level",
            "programming_languages", "technical_skills", "skill_proficiency",
            "tools_and_frameworks", "projects", "certifications", "interests",
            "career_preferences", "learning_preferences", "completed_courses",
            "assessment_ids", "learning_goals",
        ):
            if field_name in data and data[field_name] is None:
                data.pop(field_name, None)
        if data.get("available_hours_per_week") is None:
            data.pop("available_hours_per_week", None)
        return cls.model_validate(data)


class ProfileCompletion(BaseModel):
    completion_percentage: int
    completed_fields: List[str]
    missing_fields: List[str]
    total_fields: int
    is_complete: bool
