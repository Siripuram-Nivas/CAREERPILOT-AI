"""Career and skill output schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.database.schemas import serialize_document


class SkillSummary(BaseModel):
    model_config = ConfigDict(extra="allow")

    skill_id: str
    name: str = ""
    category: str = ""
    description: str = ""
    proficiency_levels: Dict[str, str] = Field(default_factory=dict)
    prerequisite_skills: List[str] = Field(default_factory=list)
    related_skills: List[str] = Field(default_factory=list)
    difficulty_weight: float = 0
    is_active: bool = True
    is_demonstration_data: bool = False
    data_source: Optional[str] = None
    seed_version: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @classmethod
    def from_document(cls, doc: Dict[str, Any]):
        data = serialize_document(doc, include_id=False)
        if data.get("difficulty_weight") is None:
            data.pop("difficulty_weight", None)
        for key in ("name", "category", "description"):
            if data.get(key) is None:
                data.pop(key, None)
        return cls.model_validate(data)


class CareerSkillRequirement(BaseModel):
    model_config = ConfigDict(extra="allow")

    skill_id: str
    name: str = ""
    required_proficiency: str = "beginner"
    weight: float = 1
    prerequisites: List[str] = Field(default_factory=list)


class LearningTask(BaseModel):
    model_config = ConfigDict(extra="allow")

    task_id: str
    skill_id: Optional[str] = None
    title: str = ""
    description: str = ""
    estimated_hours: Optional[float] = None
    prerequisites: List[str] = Field(default_factory=list)
    order: Optional[int] = None


class CareerSummary(BaseModel):
    model_config = ConfigDict(extra="allow")

    career_id: str
    title: str = ""
    description: str = ""
    is_active: bool = True
    is_demonstration_data: bool = False
    required_skill_count: int = 0

    @classmethod
    def from_document(cls, doc: Dict[str, Any]):
        data = serialize_document(doc, include_id=False)
        required = data.get("required_skills") or []
        return cls(
            career_id=data.get("career_id", ""),
            title=data.get("title") or data.get("name") or "",
            description=data.get("description") or "",
            is_active=bool(data.get("is_active", True)),
            is_demonstration_data=bool(data.get("is_demonstration_data", False)),
            required_skill_count=len(required) if isinstance(required, list) else 0,
        )


class CareerDetail(BaseModel):
    model_config = ConfigDict(extra="allow")

    career_id: str
    title: str = ""
    description: str = ""
    required_skills: List[CareerSkillRequirement] = Field(default_factory=list)
    skill_proficiency_expectations: Dict[str, str] = Field(default_factory=dict)
    preferred_skills: List[str] = Field(default_factory=list)
    learning_prerequisites: List[str] = Field(default_factory=list)
    learning_tasks: List[LearningTask] = Field(default_factory=list)
    recommended_resources: List[Dict[str, Any]] = Field(default_factory=list)
    suggested_projects: List[str] = Field(default_factory=list)
    assessment_requirements: List[str] = Field(default_factory=list)
    is_active: bool = True
    is_demonstration_data: bool = False
    data_source: Optional[str] = None
    seed_version: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @classmethod
    def from_document(cls, doc: Dict[str, Any]):
        data = serialize_document(doc, include_id=False)
        if not data.get("title") and data.get("name"):
            data["title"] = data["name"]
        return cls.model_validate(data)


class CareerListResponse(BaseModel):
    success: bool = True
    data: List[CareerSummary]
    total: int


class CareerDetailResponse(BaseModel):
    success: bool = True
    data: CareerDetail


class SkillListResponse(BaseModel):
    success: bool = True
    data: List[SkillSummary]
    total: int
