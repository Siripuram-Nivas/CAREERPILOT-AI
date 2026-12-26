"""Module V — Inferences: Rule-Based Inference Engine.

Implements a rule-based inference engine with forward chaining as specified in
the Fundamentals of Artificial Intelligence syllabus.

Educational rules example:
- If a student knows HTML, CSS, and JavaScript, suggest evaluating readiness for React fundamentals.
- If a student knows Python, SQL, and statistics, suggest exploring Data Analyst opportunities.
- If required prerequisites are incomplete, identify the missing prerequisite before advancing.

Syllabus topics covered:
- Forward chaining
- Facts, Activated rules, Inferred conclusions, Explanation
- Rule-based reasoning over student competencies
"""

from typing import Dict, Any, List, Optional, Set, Tuple
from dataclasses import dataclass, field


@dataclass
class InferenceRule:
    """Represents a rule in the inference engine."""
    rule_id: str
    name: str
    premises: List[str]  # Fact IDs or propositions that must be true
    conclusion: str  # Fact that is inferred
    description: str = ""
    priority: int = 0


@dataclass
class InferenceResult:
    """Result from running the inference engine."""
    conclusions: List[str] = field(default_factory=list)
    activated_rules: List[str] = field(default_factory=list)
    all_facts: List[str] = field(default_factory=list)
    explanation: str = ""
    rule_details: Dict[str, Any] = field(default_factory=dict)


