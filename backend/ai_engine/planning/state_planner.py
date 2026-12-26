"""Module VII — Planning: State-Space Planning using Career Roadmap.

Implements state-space planning using the career roadmap as the planning domain.

Defines:
- Initial state: Student's current competencies, project experience, and completed tasks
- Goal state: Competencies and milestones needed for a selected target career
- Actions: Learning tasks, project completion, assessment, and interview preparation
- Preconditions: Requirements that must already be satisfied before performing an action
- Effects: How completing an action changes the student's state

Uses STRIPS-style representations where appropriate and supported by the syllabus.
"""

from typing import Dict, Any, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging

from app.ai_engine.planning.state_planner_types import State, Action, PlanningProblem
from app.database.connection import get_db

logger = logging.getLogger(__name__)


class StateVar(Enum):
    """Enum of state variables used in the planning domain."""
    DSA_COMPLETED = "dsa_completed"
    RESUME_DRAFT = "resume_draft"
    MOCK_INTERVIEW = "mock_interview"
    RESUME_POLISHED = "resume_polished"
    INTERVIEW_READY = "interview_ready"
    SKILL_HTML = "skill_html"
    SKILL_CSS = "skill_css"
    SKILL_JAVASCRIPT = "skill_javascript"
    SKILL_REACT = "skill_react"
    SKILL_NODE = "skill_node"
    SKILL_DATABASE = "skill_database"
    INTERVIEW_COMPLETED = "interview_completed"
    RESUME_READY = "resume_ready"


class ActionType(Enum):
    """Types of actions in the planning domain."""
    COMPLETE_DSA = "complete_dsa"
    POLISH_RESUME = "polish_resume"
    CONDUCT_MOCK_INTERVIEW = "conduct_mock_interview"
    BECOME_INTERVIEW_READY = "become_interview_ready"
    LEARN_HTML = "learn_html"
    LEARN_CSS = "learn_css"
    LEARN_JAVASCRIPT = "learn_javascript"
    LEARN_REACT = "learn_react"
    LEARN_NODE = "learn_node"
    LEARN_DATABASE = "learn_database"


@dataclass
class STRIPSAction:
    """STRIPS-style action with preconditions and effects."""
    action_id: str
    name: str
    preconditions: Set[StateVar] = field(default_factory=set)
    effects_add: Set[StateVar] = field(default_factory=set)
    effects_remove: Set[StateVar] = field(default_factory=set)
    estimated_cost: float = 1.0


# Define STRIPS actions for the career planning domain
DSA_BASICS_ACTION = STRIPSAction(
    action_id="complete_dsa",
    name="Complete DSA Basics",
    preconditions=set(),
    effects_add={StateVar.DSA_COMPLETED},
    effects_remove=set(),
    estimated_cost=10,  # hours
)

POLISH_RESUME_ACTION = STRIPSAction(
    action_id="polish_resume",
    name="Polish Resume",
    preconditions={StateVar.RESUME_DRAFT},
    effects_add={StateVar.RESUME_POLISHED},
    effects_remove=set(),
    estimated_cost=5,
)

CONDUCT_MOCK_INTERVIEW_ACTION = STRIPSAction(
    action_id="conduct_mock_interview",
    name="Conduct Mock Interview",
    preconditions={StateVar.DSA_COMPLETED},
    effects_add={StateVar.MOCK_INTERVIEW},
    effects_remove=set(),
    estimated_cost=15,
)

BECOME_INTERVIEW_READY_ACTION = STRIPSAction(
    action_id="become_interview_ready",
    name="Become Interview Ready",
    preconditions={StateVar.MOCK_INTERVIEW, StateVar.RESUME_POLISHED},
    effects_add={StateVar.INTERVIEW_READY},
    effects_remove=set(),
    estimated_cost=10,
)

LEARN_HTML_ACTION = STRIPSAction(
    action_id="learn_html",
    name="Learn HTML Fundamentals",
    preconditions=set(),
    effects_add={StateVar.SKILL_HTML},
    effects_remove=set(),
    estimated_cost=20,
)

