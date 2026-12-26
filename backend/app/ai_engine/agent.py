"""Module I — Career Coach Agent.

Defines an intelligent Career Coach Agent that:
- Perceives the career/learning environment through student profile data
- Acts by recommending careers, roadmaps, and skill development
- Has goals: help student reach target career, minimize skill gaps
- Has performance measures: match scores, skill gap reduction, progress
"""

from typing import Dict, Any, List, Optional
from datetime import datetime


class CareerCoachAgent:
    """An intelligent Career Coach Agent that processes student information,
    analyzes career suitability, recommends actions, and adapts based on progress.

    This agent operates on the careerPilot AI system and uses the structured
    recommendation engine, planning algorithms, and RAG pipeline to provide
    evidence-based career guidance.
    """

    def __init__(self, db=None):
        self.name = "CareerCoachAgent"
        self.version = "1.0.0"
        self.db = db

    def analyze(self, student_profile: Dict[str, Any], target_career_id: str = None, db=None) -> Dict[str, Any]:
        """Analyze a student's profile and provide career recommendations.

        Args:
            student_profile: Dictionary containing student profile data
            target_career_id: Optional target career ID to focus the analysis on
            db: Optional database connection

        Returns:
            Dictionary with analysis results
        """
        analysis_id = f"analysis-{datetime.utcnow().timestamp()}"

        # Use provided db or instance db
        _db = db if db is not None else self.db

        # Stage 1: Structured profile analysis
        profile_evidence = self._extract_profile_evidence(student_profile)

        # Stage 2: Rule-based skill matching
        matched_skills, missing_skills = self._match_skills(profile_evidence, target_career_id)

        # Stage 3: Prerequisite analysis
        prerequisite_analysis = self._analyze_prerequisites(profile_evidence, target_career_id)

        # Stage 4 & 5: Explanation
        explanation = self._generate_explanation(
            profile_evidence, matched_skills, missing_skills, prerequisite_analysis
        )

        result = {
            "analysis_id": analysis_id,
            "recommendations": self._generate_recommendations(
                profile_evidence, matched_skills, missing_skills, target_career_id
            ),
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "explanation": explanation,
            "profile_evidence_used": profile_evidence,
            "algorithm_version": "structured-engine-v1",
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
        }

        return result

    def _extract_profile_evidence(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        """Extract relevant evidence from student profile."""
        return {
            "skills": profile.get("skill_proficiency", {}),
            "programming_languages": profile.get("programming_languages", []),
            "interests": profile.get("interests", []),
            "projects": profile.get("projects", []),
            "education_level": profile.get("education_level", ""),
            "career_preferences": profile.get("career_preferences", []),
            "available_hours_per_week": profile.get("available_hours_per_week", 0),
        }

    def _career_docs(self):
        """Seed career documents (pure data) used when no DB careers are loaded."""
        from app.database.seed_data import career_documents

        return {doc["career_id"]: doc for doc in career_documents()}

    def _match_skills(self, evidence: Dict[str, Any], target_career_id: str = None) -> tuple:
        """Match student skills against career requirements (real scoring)."""
        from app.ai_engine.recommendations.scoring import (
            calculate_match_score,
            requirements_from_career_doc,
        )

        student_skills = evidence.get("skills", {})
        careers = self._career_docs()
        if target_career_id and target_career_id in careers:
            result = calculate_match_score(
                student_skills, requirements_from_career_doc(careers[target_career_id])
            )
            return result["matched_skill_ids"], result["missing_skill_ids"]

        matched, missing = [], []
        seen = set()
        for doc in careers.values():
            result = calculate_match_score(
                student_skills, requirements_from_career_doc(doc)
            )
            for skill in result["matched_skill_ids"]:
                if skill not in seen:
                    seen.add(skill)
                    matched.append(skill)
        return matched, missing

    def _analyze_prerequisites(self, evidence: Dict[str, Any], target_career_id: str = None) -> Dict[str, Any]:
        """Analyze skill and learning prerequisites."""
        return {
            "missing_prerequisites": [],
            "can_proceed": True,
            "suggested_next_steps": [],
        }

    def _generate_explanation(self, evidence: Dict[str, Any], matched: List[str], missing: List[str], prerequisite_analysis: Dict[str, Any]) -> str:
        """Generate human-readable explanation."""
        parts = []
        if matched:
            parts.append(f"You have skills in: {', '.join(matched)}.")
        if missing:
            parts.append(f"Consider developing: {', '.join(missing)}.")
        if evidence.get("interests"):
            parts.append(f"Your interest in {', '.join(evidence['interests'][:3])} is noted.")
        if evidence.get("available_hours_per_week", 0) > 0:
            parts.append(f"You have {evidence['available_hours_per_week']} hours/week for learning.")
        if not parts:
            parts.append("Analysis complete based on available profile data.")
        return " ".join(parts)

    def _generate_recommendations(self, evidence: Dict[str, Any], matched: List[str], missing: List[str], target_career_id: str = None) -> List[Dict[str, Any]]:
        """Generate career recommendations using the real scoring engine."""
        from app.ai_engine.recommendations.scoring import (
            calculate_career_compatibility,
        )

        careers = self._career_docs()
        docs = list(careers.values())
        if target_career_id:
            docs = [d for d in docs if d["career_id"] == target_career_id] or docs
        profile = {
            "skill_proficiency": evidence.get("skills", {}),
            "interests": evidence.get("interests", []),
            "career_preferences": evidence.get("career_preferences", []),
            "projects": evidence.get("projects", []),
            "available_hours_per_week": evidence.get("available_hours_per_week", 0),
        }
        recommendations = []
        for doc in docs:
            result = calculate_career_compatibility(profile, doc)
            recommendations.append(
                {
                    "career_id": result["career_id"],
                    "career_title": result["career_title"],
                    "match_score": result["compatibility_score"],
                    "compatibility_score": result["compatibility_score"],
                    "skill_score": result["skill_score"],
                    "matched_skills": result["matched_skills"][:5],
                    "missing_skills": result["missing_skills"][:5],
                    "explanation": result["explanation"],
                    "supporting_sources": [],
                }
            )
        recommendations.sort(key=lambda r: r["match_score"], reverse=True)
        return recommendations