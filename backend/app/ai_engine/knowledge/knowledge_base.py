"""Module VI — Knowledge Representation and Reasoning.

Structured, in-memory knowledge base built from the seeded career/skill
documents (the same records the MongoDB `careers`/`skills` collections are
seeded from). This is a structured-record knowledge representation with
explicit prerequisite relationships — deliberately NOT claimed to be a
graph database or ontology.

Queries are traceable: every answer names the records/relationships used.
"""

from typing import Any, Dict, List, Optional


class CareerKnowledgeBase:
    """Structured career knowledge base with traceable reasoning."""

    def __init__(self):
        self.skills: Dict[str, Any] = {}
        self.careers: Dict[str, Any] = {}
        self.tasks: Dict[str, Any] = {}
        self.initialized = False

    def initialize(self) -> None:
        """Load seed career/skill documents into structured records."""
        if self.initialized:
            return
        from app.database.seed_data import career_documents, skill_documents

        self.skills = {s["skill_id"]: dict(s) for s in skill_documents()}
        self.careers = {c["career_id"]: dict(c) for c in career_documents()}
        self.tasks = {}
        for career in self.careers.values():
            for task in career.get("learning_tasks", []) or []:
                self.tasks[task["task_id"]] = {**task, "career_id": career["career_id"]}
        self.initialized = True

    # -- queries ---------------------------------------------------------
    def snapshot(self) -> Dict[str, Any]:
        self.initialize()
        relationships = []
        for skill in self.skills.values():
            for prereq in skill.get("prerequisite_skills", []) or []:
                relationships.append(
                    {"from_skill": prereq, "to_skill": skill["skill_id"], "type": "prerequisite"}
                )
        for career in self.careers.values():
            for req in career.get("required_skills", []) or []:
                relationships.append(
                    {"career_id": career["career_id"], "skill_id": req["skill_id"], "type": "requires"}
                )
        return {
            "careers": [
                {
                    "career_id": c["career_id"],
                    "title": c.get("title", ""),
                    "required_skills": [r["skill_id"] for r in c.get("required_skills", []) or []],
                    "task_count": len(c.get("learning_tasks", []) or []),
                }
                for c in sorted(self.careers.values(), key=lambda x: x["career_id"])
            ],
            "skills": [
                {
                    "skill_id": s["skill_id"],
                    "name": s.get("name", ""),
                    "category": s.get("category", ""),
                    "prerequisite_skills": s.get("prerequisite_skills", []),
                }
                for s in sorted(self.skills.values(), key=lambda x: x["skill_id"])
            ],
            "relationships": relationships,
            "counts": {"careers": len(self.careers), "skills": len(self.skills), "tasks": len(self.tasks)},
            "representation": "structured records (dicts) with explicit prerequisite/requires relationships; not a graph database",
        }

    def prerequisites_for(self, skill_id: str) -> Dict[str, Any]:
        self.initialize()
        skill = self.skills.get(skill_id)
        if skill is None:
            raise LookupError(f"Unknown skill '{skill_id}'")
        return {
            "skill_id": skill_id,
            "name": skill.get("name", ""),
            "prerequisite_skills": list(skill.get("prerequisite_skills", []) or []),
            "required_by_careers": [
                cid for cid, c in self.careers.items()
                if any(r["skill_id"] == skill_id for r in c.get("required_skills", []) or [])
            ],
            "evidence": [f"skills[{skill_id}].prerequisite_skills"],
        }

    def career_skills(self, career_id: str) -> Dict[str, Any]:
        self.initialize()
        career = self.careers.get(career_id)
        if career is None:
            raise LookupError(f"Unknown career '{career_id}'")
        return {
            "career_id": career_id,
            "title": career.get("title", ""),
            "required_skills": career.get("required_skills", []),
            "learning_tasks": career.get("learning_tasks", []),
            "evidence": [f"careers[{career_id}]"],
        }

    def career_match(self, student_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Traceable match: delegates scoring to the deterministic engine."""
        self.initialize()
        from app.ai_engine.recommendations.scoring import rank_careers

        ranked = rank_careers(student_profile or {}, list(self.careers.values()), skills_by_id=self.skills)
        return {
            "recommendations": [
                {
                    "career_id": r["career_id"],
                    "career_title": r["career_title"],
                    "compatibility_score": r["compatibility_score"],
                    "matched_skills": r["matched_skills"],
                    "missing_skills": r["missing_skills"],
                    "evidence": [f"careers[{r['career_id']}]", "deterministic scoring engine (structured-engine-v2)"],
                }
                for r in ranked
            ]
        }


def get_knowledge_base() -> CareerKnowledgeBase:
    kb = CareerKnowledgeBase()
    kb.initialize()
    return kb
