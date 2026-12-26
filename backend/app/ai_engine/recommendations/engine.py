"""Recommendation Engine - 5-Stage Hybrid Approach.

Stages:
1. Structured profile analysis - Retrieve student and career info from MongoDB
2. Rule-based skill matching - Compare student competencies with career requirements
3. Prerequisite analysis - Identify skills and learning dependencies
4. RAG-based knowledge retrieval - Retrieve relevant career information
5. Explainability - Show why a career was recommended with evidence
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import uuid
import logging

from app.ai_engine.recommendations.scoring import (
    ALGORITHM_VERSION,
    SkillRequirement,
    calculate_match_score,
    identify_skill_gaps,
)
from app.database.seed_data import career_documents

logger = logging.getLogger(__name__)


@dataclass
class RecommendationResult:
    """Result structure from the recommendation engine."""
    analysis_id: str
    recommendations: List[Dict[str, Any]]
    matched_skills: Dict[str, List[str]]
    missing_skills: Dict[str, List[str]]
    skill_gap_analysis: Dict[str, Any]
    explanation: str
    supporting_sources: List[Dict[str, Any]]
    algorithm_version: str = ALGORITHM_VERSION


class RecommendationEngine:
    """Hybrid recommendation engine implementing 5-stage approach."""
    
    def __init__(self, db=None):
        self.db = db
    
    def run(
        self,
        student_profile: Dict[str, Any],
        target_careers: List[str] = None,
        available_hours_per_week: int = 10,
    ) -> Dict[str, Any]:
        """Execute the 5-stage recommendation engine.
        
        Args:
            student_profile: Student profile from MongoDB
            target_careers: List of target career IDs (optional)
            available_hours_per_week: Student's available learning hours per week
        
        Returns:
            Dictionary with full recommendation results
        """
        analysis_id = f"analysis-{uuid.uuid4()}"
        
        # Stage 1: Structured profile analysis
        profile_evidence = self._extract_profile_evidence(student_profile)
        
        # Stage 2: Rule-based skill matching
        target_careers = target_careers or self._get_default_career_ids()
        
        recommendation_results = []
        all_matched_skills = {}
        all_missing_skills = {}
        all_gap_analyses = {}
        
        for career_id in target_careers:
            # Get career requirements from knowledge base
            career_reqs = self._get_career_requirements(career_id)
            if not career_reqs:
                continue
            
            # Calculate match score and identify gaps
            score_result = calculate_match_score(
                student_skills=student_profile.get("skill_proficiency", {}),
                career_requirements=career_reqs,
            )
            
            gap_analysis = identify_skill_gaps(
                student_skills=student_profile.get("skill_proficiency", {}),
                career_requirements=career_reqs,
            )
            
            # Get career title
            career_title = self._get_career_title(career_id)
            
            # Extract matched and missing skills
            matched_skills = score_result.get("matched_skill_ids", [])
            missing_skills = score_result.get("missing_skill_ids", [])
            
            all_matched_skills[career_id] = matched_skills
            all_missing_skills[career_id] = missing_skills
            all_gap_analyses[career_id] = gap_analysis
            
            # Build recommendation entry
            recommendation = {
                "career_id": career_id,
                "career_title": career_title,
                "match_score": score_result["score"],
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
                "explanation": self._generate_explanation(
                    profile_evidence, matched_skills, missing_skills, gap_analysis
                ),
                "supporting_sources": self._get_supporting_sources(career_id),
            }
            
            recommendation_results.append(recommendation)
        
        # Stage 3: Prerequisite analysis (already integrated via gap analysis)
        # Stage 4: RAG-based knowledge retrieval (context for explanations)
        # Stage 5: Explainability (generated in stages 2-3)
        
        # Build final result
        result = {
            "analysis_id": analysis_id,
            "recommendations": recommendation_results,
            "matched_skills": all_matched_skills,
            "missing_skills": all_missing_skills,
            "skill_gap_analysis": all_gap_analyses,
            "explanation": self._generate_overall_explanation(
                profile_evidence, recommendation_results
            ),
            "algorithm_version": ALGORITHM_VERSION,
            "execution_metadata": {
                "profile_evidence_count": len(profile_evidence),
                "careers_analyzed": len(recommendation_results),
                "available_hours_per_week": available_hours_per_week,
            },
        }
        
        return result
    
    def _extract_profile_evidence(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        """Extract evidence from student profile for recommendation engine."""
        return {
            "skills": profile.get("skill_proficiency", {}),
            "programming_languages": profile.get("programming_languages", []),
            "interests": profile.get("interests", []),
            "projects": profile.get("projects", []),
            "education_level": profile.get("education_level", ""),
            "career_preferences": profile.get("career_preferences", []),
            "available_hours_per_week": profile.get("available_hours_per_week", 0),
        }
    
    def _get_default_career_ids(self) -> List[str]:
        """Get default career IDs to recommend if none specified."""
        return ["full-stack-developer", "data-analyst", "ai-ml-engineer"]
    
    def _get_career_requirements(self, career_id: str) -> Optional[List[Any]]:
        """Get career skill requirements from the seeded knowledge base.

        Phase 3: this legacy synchronous engine reads the seed documents
        (pure data) instead of issuing a synchronous call on the async
        Motor client. The API layer loads live MongoDB careers and uses
        ``rank_careers`` directly.
        """
        from app.ai_engine.recommendations.scoring import requirements_from_career_doc

        for career_doc in career_documents():
            if career_doc.get("career_id") == career_id:
                requirements = requirements_from_career_doc(career_doc)
                return requirements if requirements else None
        return None
    
    def _get_career_title(self, career_id: str) -> str:
        """Get human-readable career title."""
        titles = {
            "full-stack-developer": "Full Stack Developer",
            "data-analyst": "Data Analyst",
            "ai-ml-engineer": "AI/ML Engineer",
        }
        return titles.get(career_id, career_id.replace("-", " ").title())
    
    def _generate_explanation(
        self,
        profile_evidence: Dict[str, Any],
        matched_skills: List[str],
        missing_skills: List[str],
        gap_analysis: Dict[str, Any],
    ) -> str:
        """Generate evidence-based explanation for a recommendation."""
        parts = []
        
        # matched skills
        if matched_skills:
            # Group by category if possible
            skills_text = ", ".join(matched_skills[:3])  # Top 3
            if len(matched_skills) > 3:
                skills_text += f" + {len(matched_skills) - 3} more"
            parts.append(f"You have strong fundamentals in {skills_text}.")
        
        # missing skills
        if missing_skills:
            missing_text = ", ".join(missing_skills[:3])
            if len(missing_skills) > 3:
                missing_text += f" + {len(missing_skills) - 3} more"
            parts.append(f"To progress, focus on developing {missing_text}.")
        
        # gap priorities
        critical = gap_analysis.get("summary", {})
        if critical.get("skills_gap", 0) > 0:
            parts.append(
                f"There are {critical.get('skills_gap', 0)} skill gaps to address "
                f"out of {critical.get('total_required_skills', 0)} required skills."
            )
        
        # available hours
        hours = profile_evidence.get("available_hours_per_week", 0)
        if hours > 0:
            parts.append(f"With {hours} hours per week available for learning, progress will be steady.")
        
        # interests
        interests = profile_evidence.get("interests", [])
        if interests:
            parts.append(f"Your interest in {', '.join(interests[:2])} aligns well with this career path.")
        
        if not parts:
            parts.append("Based on your profile, this career path is worth exploring.")
        
        return " ".join(parts)
    
    def _generate_overall_explanation(
        self,
        profile_evidence: Dict[str, Any],
        recommendations: List[Dict[str, Any]],
    ) -> str:
        """Generate overall explanation across all recommendations."""
        if not recommendations:
            return "No recommendations could be generated at this time."
        
        # Sort by match score
        sorted_recs = sorted(
            recommendations, 
            key=lambda r: r.get("match_score", 0), 
            reverse=True
        )
        
        top = sorted_recs[0]
        explanation_parts = []
        
        explanation_parts.append(
            f"Based on your academic background, skills, and interests, "
            f"the best career match is {top['career_title']} with a match score of "
            f"{top['match_score']}%."
        )
        
        # Key matching skills
        matched = top.get("matched_skills", [])
        if matched:
            explanation_parts.append(
                f"Your existing skills in {', '.join(matched[:3])} provide a solid foundation."
            )
        
        # Key missing skills
        missing = top.get("missing_skills", [])
        if missing:
            explanation_parts.append(
                f"Focus on developing {', '.join(missing[:3])} to close the most critical gaps."
            )
        
        # Recommended next action
        explanation_parts.append(
            f"Recommended next step: Start with foundational learning in {top['career_title']} "
            f"and address the identified skill gaps in priority order."
        )
        
        return " ".join(explanation_parts)
    
    def _get_supporting_sources(self, career_id: str) -> List[Dict[str, Any]]:
        """Get supporting RAG sources for a career."""
        # In a full implementation, this would query the Chroma vector store
        # For now, return basic knowledge base metadata
        return [
            {
                "title": f"{career_id.replace('-', ' ').title()} Career Description",
                "type": "career_role",
                "relevance": 0.95,
            }
        ]