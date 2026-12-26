"""Module I — Introduction to Artificial Intelligence: Career Coach Agent.

Defines an intelligent Career Coach Agent with:
- Agent: System that perceives environment and acts upon it
- Environment: The career/learning ecosystem
- Sensors/inputs: Student profile data, assessment results, career knowledge
- Actions: Recommendations, roadmap generation, skill gap identification
- Goals: Help student reach target career, minimize skill gaps
- Performance measures: Match scores, skill gap reduction, progress percentage
"""

from typing import Dict, List, Any, Optional
from datetime import datetime


class CareerCoachAgent:
    """An intelligent Career Coach Agent that processes student information,
    analyzes career suitability, recommends actions, and adapts based on progress.
    
    This agent operates on the careerPilot AI system and uses the structured
    recommendation engine, planning algorithms, and RAG pipeline to provide
    evidence-based career guidance.
    """
    
    def __init__(self, db_client=None):
        self.db_client = db_client
        self.name = "CareerCoachAgent"
        self.version = "1.0.0"
    
    def analyze(self, student_profile: Dict[str, Any], target_career_id: str = None) -> Dict[str, Any]:
        """Analyze a student's profile and provide career recommendations.
        
        Args:
            student_profile: Dictionary containing student profile data from MongoDB
            target_career_id: Optional target career ID to focus the analysis on
        
        Returns:
            Dictionary with analysis results including recommendations, analysis_id,
            and confidence metrics
        """
        analysis_id = f"analysis-{datetime.utcnow().timestamp()}"
        
        # Stage 1: Structured profile analysis
        profile_evidence = self._extract_profile_evidence(student_profile)
        
        # Stage 2: Rule-based skill matching (will be replaced by engine call)
        # For now, use structured analysis
        matched_skills, missing_skills = self._match_skills(profile_evidence, target_career_id)
        
        # Stage 3: Prerequisite analysis
        prerequisite_analysis = self._analyze_prerequisites(profile_evidence, target_career_id)
        
        # Stage 4: RAG-based knowledge retrieval (will be engine call)
        # For now, generate basic explanation
        explanation = self._generate_explanation(
            profile_evidence, matched_skills, missing_skills, prerequisite_analysis
        )
        
        # Stage 5: Explainability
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
        
        # Log the execution
        self._log_execution("career_coach_analyze", result)
        
        return result
    
    def _extract_profile_evidence(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        """Extract relevant evidence from student profile for analysis."""
        evidence = {
            "skills": profile.get("skill_proficiency", {}),
            "programming_languages": profile.get("programming_languages", []),
            "interests": profile.get("interests", []),
            "projects": profile.get("projects", []),
            "education_level": profile.get("education_level", ""),
            "career_preferences": profile.get("career_preferences", []),
            "available_hours_per_week": profile.get("available_hours_per_week", 0),
        }
        return evidence
    
    def _match_skills(
        self, evidence: Dict[str, Any], target_career_id: str = None
    ) -> tuple[List[str], List[str]]:
        """Match student skills against career requirements.
        
        Returns:
            Tuple of (matched_skills, missing_skills)
        """
        # This is a simplified version; the actual engine uses the 
        # documented scoring algorithm
        student_skills = evidence.get("skills", {})
        matched = []
        missing = []
        
        # If no target career, use general matching
        if not target_career_id:
            # Simple heuristic: show skills the student has vs common skills
            all_known = set(student_skills.keys())
            # Common career skills for demonstration
            common_career_skills = ["html", "css", "javascript", "python", "react", "nodejs", "sql", "docker"]
            for skill in common_career_skills:
                if skill in all_known:
                    matched.append(skill)
                else:
                    missing.append(skill)
            return matched, missing
        
        # TODO: Full integration with recommendation engine
        # For now, return empty lists
        return [], []
    
    def _analyze_prerequisites(
        self, evidence: Dict[str, Any], target_career_id: str = None
    ) -> Dict[str, Any]:
        """Analyze skill and learning prerequisites for a target career."""
        return {
            "missing_prerequisites": [],
            "can_proceed": True,
            "suggested_next_steps": [],
        }
    
    def _generate_explanation(
        self, evidence: Dict[str, Any], matched: List[str], missing: List[str],
        prerequisite_analysis: Dict[str, Any]
    ) -> str:
        """Generate a human-readable explanation of the analysis."""
        parts = []
        
        if matched:
            parts.append(f"You have skills in: {', '.join(matched)}.")
        
        if missing:
            parts.append(f"Consider developing skills in: {', '.join(missing)}.")
        
        if evidence.get("interests"):
            interests = ', '.join(evidence["interests"][:3])
            parts.append(f"Your interest in {interests} is noted.")
        
        if evidence.get("available_hours_per_week", 0) > 0:
            hours = evidence["available_hours_per_week"]
            parts.append(f"You have {hours} hours per week available for learning.")
        
        if not parts:
            parts.append("Analysis complete based on available profile data.")
        
        return " ".join(parts)
    
    def _generate_recommendations(
        self, evidence: Dict[str, Any], matched: List[str], missing: List[str],
        target_career_id: str = None
    ) -> List[Dict[str, Any]]:
        """Generate career recommendations based on analysis."""
        recommendations = []
        
        # If we have a target career, create a recommendation for it
        if target_career_id:
            match_score = self._calculate_match_score(evidence, target_career_id)
            recommendations.append({
                "career_id": target_career_id,
                "career_title": self._get_career_title(target_career_id),
                "match_score": match_score,
                "matched_skills": matched,
                "missing_skills": missing,
                "explanation": self._generate_explanation(evidence, matched, missing, {}),
                "supporting_sources": [],
            })
        else:
            # Generate recommendations for all three core careers
            core_careers = ["full-stack-developer", "data-analyst", "ai-ml-engineer"]
            for career_id in core_careers:
                match_score = self._calculate_match_score(evidence, career_id)
                recommendations.append({
                    "career_id": career_id,
                    "career_title": self._get_career_title(career_id),
                    "match_score": match_score,
                    "matched_skills": matched[:3],  # Top 3 matched
                    "missing_skills": missing[:3],    # Top 3 missing
                    "explanation": self._generate_explanation(evidence, matched, missing, {}),
                    "supporting_sources": [],
                })
        
        return recommendations
    
    def _calculate_match_score(self, evidence: Dict[str, Any], target_career_id: str) -> int:
        """Calculate a match score (0-100) for a target career.
        
        Uses a structured algorithm: Weighted matched competency score / 
        Total required competency weight, normalized to 0-100.
        """
        from app.ai_engine.recommendations.scoring import calculate_match_score
        
        # Get career requirements from knowledge base
        # For now, use default requirements
        from app.database.connection import get_db
        db = get_db()
        career_doc = db.careers.find_one({"career_id": target_career_id})
        
        if career_doc and "required_skills" in career_doc:
            career_skills = career_doc["required_skills"]
        else:
            # Default career skill definitions
            career_skills = self._get_default_career_skills(target_career_id)
        
        student_skills = evidence.get("skills", {})
        
        return calculate_match_score(student_skills, career_skills)
    
    def _get_career_title(self, career_id: str) -> str:
        """Get the human-readable career title from career ID."""
        titles = {
            "full-stack-developer": "Full Stack Developer",
            "data-analyst": "Data Analyst",
            "ai-ml-engineer": "AI/ML Engineer",
        }
        return titles.get(career_id, target_career_id.replace("-", " ").title())
    
    def _get_default_career_skills(self, career_id: str) -> List[Dict[str, Any]]:
        """Get default skill requirements for a career (fallback)."""
        defaults = {
            "full-stack-developer": [
                {"skill_id": "html", "weight": 3},
                {"skill_id": "css", "weight": 3},
                {"skill_id": "javascript", "weight": 5},
                {"skill_id": "react", "weight": 4},
                {"skill_id": "nodejs", "weight": 4},
                {"skill_id": "database", "weight": 3},
                {"skill_id": "api", "weight": 3},
            ],
            "data-analyst": [
                {"skill_id": "python", "weight": 5},
                {"skill_id": "sql", "weight": 4},
                {"skill_id": "statistics", "weight": 4},
                {"skill_id": "data-visualization", "weight": 3},
                {"skill_id": "data-cleaning", "weight": 3},
                {"skill_id": "excel", "weight": 2},
            ],
            "ai-ml-engineer": [
                {"skill_id": "python", "weight": 5},
                {"skill_id": "mathematics", "weight": 4},
                {"skill_id": "statistics", "weight": 4},
                {"skill_id": "machine-learning", "weight": 5},
                {"skill_id": "model-evaluation", "weight": 3},
                {"skill_id": "deep-learning", "weight": 4},
            ],
        }
        return defaults.get(career_id, [])
    
    def _log_execution(self, algorithm: str, result: Dict[str, Any]) -> None:
        """Log algorithm execution for observability."""
        import logging
        logger = logging.getLogger(__name__)
        logger.info(
            "Agent execution: algorithm=%s, analysis_id=%s, recommendations=%d",
            algorithm,
            result.get("analysis_id", "unknown"),
            len(result.get("recommendations", [])),
        )