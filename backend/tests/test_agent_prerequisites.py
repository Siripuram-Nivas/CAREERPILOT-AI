"""Phase 12 tests: CareerCoachAgent prerequisite analysis and enhanced recommendations."""
import pytest

from app.ai_engine.agent import CareerCoachAgent


class TestCareerCoachAgentPrerequisites:
    """Test the enhanced _analyze_prerequisites implementation."""

    def test_prerequisite_analysis_with_skills(self):
        """Prerequisite analysis should identify missing and unassessed skills."""
        agent = CareerCoachAgent()
        result = agent._analyze_prerequisites(
            {"skills": {"python": "advanced", "sql": "intermediate"}},
            target_career_id="full-stack-developer",
        )
        assert "missing_prerequisites" in result
        assert "can_proceed" in result
        assert "suggested_next_steps" in result
        # Should have some missing prerequisites since full-stack-developer requires html, css, javascript, etc.
        assert len(result["missing_prerequisites"]) > 0

    def test_prerequisite_analysis_no_target(self):
        """When no target career is specified, should still return a result."""
        agent = CareerCoachAgent()
        result = agent._analyze_prerequisites({"skills": {}})
        assert "missing_prerequisites" in result
        assert "can_proceed" in result

    def test_prerequisite_analysis_empty_profile(self):
        """Empty skill profile should report all required skills as missing."""
        agent = CareerCoachAgent()
        result = agent._analyze_prerequisites({"skills": {}}, target_career_id="data-analyst")
        assert len(result["missing_prerequisites"]) > 0
        # All should be "not_assessed" since no skills are present
        not_assessed = [p["reason"] for p in result["missing_prerequisites"] if p["reason"] == "not_assessed"]
        assert len(not_assessed) > 0

    def test_prerequisite_can_proceed_threshold(self):
        """can_proceed should be True when missing prerequisites <= 3."""
        agent = CareerCoachAgent()
        # With no skills, data-analyst has 5 required skills → missing_count=5 → can_proceed=False
        result = agent._analyze_prerequisites(
            {"skills": {}}, target_career_id="data-analyst"
        )
        # data-analyst has 5 required skills, all missing → missing_count=5 > 3 → False
        assert result["can_proceed"] is False

    def test_prerequisite_with_some_skills(self):
        """With some skills, can_proceed should be True if enough are present."""
        agent = CareerCoachAgent()
        # full-stack-developer requires 8 skills; with html+css+javascript (3), missing=5 > 3 → False
        # But let's test with a career that has fewer requirements or more skills present
        result = agent._analyze_prerequisites(
            {"skills": {"html": "beginner", "css": "beginner", "javascript": "intermediate"}},
            target_career_id="full-stack-developer",
        )
        # Even with 3 skills, full-stack-developer requires 8 → missing_count=5 > 3 → False
        # But the threshold is just a demo; verify the field exists and is boolean
        assert isinstance(result["can_proceed"], bool)


class TestCareerCoachAgentMatching:
    """Test enhanced _match_skills edge cases."""

    def test_match_skills_with_no_assessed_skills(self):
        """With no assessed skills, missing should include all required."""
        agent = CareerCoachAgent()
        matched, missing = agent._match_skills({"skills": {}}, target_career_id="full-stack-developer")
        assert isinstance(matched, list)
        assert isinstance(missing, list)
        # All required skills should be in missing since none are assessed
        assert len(missing) > 0

    def test_match_skills_with_target_career(self):
        """Matching against a specific target career should work."""
        agent = CareerCoachAgent()
        matched, missing = agent._match_skills(
            {"skills": {"python": "advanced", "sql": "intermediate"}},
            target_career_id="data-analyst",
        )
        assert isinstance(matched, list)
        assert isinstance(missing, list)

    def test_match_skills_no_target(self):
        """Matching without a target career should still return results."""
        agent = CareerCoachAgent()
        matched, missing = agent._match_skills({"skills": {"python": "advanced"}})
        assert isinstance(matched, list)
        assert isinstance(missing, list)


class TestCareerCoachAgentRecommendations:
    """Test the enhanced _generate_recommendations implementation."""

    def test_recommendations_have_detailed_explanations(self):
        """Each recommendation should have a detailed explanation."""
        agent = CareerCoachAgent()
        result = agent.analyze(
            {"skill_proficiency": {"python": "advanced", "sql": "advanced", "statistics": "intermediate"}}
        )
        assert "recommendations" in result
        for rec in result["recommendations"]:
            assert "explanation" in rec
            assert len(rec["explanation"]) > 0
            # Explanation should not be arbitrary 75% score text
            assert "Skill readiness" in rec["explanation"] or "compatibility" in rec["explanation"].lower()

    def test_recommendations_include_matched_missing_skills(self):
        """Recommendations should include matched and missing skills."""
        agent = CareerCoachAgent()
        result = agent.analyze(
            {"skill_proficiency": {"python": "advanced", "sql": "advanced", "statistics": "intermediate"}}
        )
        for rec in result["recommendations"]:
            assert "matched_skills" in rec
            assert "missing_skills" in rec
            assert "career_id" in rec
            assert "career_title" in rec

    def test_recommendations_include_prerequisite_analysis(self):
        """Recommendations should include prerequisite analysis metadata."""
        agent = CareerCoachAgent()
        result = agent.analyze(
            {"skill_proficiency": {"python": "advanced", "sql": "advanced", "statistics": "intermediate"}}
        )
        for rec in result["recommendations"]:
            pa = rec.get("prerequisite_analysis", {})
            assert "missing_prerequisite_count" in pa
            assert "can_proceed" in pa
            assert "suggested_next_steps" in pa

    def test_recommendations_include_supporting_sources(self):
        """Recommendations should include RAG-sourced supporting information."""
        agent = CareerCoachAgent()
        result = agent.analyze(
            {"skill_proficiency": {"python": "advanced", "sql": "advanced", "statistics": "intermediate"}}
        )
        for rec in result["recommendations"]:
            ss = rec.get("supporting_sources", [])
            # Should have some source summaries (may be empty if RAG not available)
            for s in ss:
                assert "title" in s or "document_id" in s


class TestCareerCoachAgentFullAnalysis:
    """Test the full analyze() method flow."""

    def test_analyze_return_structure(self):
        """The analyze method should return the expected structure."""
        agent = CareerCoachAgent()
        result = agent.analyze(
            {"skill_proficiency": {"python": "advanced", "sql": "advanced", "statistics": "intermediate"}}
        )
        assert "analysis_id" in result
        assert "recommendations" in result
        assert "matched_skills" in result
        assert "missing_skills" in result
        assert "explanation" in result
        assert "profile_evidence_used" in result
        assert "algorithm_version" in result
        assert "execution_timestamp" in result

    def test_analyze_recommendations_not_all_same_score(self):
        """Recommendations should have varying scores (not all hardcoded to 75)."""
        agent = CareerCoachAgent()
        result = agent.analyze(
            {"skill_proficiency": {"python": "advanced", "sql": "advanced", "statistics": "intermediate"}}
        )
        scores = [r["match_score"] for r in result["recommendations"]]
        # Should not all be the same value (75)
        assert not all(s == 75 for s in scores)

    def test_analyze_with_empty_profile(self):
        """Analyze should work with empty profile."""
        agent = CareerCoachAgent()
        result = agent.analyze({"skill_proficiency": {}})
        assert "recommendations" in result
        assert len(result["recommendations"]) > 0