LEARN_CSS_ACTION = STRIPSAction(
    action_id="learn_css",
    name="Learn CSS Fundamentals",
    preconditions={StateVar.SKILL_HTML},  # HTML is a prerequisite for CSS
    effects_add={StateVar.SKILL_CSS},
    effects_remove=set(),
    estimated_cost=20,
)

LEARN_JAVASCRIPT_ACTION = STRIPSAction(
    action_id="learn_javascript",
    name="Learn JavaScript Fundamentals",
    preconditions={StateVar.SKILL_CSS},  # CSS is a prerequisite
    effects_add={StateVar.SKILL_JAVASCRIPT},
    effects_remove=set(),
    estimated_cost=30,
)

LEARN_REACT_ACTION = STRIPSAction(
    action_id="learn_react",
    name="Learn React Fundamentals",
    preconditions={StateVar.SKILL_JAVASCRIPT},
    effects_add={StateVar.SKILL_REACT},
    effects_remove=set(),
    estimated_cost=25,
)

LEARN_DATABASE_ACTION = STRIPSAction(
    action_id="learn_database",
    name="Learn Database Fundamentals",
    preconditions={StateVar.SKILL_NODE},  # Node.js before database
    effects_add={StateVar.SKILL_DATABASE},
    effects_remove=set(),
    estimated_cost=25,
)


# Predefined planning problems (initial state -> goal state)
PLANNING_PROBLEMS = {
    "interview_ready_full_stack": PlanningProblem(
        name="Full Stack Developer Interview Ready",
        initial_state={
            StateVar.DSA_COMPLETED: False,
            StateVar.RESUME_DRAFT: True,
            StateVar.MOCK_INTERVIEW: False,
            StateVar.SKILL_HTML: False,
            StateVar.SKILL_CSS: False,
            StateVar.SKILL_JAVASCRIPT: False,
            StateVar.SKILL_REACT: False,
            StateVar.SKILL_NODE: False,
            StateVar.SKILL_DATABASE: False,
        },
        goal_state={
            StateVar.INTERVIEW_READY: True,
        },
        available_actions=[
            DSA_BASICS_ACTION,
            POLISH_RESUME_ACTION,
            CONDUCT_MOCK_INTERVIEW_ACTION,
            BECOME_INTERVIEW_READY_ACTION,
            LEARN_HTML_ACTION,
            LEARN_CSS_ACTION,
            LEARN_JAVASCRIPT_ACTION,
            LEARN_REACT_ACTION,
            LEARN_DATABASE_ACTION,
        ],
    ),
    "web_development_basic": PlanningProblem(
        name="Basic Web Development",
        initial_state={
            StateVar.SKILL_HTML: False,
            StateVar.SKILL_CSS: False,
            StateVar.SKILL_JAVASCRIPT: False,
        },
        goal_state={
            StateVar.SKILL_HTML: True,
            StateVar.SKILL_CSS: True,
            StateVar.SKILL_JAVASCRIPT: True,
        },
        available_actions=[
            LEARN_HTML_ACTION,
            LEARN_CSS_ACTION,
            LEARN_JAVASCRIPT_ACTION,
        ],
    ),
}


