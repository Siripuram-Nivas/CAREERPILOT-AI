"""CareerPilot AI - AI Lab API Endpoints."""

import logging
from typing import Dict, Any, Optional

from fastapi import APIRouter, Body, HTTPException, status

from app.ai_engine.search.bfs import bfs_demonstrate as bfs_find_path
from app.ai_engine.search.astar import astar_demonstrate as  astar_search
from app.ai_engine.games.minimax_demo import minimax_demo
from app.ai_engine.reasoning.inference_engine import InferenceEngine
from app.ai_engine.planning.state_planner import INTERVIEW_PROBLEM, StateVar, plan_initial_to_goal
from app.ai_engine.learning.career_classifier import quick_train, quick_predict, classifier
from app.ai_engine.uncertainty.bayesian_network import bayesian_update
from app.database.connection import get_db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["ai-lab"])


@router.post("/bfs", response_model=Dict[str, Any], status_code=200, tags=["ai-lab"])
async def bfs_endpoint(
    initial_state: str = Body(...),
    goal_state: str = Body(...),
    graph: Dict[str, list] = Body(...),
) -> Dict[str, Any]:
    """BFS search demonstration."""
    result = bfs_find_path(initial_state, goal_state, graph)
    return result


@router.post("/astar", response_model=Dict[str, Any], status_code=200, tags=["ai-lab"])
async def astar_endpoint(
    initial_state: str = Body(...),
    goal_state: str = Body(...),
    graph: Dict[str, list] = Body(...),
    heuristic: Optional[Dict[str, float]] = Body(default=None),
) -> Dict[str, Any]:
    """A* search demonstration."""
    result = astar_search(initial_state, goal_state, graph, heuristic)
    return result


@router.post("/minimax", response_model=Dict[str, Any], status_code=200, tags=["ai-lab"])
async def minimax_endpoint(
    game_state: Dict[str, Any] = Body(..., embed=True),
) -> Dict[str, Any]:
    """Minimax (alpha-beta) Tic-Tac-Toe decision demonstration."""
    try:
        return minimax_demo(game_state)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))


@router.post("/bayesian", response_model=Dict[str, Any], status_code=200, tags=["ai-lab"])
async def bayesian_endpoint(
    prior_mastery: str = Body(...),
    assessment_performance: str = Body(...),
) -> Dict[str, Any]:
    """Bayesian network update for skill mastery estimation."""
    try:
        return bayesian_update(prior_mastery, assessment_performance)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))


@router.post("/classifier/predict", response_model=Dict[str, Any], status_code=200, tags=["ai-lab"])
async def classifier_predict_endpoint(
    features: Dict[str, Any] = Body(...),
) -> Dict[str, Any]:
    """ML career classifier prediction."""
    from dataclasses import asdict

    return asdict(quick_predict(features))


@router.post("/classifier/train", response_model=Dict[str, Any], status_code=200, tags=["ai-lab"])
async def classifier_train_endpoint() -> Dict[str, Any]:
    """ML career classifier training."""
    result = quick_train()
    return {"training_results": {
        "accuracy": result.accuracy,
        "confusion_matrix": result.confusion_matrix.tolist() if hasattr(result.confusion_matrix, 'tolist') else result.confusion_matrix,
        "classification_report": result.classification_report_dict,
        "feature_names": result.feature_names,
        "label_classes": result.label_encoder_classes,
        "test_accuracy": result.test_accuracy,
    }}


@router.post("/plan", response_model=Dict[str, Any], status_code=200, tags=["ai-lab"])
async def plan_endpoint(
    initial_state: Dict[str, Any] = Body(...),
    goal_state: Dict[str, Any] = Body(...),
) -> Dict[str, Any]:
    """State-space planning demonstration."""
    def _to_state(raw):
        state = {}
        for key, value in (raw or {}).items():
            try:
                state[StateVar(str(key))] = bool(value)
            except ValueError:
                continue  # ignore unknown state variables
        return state

    result = plan_initial_to_goal(
        initial_state=_to_state(initial_state),
        goal_state=_to_state(goal_state),
        actions=INTERVIEW_PROBLEM["available_actions"],
    )
    result["available_actions"] = [
        {
            "action_id": a.action_id,
            "name": a.name,
            "preconditions": [p.value for p in a.preconditions],
            "effects_add": [v.value for v in a.effects_add],
        }
        for a in INTERVIEW_PROBLEM["available_actions"]
    ]
    return result

@router.post("/inference", response_model=Dict[str, Any], status_code=200, tags=["ai-lab"])
async def inference_endpoint(
    facts: list = Body(..., embed=True),
) -> Dict[str, Any]:
    """Module V — forward-chaining inference over the career-guidance rules.

    Body: {"facts": ["student_knows_html", ...]} (a bare list is also accepted).
    """
    from app.ai_engine.reasoning.inference_engine import InferenceEngine

    if isinstance(facts, dict):  # defensive: {"facts": [...]} unwrapped by FastAPI normally
        facts = facts.get("facts", [])
    if not isinstance(facts, list) or not all(isinstance(f, str) for f in facts):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="facts must be a list of strings",
        )
    engine = InferenceEngine(rule_set="career_guidance")
    result = engine.run(initial_facts=facts)
    derived = [f for f in result["all_facts"] if f not in facts]
    return {
        "input_facts": list(facts),
        "applicable_rules": engine.rules,
        "activated_rules": result["activated_rules"],
        "rule_details": result["rule_details"],
        "derived_facts": derived,
        "conclusions": result["conclusions"],
        "all_facts": result["all_facts"],
        "explanation": result["explanation"],
        "no_match": len(result["activated_rules"]) == 0,
    }


@router.get("/knowledge", response_model=Dict[str, Any], status_code=200, tags=["ai-lab"])
async def knowledge_snapshot_endpoint() -> Dict[str, Any]:
    """Module VI — structured knowledge snapshot (careers, skills, relationships)."""
    from app.ai_engine.knowledge.knowledge_base import get_knowledge_base

    return get_knowledge_base().snapshot()


@router.post("/knowledge/query", response_model=Dict[str, Any], status_code=200, tags=["ai-lab"])
async def knowledge_query_endpoint(
    query_type: str = Body(...),
    career_id: str = Body(default=None),
    skill_id: str = Body(default=None),
    student_profile: Dict[str, Any] = Body(default=None),
) -> Dict[str, Any]:
    """Module VI — traceable knowledge queries (career_match|prerequisites|career_skills)."""
    from app.ai_engine.knowledge.knowledge_base import get_knowledge_base

    kb = get_knowledge_base()
    try:
        if query_type == "prerequisites":
            if not skill_id:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="skill_id is required")
            return kb.prerequisites_for(skill_id)
        if query_type == "career_skills":
            if not career_id:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="career_id is required")
            return kb.career_skills(career_id)
        if query_type == "career_match":
            return kb.career_match(student_profile or {})
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail="query_type must be one of: career_match, prerequisites, career_skills",
    )
