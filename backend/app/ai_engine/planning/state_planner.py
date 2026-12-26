"""Module VII — State-Space Planning."""

from typing import Dict, Any, List, Optional
from enum import Enum


class StateVar(Enum):
    """State variables for planning domain."""
    DSA_COMPLETED = "dsa_completed"
    RESUME_DRAFT = "resume_draft"
    MOCK_INTERVIEW = "mock_interview"
    INTERVIEW_READY = "interview_ready"


class ActionType(Enum):
    """Action types in planning domain."""
    COMPLETE_DSA = "complete_dsa"
    BECOME_INTERVIEW_READY = "become_interview_ready"


class STRIPSAction:
    """STRIPS-style action."""
    def __init__(self, action_id, name, preconditions=None, effects_add=None, effects_remove=None, cost=1):
        self.action_id = action_id
        self.name = name
        self.preconditions = preconditions or set()
        self.effects_add = effects_add or set()
        self.effects_remove = effects_remove or set()
        self.cost = cost


# Predefined actions
DSA_ACTION = STRIPSAction("complete_dsa", "Complete DSA Basics", 
                          preconditions=set(), effects_add={StateVar.DSA_COMPLETED}, cost=10)
INTERVIEW_ACTION = STRIPSAction("become_interview_ready", "Become Interview Ready",
                                preconditions={StateVar.MOCK_INTERVIEW, StateVar.DSA_COMPLETED}, 
                                effects_add={StateVar.INTERVIEW_READY}, cost=10)

# Planning problem
INTERVIEW_PROBLEM = {
    "name": "Interview Ready",
    "initial_state": {StateVar.DSA_COMPLETED: False, StateVar.MOCK_INTERVIEW: False, StateVar.INTERVIEW_READY: False},
    "goal_state": {StateVar.INTERVIEW_READY: True},
    "available_actions": [DSA_ACTION, INTERVIEW_ACTION],
}


def plan_initial_to_goal(initial_state, goal_state, actions):
    """Generate action sequence from initial to goal state using BFS through state space."""
    from collections import deque
    
    initial_key = "|".join(f"{k}={v}" for k, v in sorted(initial_state.items(), key=lambda kv: str(kv[0])))
    goal_key = "|".join(f"{k}={v}" for k, v in sorted(goal_state.items(), key=lambda kv: str(kv[0])))
    
    if initial_key == goal_key:
        return {"action_sequence": [], "plan_valid": True, "nodes_expanded": 0}
    
    _initial_facts = {k for k, v in initial_state.items() if v}
    queue = deque([(initial_key, [], set(_initial_facts))])
    visited = {initial_key}
    
    while queue:
        current_key, action_sequence, current_facts = queue.popleft()
        
        for action in actions:
            # Check preconditions
            if not all(p in current_facts for p in action.preconditions):
                continue
            
            # Apply action
            new_facts = set(current_facts)
            new_facts.update(action.effects_add)
            new_facts.difference_update(action.effects_remove)
            
            new_key = "|".join(sorted(f"{k}=True" for k in new_facts))
            
            if new_key in visited:
                continue
            
            visited.add(new_key)
            new_sequence = action_sequence + [action.action_id]
            
            # Check goal
            if all((k in new_facts) for k, v in goal_state.items() if v):
                return {
                    "action_sequence": new_sequence,
                    "plan_valid": True,
                    "nodes_expanded": len(visited),
                    "exploration_order": list(visited),
                    "goal_reached": True,
                    "unreachable_goal_reason": None,
                    "plan_explanation": f"Plan: {' -> '.join(new_sequence)}"
                }
            
            queue.append((new_key, new_sequence, new_facts))
    
    return {
        "action_sequence": [],
        "plan_valid": False,
        "nodes_expanded": len(visited),
        "exploration_order": list(visited),
        "goal_reached": False,
        "unreachable_goal_reason": "Goal unreachable with available actions",
        "plan_explanation": "Goal cannot be achieved from initial state with available actions"
    }