class InferenceEngine:
    """Rule-based inference engine with forward chaining.
    
    The engine starts with a set of known facts and repeatedly activates
    rules whose premises are satisfied, inferring new conclusions.
    This process continues until no more rules can be activated.
    """
    
    def __init__(self, rule_set: str = "career_guidance"):
        """Initialize the inference engine with a rule set.
        
        Args:
            rule_set: Name of the rule set to load (e.g., "career_guidance")
        """
        self.rule_set = rule_set
        self.rules: Dict[str, InferenceRule] = {}
        self.facts: Set[str] = set()
        self._activated: Set[str] = set()
        self._load_rules()
    
    def _load_rules(self) -> None:
        """Load rules based on the rule set."""
        if self.rule_set == "career_guidance":
            self._load_career_guidance_rules()
        # Additional rule sets can be loaded here
    
    def _load_career_guidance_rules(self) -> None:
        """Load career guidance rules for educational demonstration."""
        
        # Rule 1: If student knows HTML, CSS, and JavaScript,
        # suggest evaluating readiness for React fundamentals
        rule1 = InferenceRule(
            rule_id="rule_html_css_js_to_react",
            name="HTML/CSS/JavaScript → React Readiness",
            premises=["student_knows_html", "student_knows_css", "student_knows_javascript"],
            conclusion="suggest_react_readiness",
            description="Student has foundational web technologies; "
                        "can now evaluate React fundamentals",
            priority=1,
        )
        
        # Rule 2: If student knows Python, SQL, and statistics,
        # suggest exploring Data Analyst opportunities
        rule2 = InferenceRule(
            rule_id="rule_python_sql_stats_to_data_analyst",
            name="Python/SQL/Statistics → Data Analyst",
            premises=["student_knows_python", "student_knows_sql", "student_knows_statistics"],
            conclusion="suggest_data_analyst",
            description="Student has data analysis foundations; "
                        "Data Analyst career path is worth exploring",
            priority=2,
        )
        
        # Rule 3: If required prerequisites are incomplete,
        # identify the missing prerequisite before advancing
        rule3 = InferenceRule(
            rule_id="rule_prerequisites_incomplete",
            name="Incomplete Prerequisites → Identify Gaps",
            premises=["prerequisite_not_met"],
            conclusion="identify_missing_prerequisite",
            description="Cannot advance without meeting prerequisites; "
                        "review missing requirements first",
            priority=3,
        )
        
        # Rule 4: If student knows Java and object-oriented programming,
        # suggest exploring backend development or Android development
        rule4 = InferenceRule(
            rule_id="rule_java_to_backend",
            name="Java + OOP → Backend/Android",
            premises=["student_knows_java", "student_knows_oop"],
            conclusion="suggest_backend_or_android",
            description="Java OOP skills apply to backend services or Android apps",
            priority=1,
        )
        
        # Rule 5: If student has completed DSA basics,
        # suggest algorithms and data structures
        rule5 = InferenceRule(
            rule_id="rule_dsa_completed_to_algorithms",
            name="DSA Completed → Algorithms & DS",
            premises=["dsa_completed"],
            conclusion="suggest_algorithms",
            description "After DSA, natural next step is algorithms and data structures",
            priority=2,
        )
        
        # Register all rules
        for rule in [rule1, rule2, rule3, rule4, rule5]:
            self.rules[rule.rule_id] = rule
    
    def reset(self) -> None:
        """Reset the engine state (facts, activated rules)."""
        self.facts = set()
        self._activated = set()
    
    def add_fact(self, fact: str) -> None:
        """Add a fact to the knowledge base."""
        self.facts.add(fact)
    
    def remove_fact(self, fact: str) -> None:
        """Remove a fact from the knowledge base."""
        self.facts.discard(fact)
    
    def run(self, initial_facts: List[str] = None, rule_set: str = None) -> InferenceResult:
        """Execute forward chaining inference.
        
        Args:
            initial_facts: Additional facts to start with (added temporarily)
            rule_set: Optional rule set override
        
        Returns:
            InferenceResult with conclusions, activated rules, and explanation
        """
        # Reset state
        self.reset()
        
        # Add initial facts if provided
        if initial_facts:
            for fact in initial_facts:
                self.add_fact(fact)
        
        # Track current facts (mutable during forward chaining)
        current_facts = set(self.facts)
        
        # Track which rules have been activated this run
        newly_activated = set()
        
        # Forward chaining loop
        max_iterations = len(self.rules) + 1  # Prevent infinite loops
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            newly_activated = set()
            
            # Check each rule
            for rule_id, rule in self.rules.items():
                # Skip if already activated in this run
                if rule_id in self._activated:
                    continue
                
                # Check if all premises are satisfied
                premises_satisfied = all(
                    premise in current_facts for premise in rule.premises
                )
                
                if premises_satisfied:
                    # Activate the rule
                    newly_activated.add(rule_id)
                    self._activated.add(rule_id)
                    
                    # Infer the conclusion (add as new fact)
                    if rule.conclusion not in current_facts:
                        current_facts.add(rule.conclusion)
            
            # If no new rules were activated, we're done
            if not newly_activated:
                break
        
        # Update facts to reflect the final state
        self.facts = current_facts
        
        # Build results
        activated_rule_ids = [rid for rid in self._activated if rid in self.rules]
        conclusions = [self.rules[rid].conclusion for rid in activated_rule_ids if self.rules[rid].conclusion]
        
        # Generate explanation
        explanation = self._generate_explanation(activated_rule_ids, current_facts)
        
        # Build rule details for traceability
        rule_details = {}
        for rid in activated_rule_ids:
            if rid in self.rules:
                rule_details[rid] = {
                    "name": self.rules[rid].name,
                    "premises": self.rules[rid].premises,
                    "conclusion": self.rules[rid].conclusion,
                    "description": self.rules[rid].description,
                }
        
        return InferenceResult(
            conclusions=conclusions,
            activated_rules=activated_rule_ids,
            all_facts=sorted(current_facts),
            explanation=explanation,
            rule_details=rule_details,
        )
    
    def _generate_explanation(self, activated_rules: List[str], current_facts: Set[str]) -> str:
        """Generate a human-readable explanation of the inference process."""
        parts = []
        
        if not activated_rules:
            parts.append("No rules were activated with the provided facts.")
            return " ".join(parts)
        
        # Describe each activated rule
        for rid in activated_rules:
            if rid in self.rules:
                rule = self.rules[rid]
                # Check which premises were satisfied from current facts
                satisfied_premises = [p for p in rule.premises if p in current_facts]
                
                if satisfied_premises:
                    premise_list = ", ".join(satisfied_premises)
                    parts.append(
                        f"Rule '{rule.name}': Since {premise_list}, "
                        f"inferred: {rule.conclusion}."
                    )
        
        if not parts:
            parts.append("Rules were checked but none had all premises satisfied.")
        
        # Summarize the overall inference
        unique_conclusions = set()
        for rid in activated_rules:
            if rid in self.rules:
                unique_conclusions.add(self.rules[rid].conclusion)
        
        if unique_conclusions:
            conclusions_str = ", ".join(sorted(unique_conclusions))
            parts.append(
                f"Overall inference concluded: {conclusions_str}."
            )
        
        return " ".join(parts)


# Convenience function for quick inference execution
def run_inference(
    facts: List[str],
    rule_set: str = "career_guidance",
) -> InferenceResult:
    """Quickly run inference with given facts and rule set.
    
    Args:
        facts: Initial facts to start with
        rule_set: Rule set to use
    
    Returns:
        InferenceResult with conclusions and explanation
    """
    engine = InferenceEngine(rule_set=rule_set)
    return engine.run(initial_facts=facts)