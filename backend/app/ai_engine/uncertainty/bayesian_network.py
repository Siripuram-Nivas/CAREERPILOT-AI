"""Module VIII — Reasoning Under Uncertainty (Bayesian network).

One binary mastery variable updated by assessment-performance evidence using
the syllabus CPT (docs/AI_MODULE_MAPPING.md §Module VIII):

    P(good    | high)=0.85  P(good    | low)=0.30
    P(partial | high)=0.10  P(partial | low)=0.50
    P(poor    | high)=0.05  P(poor    | low)=0.20
    P(high)=0.6, P(low)=0.4 (prior)

Posterior via Bayes' rule, normalized over {high, low}. Educational
estimates only — not verified skill measurements.
"""

from typing import Any, Dict

CPT = {
    "good": (0.85, 0.30),
    "partial": (0.10, 0.50),
    "poor": (0.05, 0.20),
}
PRIOR = {"high": 0.6, "low": 0.4}


def bayesian_update(prior_mastery: str = "high", assessment_performance: str = "good") -> Dict[str, Any]:
    """Posterior mastery distribution given assessment evidence."""
    prior_key = str(prior_mastery).strip().lower()
    if prior_key not in PRIOR:
        raise ValueError("prior_mastery must be 'high' or 'low'")
    perf_key = str(assessment_performance).strip().lower()
    if perf_key not in CPT:
        raise ValueError("assessment_performance must be 'good', 'partial', or 'poor'")

    prior_prob = PRIOR[prior_key]
    likelihood_high, likelihood_low = CPT[perf_key]
    evidence_prob = likelihood_high * prior_prob + likelihood_low * (1 - prior_prob)
    if evidence_prob == 0:
        evidence_prob = 1e-10
    posterior_high = (likelihood_high * prior_prob) / evidence_prob
    posterior_low = 1.0 - posterior_high
    estimated = "high" if posterior_high >= posterior_low else "low"
    return {
        "estimated_mastery": estimated,
        "probability_distribution": {"high": round(posterior_high, 4), "low": round(posterior_low, 4)},
        "posterior_probability": round(posterior_high, 4),
        "prior_probability": prior_prob,
        "conditional_probabilities": {
            "P(performance|high)": likelihood_high,
            "P(performance|low)": likelihood_low,
            "P(evidence)": round(evidence_prob, 4),
        },
        "explanation": (
            f"Bayesian update: P(mastery=high|{perf_key}) = {posterior_high:.4f} "
            f"(prior: {prior_prob:.4f}, likelihoods high={likelihood_high}, low={likelihood_low}). "
            "Educational estimate, not a verified skill measurement."
        ),
        "evidence": perf_key,
    }