class StateSpacePlanner:
    """State-space planner that generates valid action sequences from initial to goal state."""
    
    def __init__(self):
        """Initialize the planner."""
        self.explored_states: Set[str] = set()
        self.expansion_order: List[str] = []
        self.nodes_expanded = 0
    
    def plan(
        self,
        initial_state: Dict[StateVar, bool],
        goal_state: Dict[StateVar, bool],
        actions: List[STRIPSAction],
    ) -> dict:
        """Generate a valid action sequence from initial state to goal state.
        
        Args:
            initial_state: Dictionary mapping StateVar to boolean (True = satisfied, False = not)
            goal_state: Dictionary mapping StateVar to boolean (True = target, achieve this)
            actions: List of STRIPSAction objects available to the planner
        
        Returns:
            Dictionary with planning results:
            - "action_sequence": List of action IDs forming the plan
            - "plan_valid": Whether a valid plan was found
            - "nodes_expanded": Number of states explored
            - "exploration_order": Order of state exploration
            - "goal_reached": Whether the goal state was achieved
            - "unreachable_goal_reason": Why the goal cannot be reached (if applicable)
            - "plan_explanation": Human-readable explanation of the plan
        """
        # Reset planner state
        self.explored_states = set()
        self.expansion_order = []
        self.nodes_expanded = 0
        
        # Convert initial/goal states to frozensets for hashing
        initial_state_key = self._state_to_key(initial_state)
        goal_state_key = self._state_to_key(goal_state)
        
        # Check if initial state already satisfies goal
        if self._state_satisfies_goal(initial_state, goal_state):
            return {
                "action_sequence": [],
                "plan_valid": True,
                "nodes_expanded": 0,
                "exploration_order": [],
                "goal_reached": True,
                "unreachable_goal_reason": None,
                "plan_explanation": "Initial state already satisfies the goal. No actions needed.",
            }
        
        # breadth-first search through state space
        # Each state transition applies one action
        
        # Queue: (current_state_key, action_sequence_so_far)
        from collections import deque
        
        queue = deque()
        queue.append((initial_state_key, [], set()))  # (state_key, actions_taken, satisfied_vars)
        
        # Track visited states to avoid cycles
        visited = set()
        visited.add(initial_state_key)
        
        plan_found = False
        result_sequence = []
        goal_reached = False
        unreachable_reason = None
        
        while queue:
            current_state_key, action_sequence, current_facts = queue.popleft()
            
            self.expansion_order.append(current_state_key)
            self.nodes_expanded += 1
            
            # Parse current state facts from key
            current_satisfied = self._key_to_state(current_state_key)
            
            # Try each available action
            for action in actions:
                # Check preconditions
                if not self._preconditions_satisfied(action.preconditions, current_satisfied):
                    continue
                
                # Apply action: add effects, remove effects
                new_facts = set(current_facts)
                new_facts.update(action.effects_add)
                new_facts.difference_update(action.effects_remove)
                
                # Convert to state key
                new_state_key = self._state_to_key_dict(new_facts)
                
                # Check if we've visited this state
                if new_state_key in visited:
                    continue
                
                visited.add(new_state_key)
                
                # New action sequence
                new_sequence = action_sequence + [action.action_id]
                
                # Check if goal is reached
                if self._goal_satisfied(new_facts, goal_state):
                    plan_found = True
                    result_sequence = new_sequence
                    goal_reached = True
                    break
                
                # Add to queue for further exploration
                queue.append((new_state_key, new_sequence, new_facts))
        
        if plan_found:
            return {
                "action_sequence": result_sequence,
                "plan_valid": True,
                "nodes_expanded": self.nodes_expanded,
                "exploration_order": self.expansion_order,
                "goal_reached": True,
                "unreachable_goal_reason": None,
                "plan_explanation": self._generate_plan_explanation(
                    result_sequence, initial_state, goal_state
                ),
            }
        else:
            # Goal is unreachable - determine why
            unreachable_reason = self._determine_unreachable_reason(
                initial_state, goal_state, actions
            )
            
            return {
                "action_sequence": [],
                "plan_valid": False,
                "nodes_expanded": self.nodes_expanded,
                "exploration_order": self.expansion_order,
                "goal_reached": False,
                "unreachable_goal_reason": unreachable_reason,
                "plan_explanation": self._generate_unreachable_explanation(
                    initial_state, goal_state, actions, unreachable_reason
                ),
            }
    
    def _state_to_key(self, state: Dict[StateVar, bool]) -> str:
        """Convert state dictionary to a hashable key string."""
        # Sort by state variable name for consistency
        parts = []
        for var in sorted(state.keys()):
            val = state[var]
            parts.append(f"{var.value}={val}")
        return "|".join(parts)
    
    def _key_to_state(self, key: str) -> Dict[StateVar, bool]:
        """Convert state key string back to dictionary."""
        state = {}
        if not key:
            return state
        
        for part in key.split("|"):
            if "=" in part:
                var_name, val = part.split("=", 1)
                state[StateVar(var_name)] = val.lower() == "true"
        
        return state
    
    def _state_to_key_dict(self, facts: Set[StateVar]) -> str:
        """Convert a set of satisfied state variables to key string."""
        parts = []
        for var in sorted(facts):
            parts.append(f"{var.value}=true")
        return "|".join(parts) if parts else "none=true"
    
    def _preconditions_satisfied(self, preconditions: Set[StateVar], 
                                  current_satisfied: Dict[StateVar, bool]) -> bool:
        """Check if all action preconditions are satisfied in the current state."""
        for var in preconditions:
            if var not in current_satisfied or not current_satisfied[var]:
                return False
        return True
    
    def _goal_satisfied(self, current_facts: Set[StateVar], goal_state: Dict[StateVar, bool]) -> bool:
        """Check if the goal state is satisfied by current facts."""
        for var, target_value in goal_state.items():
            current_value = var in current_facts
            if target_value and not current_value:
                return False  # Goal requires this var to be True, but it's not
            if not target_value and current_value:
                return False  # Goal requires this var to be False, but it's True
        return True
    
    def _determine_unreachable_reason(
        self,
        initial_state: Dict[StateVar, bool],
        goal_state: Dict[StateVar, bool],
        actions: List[STRIPSAction],
    ) -> str:
        """Determine why the goal state is unreachable from the initial state."""
        # Check if goal requires a fact that's impossible given initial state
        # and available actions
        
        # Find goal facts that are True in goal but False in initial
        # and cannot become True with available actions
        initial_facts = set(
            var for var, val in initial_state.items() if val
        )
        goal_facts_true = set(
            var for var, val in goal_state.items() if val
        )
        initial_facts_false = set(
            var for var, val in initial_state.items() if not val
        )
        
        # Check if any goal fact is in initial_facts_false
        # and no action adds it (or its prerequisites can't be met)
        for var in goal_facts_true:
            if var not in initial_facts:
                # This goal fact needs to be made True
                # Check if any available action adds this fact
                can_achieve = False
                for action in actions:
                    if var in action.effects_add:
                        # Check if action's preconditions can be met
                        if self._preconditions_can_be_met(action.preconditions, 
                                                          initial_state, actions):
                        can_achieve = True
                        break
                
                if not can_achieve:
                    return f"Goal requires {var.value} to be achieved, but no available action can make it True " \
                           f"given the initial state and available actions."
        
        # Check if any prerequisite chain is broken
        for action in actions:
            for prereq in action.preconditions:
                if prereq not in initial_facts:
                    # Check if there's another action that makes this prerequisite True
                    prereq_can_be_achieved = any(
                        other_action.effects_add.intersection({prereq})
                        for other_action in actions if other_action != action
                    )
                    if not prereq_can_be_achieved:
                        return f"Prerequisite {prereq.value} for action {action.action_id} cannot be satisfied, " \
                               f"blocking the plan."
        
        return "Goal is unreachable due to insufficient action sequence; " \
               "some required skills or conditions cannot be achieved with the available actions."
    
    def _preconditions_can_be_met(self, preconditions: Set[StateVar],
                                   initial_state: Dict[StateVar, bool],
                                   actions: List[STRIPSAction]) -> bool:
        """Check if action preconditions can eventually be met."""
        # Simple check: are any preconditions already in initial state,
        # or can any action add them?
        for var in preconditions:
            if var in initial_state and initial_state[var]:
                continue  # Already met
            
            # Check if any action adds this fact
            can_be_added = any(var in action.effects_add for action in actions)
            if not can_be_added:
                return False  # No way to make this precondition True
        
        return True
    
    def _generate_plan_explanation(
        self,
        action_sequence: List[str],
        initial_state: Dict[StateVar, bool],
        goal_state: Dict[StateVar, bool],
    ) -> str:
        """Generate a human-readable explanation of the generated plan."""
        if not action_sequence:
            return "No action sequence generated."
        
        # Map action IDs to readable names
        action_name_map = {
            "complete_dsa": "Complete DSA Basics",
            "polish_resume": "Polish Resume",
            "conduct_mock_interview": "Conduct Mock Interview",
            "become_interview_ready": "Become Interview Ready",
            "learn_html": "Learn HTML Fundamentals",
            "learn_css": "Learn CSS Fundamentals",
            "learn_javascript": "Learn JavaScript Fundamentals",
            "learn_react": "Learn React Fundamentals",
            "learn_database": "Learn Database Fundamentals",
        }
        
        # Build description
        steps = []
        for i, action_id in enumerate(action_sequence):
            action_name = action_name_map.get(action_id, action_id)
            steps.append(f"{i+1}. {action_name}")
        
        explanation = (
            f"Generated plan with {len(action_sequence)} steps: "
            f"{'; '.join(steps)}. "
        )
        
        # Explain what each step achieves
        if goal_state.get(StateVar.INTERVIEW_READY, False):
            explanation += (
                f"This plan achieves the goal of being interview-ready, "
                f"starting from the initial state where DSA is {'already completed' if initial_state.get(StateVar.DSA_COMPLETED, False) else 'not yet completed'}. "
            )
        
        return explanation
    
    def _generate_unreachable_explanation(
        self,
        initial_state: Dict[StateVar, bool],
        goal_state: Dict[StateVar, bool],
        actions: List[STRIPSAction],
        reason: str,
    ) -> str:
        """Generate explanation for why a goal is unreachable."""
        explanation = (
            f"Goal cannot be reached from the initial state. "
        )
        
        # Identify specific missing prerequisites
        initial_facts = set(
            var for var, val in initial_state.items() if val
        )
        
        missing = []
        for var, val in goal_state.items():
            if val and var not in initial_facts:
                # Check if any action can achieve this
                can_be_achieved = any(var in action.effects_add for action in actions)
                if not can_be_achieved:
                    missing.append(var.value)
        
        if missing:
            explanation += (
                f"The following required conditions cannot be achieved: "
                f"{', '.join(missing)}. "
            )
        
        explanation += reason
        
        return explanation


