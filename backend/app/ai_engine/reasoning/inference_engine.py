"""Module V — Inference Engine.

Rule-based inference engine with forward chaining as specified in the
Fundamentals of Artificial Intelligence syllabus.

Educational rules:
- If a student knows HTML, CSS, and JavaScript, suggest evaluating readiness for React fundamentals.
- If a student knows Python, SQL, and statistics, suggest exploring Data Analyst opportunities.
- If required prerequisites are incomplete, identify the missing prerequisite before advancing.
"""

from typing import Dict, Any, List, Optional


class InferenceEngine:
    """Rule-based inference engine with forward chaining.
    
    The engine starts with known facts and repeatedly activates rules whose
    premises are satisfied, inferring new conclusions. This process continues
    until no more rules can be activated.
    """
    
    def __init__(self, rule_set: str = "career_guidance"):
        """Initialize the inference engine with a rule set."""
        self.rule_set = rule_set
        self.rules: Dict[str, Any] = {}
        self.facts: set = set()
        self._activated: set = set()
        self._load_rules()
    
    def _load_rules(self) -> None:
        """Load rules based on the rule set."""
        if self.rule_set == "career_guidance":
            # Rule 1: HTML + CSS + JavaScript → React readiness
            self.rules["rule1"] = {
                "premises": ["student_knows_html", "student_knows_css", "student_knows_javascript"],
                "conclusion": "suggest_react_readiness",
                "description": "Student has foundational web technologies; can evaluate React fundamentals"
            }
            # Rule 2: Python + SQL + statistics → Data Analyst
            self.rules["rule2"] = {
                "premises": ["student_knows_python", "student_knows_sql", "student_knows_statistics"],
                "conclusion": "suggest_data_analyst",
                "description": "Student has data analysis foundations; Data Analyst career is worth exploring"
            }
            # Rule 3: Incomplete prerequisites → identify gaps
            self.rules["rule3"] = {
                "premises": ["prerequisite_not_met"],
                "conclusion": "identify_missing_prerequisite",
                "description": "Cannot advance without meeting prerequisites; review missing requirements first"
            }
    
    def reset(self) -> None:
        """Reset the engine state."""
        self.facts = set()
        self._activated = set()
    
    def add_fact(self, fact: str) -> None:
        """Add a fact to the knowledge base."""
        self.facts.add(fact)
    
    def run(self, initial_facts: List[str] = None, rule_set: str = None) -> dict:
        """Execute forward chaining inference."""
        self.reset()
        
        if initial_facts:
            for fact in initial_facts:
                self.add_fact(fact)
        
        current_facts = set(self.facts)
        newly_activated = set()
        max_iterations = len(self.rules) + 1
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            newly_activated = set()
            
            for rule_id, rule in self.rules.items():
                if rule_id in self._activated:
                    continue
                
                premises_satisfied = all(premise in current_facts for premise in rule["premises"])
                
                if premises_satisfied:
                    newly_activated.add(rule_id)
                    self._activated.add(rule_id)
                    conclusion = rule["conclusion"]
                    if conclusion not in current_facts:
                        current_facts.add(conclusion)
            
            if not newly_activated:
                break
        
        self.facts = current_facts
        
        activated_rule_ids = [rid for rid in self._activated if rid in self.rules]
        conclusions = [self.rules[rid]["conclusion"] for rid in activated_rule_ids if "conclusion" in self.rules[rid]]
        
        explanation = self._generate_explanation(activated_rule_ids, current_facts)
        
        rule_details = {}
        for rid in activated_rule_ids:
            if rid in self.rules:
                rule_details[rid] = self.rules[rid]
        
        return {
            "conclusions": conclusions,
            "activated_rules": activated_rule_ids,
            "all_facts": sorted(current_facts),
            "explanation": explanation,
            "rule_details": rule_details,
        }
    
    def _generate_explanation(self, activated_rules: List[str], current_facts: set) -> str:
        """Generate human-readable explanation."""
        parts = []
        if not activated_rules:
            parts.append("No rules were activated with the provided facts.")
            return " ".join(parts)
        
        for rid in activated_rules:
            if rid in self.rules:
                rule = self.rules[rid]
                satisfied = [p for p in rule["premises"] if p in current_facts]
                if satisfied:
                    parts.append(f"Rule '{rid}': Since {', '.join(satisfied)}, inferred: {rule['conclusion']}.")
        
        unique_conclusions = set()
        for rid in activated_rules:
            if rid in self.rules:
                unique_conclusions.add(self.rules[rid]["conclusion"])
        
        if unique_conclusions:
            parts.append(f"Overall inference: {', '.join(sorted(unique_conclusions))}.")
        
        return " ".join(parts)

inference_engine = InferenceEngine
