"""Module I — Career Coach Agent.

Defines an intelligent Career Coach Agent that:
- Perceives the career/learning environment through student profile data
- Acts by recommending careers, roadmaps, and skill development
- Has goals: help student reach target career, minimize skill gaps
- Has performance measures: match scores, skill gap reduction, progress
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta

from app.ai_engine.recommendations.scoring import _norm_skill_id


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
        analysis_id = f"analysis-{datetime.now(timezone.utc).timestamp()}"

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
                profile_evidence, matched_skills, missing_skills, target_career_id, prerequisite_analysis
            ),
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "explanation": explanation,
            "profile_evidence_used": profile_evidence,
            "algorithm_version": "structured-engine-v1",
            "execution_timestamp": datetime.now(timezone.utc).isoformat() + "Z",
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
        """Match student skills against career requirements (real scoring).

        Returns (matched_skill_ids, missing_skill_ids) tuples.
        Edge cases handled:
        - No assessed skills: both lists may be empty; missing_skill_ids will
          include all required skills (unassessed).
        - Target career not found: returns ([], []) with a note.
        - Multiple careers: first match (consistent with Phase 3 behaviour).
        """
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

        if not target_career_id:
            # No target specified: return first career's match/missing,
            # or empty if no careers available.
            if not careers:
                return [], []
            first_doc = list(careers.values())[0]
            result = calculate_match_score(
                student_skills, requirements_from_career_doc(first_doc)
            )
            return result["matched_skill_ids"], result["missing_skill_ids"]

        # target_career_id not found
        return [], []

    def _analyze_prerequisites(self, evidence: Dict[str, Any], target_career_id: str = None) -> Dict[str, Any]:
        """Analyze skill and learning prerequisites for a target career.

        Uses the career skill requirements from the seeded knowledge base and
        the student's confirmed skills to identify:
        - Which required skills are missing (not confirmed)
        - Which required skills have gaps (confirmed but at lower level)
        - Whether the student can proceed (few enough missing prerequisites)
        - Suggested next steps respecting prerequisite order

        Returns a dict with missing_prerequisites, can_proceed, and
        suggested_next_steps grounded in the actual requirement graph.
        """
        from app.ai_engine.recommendations.scoring import (
            identify_skill_gaps,
            requirements_from_career_doc,
        )
        from app.database.seed_data import career_documents

        student_skills = evidence.get("skills", {})
        careers = {doc["career_id"]: doc for doc in career_documents()}

        # Determine which career to analyze
        target_doc = None
        if target_career_id and target_career_id in careers:
            target_doc = careers[target_career_id]
        elif not target_career_id and careers:
            # No target specified: use the first available career doc
            target_doc = list(careers.values())[0]
        # else: target_career_id not found → target_doc stays None

        if target_doc is None:
            return {
                "missing_prerequisites": [],
                "can_proceed": True,
                "suggested_next_steps": [],
                "note": "No target career available for prerequisite analysis.",
            }

        requirements = requirements_from_career_doc(target_doc)
        if not requirements:
            return {
                "missing_prerequisites": [],
                "can_proceed": True,
                "suggested_next_steps": [],
                "note": f"No requirements found for career '{target_career_id or 'unspecified'}'.",
            }

        # Identify skill gaps using the real gap-analysis engine
        gap_result = identify_skill_gaps(student_skills, requirements)
        summary = gap_result["summary"]

        # Build list of missing prerequisites (unconfirmed or insufficient proficiency)
        missing_prereqs: List[Dict[str, Any]] = []
        for gap in gap_result["gap_analysis"]:
            if gap["gap"] == "not_assessed":
                # Skill not assessed at all — report as missing prerequisite
                missing_prereqs.append(
                    {
                        "skill_id": gap["skill_id"],
                        "name": gap["name"],
                        "current_proficiency": gap["current_proficiency"],
                        "required_proficiency": gap["required_proficiency"],
                        "reason": "not_assessed",
                    }
                )
            elif gap["gap"] != "has_skill" and gap["is_met"] is False:
                # Confirmed but below required level
                missing_prereqs.append(
                    {
                        "skill_id": gap["skill_id"],
                        "name": gap["name"],
                        "current_proficiency": gap["current_proficiency"],
                        "required_proficiency": gap["required_proficiency"],
                        "reason": f"{gap['current_proficiency']} -> {gap['required_proficiency']}",
                    }
                )

        # can_proceed: allow if fewer than 3 missing prerequisites (so the student
        # has a meaningful starting point rather than a blank slate)
        missing_count = len([g for g in gap_result["gap_analysis"] if g["is_met"] is False])
        can_proceed = missing_count <= 3

        # suggested_next_steps: pick the first unmet learning task from the career's
        # learning path whose prerequisites are satisfied (or have no prerequisites).
        suggested_next_steps: List[str] = []
        if target_doc.get("learning_tasks"):
            tasks = target_doc["learning_tasks"]
            # Build a set of currently confirmed skill IDs
            confirmed_skill_ids = {
                _norm_skill_id(sid) for sid, lvl in student_skills.items() if lvl in ("beginner", "intermediate", "advanced")
            }
            for task in tasks:
                task_skill = task["skill_id"]
                task_skill_norm = _norm_skill_id(task_skill)
                # If the task's skill is already confirmed at or above required level, skip
                current = student_skills.get(task_skill, "unknown")
                if current and current in ("beginner", "intermediate", "advanced"):
                    continue
                # Check if all task prerequisites are satisfied by confirmed skills
                task_prereqs = task.get("prerequisites", [])
                prereqs_met = all(
                    _norm_skill_id(p) in confirmed_skill_ids for p in task_prereqs
                )
                if prereqs_met:
                    suggested_next_steps.append(task["title"])
                    if len(suggested_next_steps) >= 3:
                        break

        return {
            "missing_prerequisites": missing_prereqs,
            "can_proceed": can_proceed,
            "suggested_next_steps": suggested_next_steps,
        }

    def _generate_explanation(self, evidence: Dict[str, Any], matched: List[str], missing: List[str], prerequisite_analysis: Dict[str, Any]) -> str:
        """Generate human-readable explanation grounded in profile evidence.

        Includes:
        - Matched skills (what the student already has)
        - Missing skills (what needs development)
        - Interest alignment
        - Available learning time
        - Prerequisite status (from the prerequisite analysis)
        - Progression recommendation
        """
        parts: List[str] = []

        # Matched skills
        if matched:
            skills_text = ", ".join(matched[:3])
            if len(matched) > 3:
                skills_text += f" + {len(matched) - 3} more"
            parts.append(f"You have strong fundamentals in {skills_text}.")

        # Missing skills
        if missing:
            missing_text = ", ".join(missing[:3])
            if len(missing) > 3:
                missing_text += f" + {len(missing) - 3} more"
            parts.append(f"To progress, focus on developing {missing_text}.")

        # Interest alignment
        if evidence.get("interests"):
            parts.append(f"Your interest in {', '.join(evidence['interests'][:3])} is noted.")

        # Available learning time
        hours = evidence.get("available_hours_per_week", 0)
        if hours > 0:
            parts.append(f"You have {hours} hours/week for learning.")

        # Prerequisite awareness
        if prerequisite_analysis:
            missing_prereqs = prerequisite_analysis.get("missing_prerequisites", [])
            if missing_prereqs:
                parts.append(
                    f"Prerequisite note: {len(missing_prereqs)} required skill(s) need attention before proceeding."
                )
            suggested = prerequisite_analysis.get("suggested_next_steps", [])
            if suggested:
                parts.append(f"Suggested next step: {suggested[0]}.")

        # Fallback
        if not parts:
            parts.append("Analysis complete based on available profile data.")

        return " ".join(parts)

    def _generate_recommendations(self, evidence: Dict[str, Any], matched: List[str], missing: List[str], target_career_id: str = None, prerequisite_analysis: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Generate career recommendations using the real scoring engine.

        Each recommendation includes:
        - Compatibility score (from the deterministic scoring engine)
        - Matched and missing skills
        - Detailed explanation referencing profile evidence
        - Supporting RAG sources (grounded knowledge-base chunks)
        - Prerequisite awareness from the prerequisite analysis
        """
        from app.ai_engine.recommendations.scoring import (
            calculate_career_compatibility,
        )
        from app.ai_engine.rag.ingest import ingest_all, get_vector_store
        from app.ai_engine.rag.generation import retrieve
        from app.core.config import settings

        profile = {
            "skill_proficiency": evidence.get("skills", {}),
            "interests": evidence.get("interests", []),
            "career_preferences": evidence.get("career_preferences", []),
            "projects": evidence.get("projects", []),
            "available_hours_per_week": evidence.get("available_hours_per_week", 0),
        }

        # Retrieve RAG sources once for all recommendations (grounded knowledge base)
        rag_sources: List[Dict[str, Any]] = []
        try:
            ingest_all()
            store = get_vector_store()
            query = " ".join(evidence.get("interests", [])) or "career exploration"
            rag_sources = retrieve(query, k=3)
        except Exception:
            rag_sources = []

        careers = self._career_docs()
        docs = list(careers.values())
        if target_career_id:
            docs = [d for d in docs if d["career_id"] == target_career_id] or docs

        recommendations = []
        for doc in docs:
            result = calculate_career_compatibility(profile, doc)

            # Build explanation drawing from compatibility factors + prerequisite analysis
            explanation_parts: List[str] = []

            # Skill readiness
            skill_score = result["skill_score"]
            met_count = len(result.get("met_skills", []))
            total_required = result.get("total_weight", 0) or 1
            explanation_parts.append(
                f"Skill readiness {skill_score}%: {met_count} of {total_required} required skills met."
            )

            # Preference match
            pref_match = result.get("preference_match")  # will be added by compat
            if pref_match is True:
                explanation_parts.append("Matches your stated career preference.")
            elif pref_match is False:
                explanation_parts.append("Not among your stated career preferences.")

            # Evidence from projects/certifications
            if "evidence" in result:
                ev = result["evidence"]
                if ev.get("matched_skill_ids"):
                    explanation_parts.append(
                        f"Project/certification evidence covers {len(ev['matched_skill_ids'])} required skill(s)."
                    )

            # Priority gaps
            top_gaps = result.get("top_priority_gaps", [])[:3]
            if top_gaps:
                explanation_parts.append(f"Top priority gaps: {', '.join(top_gaps)}.")

            # Prerequisite awareness
            if prerequisite_analysis:
                missing_prereqs = prerequisite_analysis.get("missing_prerequisites", [])
                if missing_prereqs:
                    explanation_parts.append(
                        f"Prerequisite note: {len(missing_prereqs)} required skill(s) need attention before proceeding."
                    )
                suggested = prerequisite_analysis.get("suggested_next_steps", [])
                if suggested:
                    explanation_parts.append(f"Suggested next step: {suggested[0]}.")

            # RAG source integration: mention the most relevant knowledge-base topic
            if rag_sources:
                top_rag_title = rag_sources[0].get("title", "")
                if top_rag_title:
                    explanation_parts.append(f"Knowledge base insight: {top_rag_title}.")

            explanation = " ".join(explanation_parts) if explanation_parts else result.get("explanation", "")

            recommendations.append(
                {
                    "career_id": result["career_id"],
                    "career_title": result["career_title"],
                    "match_score": result["compatibility_score"],
                    "compatibility_score": result["compatibility_score"],
                    "skill_score": result["skill_score"],
                    "matched_skills": result["matched_skills"][:5],
                    "missing_skills": result["missing_skills"][:5],
                    "explanation": explanation,
                    "supporting_sources": self._rag_source_summaries(rag_sources),
                    "prerequisite_analysis": {
                        "missing_prerequisite_count": len(
                            (prerequisite_analysis or {}).get("missing_prerequisites", []) or []
                        ),
                        "can_proceed": (prerequisite_analysis or {}).get("can_proceed", True),
                        "suggested_next_steps": (prerequisite_analysis or {}).get("suggested_next_steps", []),
                    },
                }
            )

        recommendations.sort(key=lambda r: r["match_score"], reverse=True)
        return recommendations

    def _rag_source_summaries(self, rag_sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Produce compact summaries from RAG retrieval results for the API response."""
        summaries: List[Dict[str, Any]] = []
        for s in rag_sources:
            summaries.append(
                {
                    "document_id": s.get("document_id", ""),
                    "title": s.get("title", ""),
                    "chunk_id": s.get("chunk_id", ""),
                    "source_type": s.get("source_type", ""),
                    "section": s.get("section", ""),
                    "relevance_score": s.get("score", 0.0),
                }
            )
        return summaries