"""Module VIII — Reasoning Under Uncertainty: Bayesian Network.

Implements Bayesian reasoning for estimating student's mastery of a skill
based on assessment evidence.

Syllabus topics covered:
- Bayesian Network with appropriate variables and Conditional Probability Tables (CPTs)
- Mathematically valid probability calculations
- Assessment evidence to estimate student's mastery of a skill
- How new assessment evidence updates the estimated mastery
- Prior Skill Mastery → Assessment Performance → Estimated Skill Mastery
"""

from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
import logging
import math

logger = logging.getLogger(__name__)


@dataclass
class BayesianVariable:
    """Variable in a Bayesian Network with its domain and CPT."""
    name: str
    domain: List[Any]  # Possible values
    cpt: Dict[str, float]  # Conditional Probability Table


@dataclass
class BayesianNetwork:
    """Bayesian Network structure with variables and edges."""
    name: str
    variables: Dict[str, BayesianVariable]
    edges: Dict[str, List[str]] = field(default_factory=dict)
    # edges[parent] = list of child nodes


class SimpleBayesianNetwork:
    """A simple Bayesian Network for educational demonstration.
    
    Structure:
                    +----------------------+
                    |  Prior Skill Mastery |
                    +----------+-----------+
                               |
                               v
                    +----------+-----------+
                    |  Assessment Performance|
                    +----------+-----------+
                               |
                               v
                    +----------+-----------+
                    |Estimated Skill Mastery |
                    +----------------------+
    
    Variables:
    - Prior Skill Mastery (binary: high, low)
    - Assessment Performance (ternary: good, partial, poor)
    - Estimated Skill Mastery (binary: high, low, inferred from evidence)
    """
    
    def __init__(self):
        """Initialize the simple Bayesian network for career skill assessment."""
        self.name = "Skill Mastery Bayesian Network"
        
        # Define variables
        # Prior: Initial belief about student's skill mastery before assessment
        self.prior_mastery = BayesianVariable(
            name="prior_skill_mastery",
            domain=["high", "low"],
            cpt={
                # Prior probability (before any assessment)
                "high": 0.6,  # 60% prior probability mastery is high
                "low": 0.4,   # 40% prior probability mastery is low
            }
        )
        
        # Assessment: Performance on a skill assessment
        self.assessment_performance = BayesianVariable(
            name="assessment_performance",
            domain=["good", "partial", "poor"],
            # CPT: P(performance | mastery)
            # These are educational CPTs, not real-world measurements
            cpt={
                # P(performance=good | mastery=high) = 0.85
                # P(performance=good | mastery=low) = 0.30
                "good": {
                    "prior_skill_mastery=high": 0.85,
                    "prior_skill_mastery=low": 0.30,
                },
                # P(performance=partial | mastery=high) = 0.10
                # P(performance=partial | mastery=low) = 0.50
                "partial": {
                    "prior_skill_mastery=high": 0.10,
                    "prior_skill_mastery=low": 0.50,
                },
                # P(performance=poor | mastery=high) = 0.05
                # P(performance=poor | mastery=low) = 0.20
                "poor": {
                    "prior_skill_mastery=high": 0.05,
                    "prior_skill_mastery=low": 0.20,
                },
            }
        )
        
        # Estimated: Updated belief after seeing assessment evidence
        self.estimated_mastery = BayesianVariable(
            name="estimated_skill_mastery",
            domain=["high", "low"],
            # Will be computed via Bayes' theorem when evidence is provided
            cpt={}
        )
        
        # Set up network structure (conditional dependencies)
        self.edges = {
            "prior_skill_mastery": ["assessment_performance"],
            "assessment_performance": ["estimated_skill_mastery"],
        }
    
    def update_mastery(self, prior_mastery: str = "high", 
                       assessment_performance: str = "good") -> dict:
        """Update skill mastery probability using Bayes' theorem.
        
        Given a prior probability of mastery and an assessment result,
        calculate the posterior probability of mastery.
        
        Uses Bayes' theorem:
            P(mastery=high | performance=good) =
                P(performance=good | mastery=high) * P(mastery=high)
                / P(performance=good)
        
        where:
            P(performance=good) =
                P(performance=good | mastery=high) * P(mastery=high)
                + P(performance=good | mastery=low) * P(mastery=low)
        
        Args:
            prior_mastery: "high" or "low" - the prior probability state
            assessment_performance: "good", "partial", or "poor" - the assessment result
        
        Returns:
            Dictionary with:
                - "estimated_mastery": "high" or "low" (MAP estimate)
                - "probability_distribution": {"high": p, "low": 1-p}
                - "posterior_probability": P(mastery=high | evidence)
                - "prior_probability": P(mastery=high) [before evidence]
                - "explanation": Human-readable explanation of the calculation
                - "evidence": The assessment performance observed
        """
        # Get prior probability
        prior_prob = 0.6 if prior_mastery == "high" else 0.4
        prior_prob_low = 1.0 - prior_prob
        
        # Get likelihoods from CPT
        # P(performance | mastery)
        likelihoods = self.assessment_performance.cpt.get(
            assessment_performance, {}
        )
        
        likelihood_given_high = likelihoods.get("prior_skill_mastery=high", 0.5)
        likelihood_given_low = likelihoods.get("prior_skill_mastery=low", 0.5)
        
        # Calculate P(evidence) using law of total probability
        evidence_prob = (
            likelihood_given_high * prior_prob
            + likelihood_given_low * prior_prob_low
        )
        
        # Avoid division by zero
        if evidence_prob == 0:
            evidence_prob = 1e-10
        
        # Calculate posterior P(mastery=high | evidence) via Bayes' theorem
        posterior_high = (likelihood_given_high * prior_prob) / evidence_prob
        posterior_low = 1.0 - posterior_high
        
        # MAP estimate: the most probable mastery state
        estimated_mastery = "high" if posterior_high >= posterior_low else "low"
        
        # Build explanation
        explanation = self._build_explanation(
            prior_mastery, assessment_performance, posterior_high, 
            posterior_low, evidence_prob
        )
        
        return {
            "estimated_mastery": estimated_mastery,
            "probability_distribution": {
                "high": round(posterior_high, 4),
                "low": round(posterior_low, 4),
            },
            "posterior_probability": round(posterior_high, 4),
            "prior_probability": round(prior_prob, 4),
            "evidence": assessment_performance,
            "explanation": explanation,
            "calculation_details": {
                "prior": f"P(mastery=high) = {prior_prob:.4f}",
                "likelihood": f"P({assessment_performance}|mastery=high) = {likelihood_given_high:.4f}",
                "evidence_prob": f"P({assessment_performance}) = {evidence_prob:.4f}",
                "bayes_step": f"P(mastery=high|{assessment_performance}) = "
                            f"({likelihood_given_high:.4f} × {prior_prob:.4f}) / {evidence_prob:.4f} "
                            f"= {posterior_high:.4f}",
            }
        }
    
    def update_with_evidence(self, evidence: Dict[str, Any]) -> dict:
        """Update mastery estimates with new assessment evidence.
        
        More general update method that can handle multiple evidence sources.
        
        Args:
            evidence: Dictionary with assessment information:
                - "prior_mastery": "high" or "low"
                - "assessment_performance": "good", "partial", or "poor"
                - "evidence_weight": Optional weight for this evidence (1.0 default)
        
        Returns:
            Updated mastery estimate
        """
        prior = evidence.get("prior_mastery", "high")
        performance = evidence.get("assessment_performance", "good")
        
        result = self.update_mastery(prior_mastery=prior, 
                                     assessment_performance=performance)
        
        # Could incorporate multiple pieces of evidence here
        # using Bayesian updating sequentially
        
        return result
    
    def _build_explanation(self, prior_mastery: str, assessment_performance: str,
                          posterior_high: float, posterior_low: float,
                          evidence_prob: float) -> str:
        """Build a human-readable explanation of the Bayesian update."""
        prior_label = "high" if prior_mastery == "high" else "low"
        
        # Calculate how much the evidence shifted the probability
        # (simplified: just show the before/after)
        shift = posterior_high - 0.6  # Compare to default prior of 0.6
        
        parts = [
            f"Bayesian Network Update:",
            f"",
            f"1. Prior Probability: P(mastery=high) = {self._prior_to_label(prior_mastery)} "
            f"= {0.6 if prior_mastery == 'high' else 0.4:.4f}",
            f"",
            f"2. Assessment Evidence: Performance = {assessment_performance}",
            f"",
            f"3. Likelihood: P({assessment_performance}|mastery=high) = ",
            f"    Based on educational CPT: {self._get_likelihood_label(assessment_performance)}",
            f"",
            f"4. Total Evidence: P({assessment_performance}) = {evidence_prob:.4f}",
            f"       = P({assessment_performance}|mastery=high) × P(mastery=high) ",
            f"         + P({assessment_performance}|mastery=low) × P(mastery=low)",
            f"",
            f"5. Posterior Probability: P(mastery=high|{assessment_performance}) = ",
            f"   ({self._get_likelihood_label(assessment_performance)} × {self._prior_to_label(prior_mastery)}) ",
            f"   / {evidence_prob:.4f} = {posterior_high:.4f}",
            f"",
            f"6. Conclusion: P(mastery=high|evidence) = {posterior_high:.4f} ",
            f"   (vs. prior of {self._prior_to_label(prior_mastery)} = {0.6 if prior_mastery == 'high' else 0.4:.4f})",
            f"",
            f"   The assessment {'increased' if shift > 0 else 'decreased' if shift < 0 else 'did not significantly change'} "
            f"our estimate of skill mastery.",
            f"   MAP estimate: mastery is {'high' if posterior_high >= posterior_low else 'low'}",
        ]
        
        return "\n".join(parts)
    
    def _prior_to_label(self, prior_mastery: str) -> str:
        """Convert prior_mastery string to human-readable label."""
        return "high" if prior_mastery == "high" else "low"
    
    def _get_likelihood_label(self, assessment_performance: str) -> str:
        """Get a human-readable label for the likelihood."""
        labels = {
            "good": "P(good|mastery=high) = 0.85",
            "partial": "P(partial|mastery=high) = 0.10",
            "poor": "P(poor|mastery=high) = 0.05",
        }
        return labels.get(assessment_performance, "0.5")


# Convenience function for quick Bayesian update
def bayesian_update(prior_mastery: str = "high", 
                    assessment_performance: str = "good") -> dict:
    """Quick Bayesian network update for educational demonstration.
    
    Args:
        prior_mastery: "high" or "low" - prior probability of skill mastery
        assessment_performance: "good", "partial", or "poor" - assessment result
    
    Returns:
        Dictionary with Bayesian update results including:
            - estimated_mastery: "high" or "low" (MAP)
            - probability_distribution: {"high": p, "low": 1-p}
            - posterior_probability: P(mastery=high | evidence)
            - prior_probability: P(mastery=high) before evidence
            - explanation: Human-readable calculation steps
            - evidence: The assessment performance observed
    
    Example:
        >>> bayesian_update("high", "good")
        {
            "estimated_mastery": "high",
            "probability_distribution": {"high": 0.81, "low": 0.19},
            "posterior_probability": 0.81,
            "prior_probability": 0.6,
            "explanation": "...",
            "evidence": "good"
        }
    """
    network = SimpleBayesianNetwork()
    return network.update_mastery(
        prior_mastery=prior_mastery,
        assessment_performance=assessment_performance,
    )