# Convenience function for quick planning
def plan_initial_to_goal(
    initial_state: Dict[StateVar, bool],
    goal_state: Dict[StateVar, bool],
    problem_name: str = "custom",
) -> dict:
    """Quick planning function using predefined problems or custom planning.
    
    Args:
        initial_state: Starting state variables
        goal_state: Target goal state variables
        problem_name: Name of predefined problem, or "custom"
    
    Returns:
        Planning result dictionary
    """
    planner = StateSpacePlanner()
    
    # Try predefined problem first
    if problem_name in PLANNING_PROBLEMS:
        problem = PLANNING_PROBLEMS[problem_name]
        return planner.plan(
            initial_state=initial_state,
            goal_state=goal_state,
            actions=problem.available_actions,
        )
    
    # Custom planning
    # Collect all available actions from the planning domain
    from app.ai_engine.planning.state_planner import (
        DSA_BASICS_ACTION, POLISH_RESUME_ACTION, CONDUCT_MOCK_INTERVIEW_ACTION,
        BECOME_INTERVIEW_READY_ACTION, LEARN_HTML_ACTION, LEARN_CSS_ACTION,
        LEARN_JAVASCRIPT_ACTION, LEARN_REACT_ACTION, LEARN_DATABASE_ACTION
    )
    
    all_actions = [
        DSA_BASICS_ACTION,
        POLISH_RESUME_ACTION,
        CONDUCT_MOCK_INTERVIEW_ACTION,
        BECOME_INTERVIEW_READY_ACTION,
        LEARN_HTML_ACTION,
        LEARN_CSS_ACTION,
        LEARN_JAVASCRIPT_ACTION,
        LEARN_REACT_ACTION,
        LEARN_DATABASE_ACTION,
    ]
    
    return planner.plan(
        initial_state=initial_state,
        goal_state=goal_state,
        actions=all_actions,
    )