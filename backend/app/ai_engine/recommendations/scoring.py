"""Career recommendation scoring and skill-gap analysis (Phase 3).

Transparent, documented algorithms — see docs/CAREER_RECOMMENDATION_DESIGN.md
and docs/SKILL_GAP_ANALYSIS_DESIGN.md for the full specification.

Skill readiness score (per career)::

    ratio(skill)        = min(current_order / required_order, 1)   # confirmed only
    skill_score         = 100 * Σ(weight_s × ratio_s) / Σ(weight_s)

Unknown / unassessed skills contribute 0 to the numerator but stay in the
denominator (their weight is real career demand); they are reported separately
as ``not_assessed`` rather than silently treated as proven-zero proficiency.

Career compatibility score (composite, weights renormalized over the
components that have input)::

    compatibility = Σ(component_weight × component_score) / Σ(component_weight)

Components: skill readiness (0.70), stated career preference (0.15),
textual evidence from projects/certifications/interests/etc. (0.15).
Weights are configurable via :class:`ScoringWeights`.

Skill-gap priority::

    gap_levels     = required_order - current_order           (>= 0)
    gap_ratio      = gap_levels / required_order               (0 if met)
    priority_score = weight × (0.25 + 0.75 × gap_ratio) × (1 + 0.10 × downstream)

where ``downstream`` is the number of other required skills that list this
skill as a prerequisite. Severity is purely from ``gap_levels``
(0 none, 1 low, 2 medium, 3 high).
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

PROFICIENCY_ORDER: Dict[str, int] = {
    "unknown": 0,
    "beginner": 1,
    "intermediate": 2,
    "advanced": 3,
}

CONFIRMED_LEVELS = ("beginner", "intermediate", "advanced")

ALGORITHM_VERSION = "structured-engine-v2"


def normalize_proficiency(value: Any) -> str:
    """Normalize a proficiency value; anything unrecognized becomes 'unknown'."""
    if not isinstance(value, str):
        return "unknown"
    level = value.strip().lower()
    return level if level in PROFICIENCY_ORDER else "unknown"


def proficiency_order(value: Any) -> int:
    return PROFICIENCY_ORDER[normalize_proficiency(value)]


def is_confirmed(value: Any) -> bool:
    return normalize_proficiency(value) in CONFIRMED_LEVELS


def _norm_skill_id(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return "-".join(value.strip().lower().split())


def _norm_text(value: Any) -> str:
    """Lowercase, collapse whitespace to single spaces, strip punctuation edges."""
    if not isinstance(value, str):
        return ""
    cleaned = " ".join(value.strip().lower().split())
    return cleaned.strip(" .,:;\"'")


@dataclass
class SkillRequirement:
    """A career's requirement for one skill."""

    skill_id: str
    weight: float  # importance weight supplied by the career document
    required_proficiency: str  # beginner | intermediate | advanced
    prerequisites: List[str] = field(default_factory=list)
    name: str = ""


@dataclass
class StudentSkill:
    skill_id: str
    proficiency: str  # beginner | intermediate | advanced | unknown
    confirmed: bool


@dataclass
class ScoringWeights:
    """Configurable composite weights (see module docstring)."""

    skill: float = 0.70
    preference: float = 0.15
    evidence: float = 0.15

    def __post_init__(self):
        for value in (self.skill, self.preference, self.evidence):
            if value < 0:
                raise ValueError("Scoring weights must be non-negative")
        if self.skill + self.preference + self.evidence <= 0:
            raise ValueError("At least one scoring weight must be positive")


DEFAULT_WEIGHTS = ScoringWeights()


def requirements_from_career_doc(career_doc: Dict[str, Any]) -> List[SkillRequirement]:
    """Build requirements (with prerequisites/names) from a career document."""
    requirements: List[SkillRequirement] = []
    seen = set()
    for raw in career_doc.get("required_skills", []) or []:
        if not isinstance(raw, dict):
            continue
        skill_id = _norm_skill_id(raw.get("skill_id"))
        if not skill_id or skill_id in seen:
            continue
        seen.add(skill_id)
        weight = raw.get("weight", 1)
        try:
            weight = float(weight)
        except (TypeError, ValueError):
            weight = 1.0
        requirements.append(
            SkillRequirement(
                skill_id=skill_id,
                weight=max(weight, 0.0),
                required_proficiency=normalize_proficiency(
                    raw.get("required_proficiency")
                )
                if normalize_proficiency(raw.get("required_proficiency")) in CONFIRMED_LEVELS
                else "intermediate",
                prerequisites=[
                    _norm_skill_id(p)
                    for p in (raw.get("prerequisites") or [])
                    if _norm_skill_id(p)
                ],
                name=raw.get("name") or "",
            )
        )
    return requirements


def _student_lookup(student_skills: Dict[str, Any]) -> Dict[str, str]:
    lookup: Dict[str, str] = {}
    for raw_id, raw_level in (student_skills or {}).items():
        skill_id = _norm_skill_id(raw_id)
        if skill_id:
            lookup[skill_id] = normalize_proficiency(raw_level)
    return lookup


def calculate_match_score(
    student_skills: Dict[str, Any],
    career_requirements: List[SkillRequirement],
) -> dict:
    """Weighted skill-readiness score (0-100) for one career. See module docs."""
    empty = {
        "score": 0.0,
        "matched_weight": 0.0,
        "total_weight": 0.0,
        "matched_skill_ids": [],
        "missing_skill_ids": [],
        "critical_missing": [],
        "unknown_skills": [],
        "met_skill_ids": [],
        "partial_skill_ids": [],
        "unknown_required_skill_ids": [],
        "skill_details": [],
    }
    if not career_requirements:
        return empty

    lookup = _student_lookup(student_skills)
    total_weight = sum(req.weight for req in career_requirements)
    matched_weight = 0.0
    matched: List[str] = []
    met: List[str] = []
    partial: List[str] = []
    missing: List[str] = []
    unknown_required: List[str] = []
    details: List[Dict[str, Any]] = []

    for req in career_requirements:
        skill_id = _norm_skill_id(req.skill_id)
        required_level = normalize_proficiency(req.required_proficiency)
        required_order = proficiency_order(required_level) or 2
        current = lookup.get(skill_id, "unknown")
        confirmed = is_confirmed(current)

        ratio = 0.0
        if confirmed:
            ratio = min(proficiency_order(current) / required_order, 1.0)
            matched.append(skill_id)
            if proficiency_order(current) >= required_order:
                met.append(skill_id)
            else:
                partial.append(skill_id)
        else:
            missing.append(skill_id)
            if skill_id in lookup:  # present but unassessed
                unknown_required.append(skill_id)

        contribution = req.weight * ratio
        matched_weight += contribution
        details.append(
            {
                "skill_id": skill_id,
                "name": req.name or skill_id,
                "current_proficiency": current,
                "required_proficiency": required_level,
                "confirmed": confirmed,
                "weight": req.weight,
                "ratio": round(ratio, 4),
                "contribution": round(contribution, 4),
            }
        )

    score = round(min(matched_weight / total_weight * 100.0, 100.0), 2) if total_weight else 0.0

    missing_by_weight = sorted(
        ((r.skill_id, r.weight) for r in career_requirements if _norm_skill_id(r.skill_id) in missing),
        key=lambda item: (-item[1], item[0]),
    )

    required_ids = {_norm_skill_id(r.skill_id) for r in career_requirements}
    return {
        "score": score,
        "matched_weight": round(matched_weight, 2),
        "total_weight": round(total_weight, 2),
        "matched_skill_ids": matched,
        "missing_skill_ids": missing,
        "critical_missing": [sid for sid, _ in missing_by_weight[:5]],
        "unknown_skills": [
            sid for sid, lvl in lookup.items() if lvl == "unknown" and sid not in required_ids
        ],
        "met_skill_ids": met,
        "partial_skill_ids": partial,
        "unknown_required_skill_ids": unknown_required,
        "skill_details": details,
    }


def identify_skill_gaps(
    student_skills: Dict[str, Any],
    career_requirements: List[SkillRequirement],
) -> dict:
    """Per-skill gap analysis with weights, prerequisites and priority scores."""
    lookup = _student_lookup(student_skills)
    required_ids = {_norm_skill_id(r.skill_id) for r in career_requirements}

    # downstream[s] = how many other required skills depend on s
    downstream: Dict[str, int] = {}
    for req in career_requirements:
        for prereq in req.prerequisites:
            pid = _norm_skill_id(prereq)
            if pid in required_ids and pid != _norm_skill_id(req.skill_id):
                downstream[pid] = downstream.get(pid, 0) + 1

    def gap_status(skill_id: str) -> str:
        current = lookup.get(skill_id, "unknown")
        if not is_confirmed(current):
            return "not_assessed"
        return "has_skill"

    gap_analysis: List[Dict[str, Any]] = []
    for req in career_requirements:
        skill_id = _norm_skill_id(req.skill_id)
        required_level = normalize_proficiency(req.required_proficiency)
        if required_level not in CONFIRMED_LEVELS:
            required_level = "intermediate"
        required_order = proficiency_order(required_level)
        current = lookup.get(skill_id, "unknown")
        confirmed = is_confirmed(current)
        current_order = proficiency_order(current) if confirmed else 0

        gap_levels = max(required_order - current_order, 0)
        is_met = gap_levels == 0
        gap_ratio = (gap_levels / required_order) if required_order else 0.0
        severity = {0: "none", 1: "low", 2: "medium"}.get(gap_levels, "high")
        down = downstream.get(skill_id, 0)
        priority_score = (
            0.0
            if is_met
            else round(req.weight * (0.25 + 0.75 * gap_ratio) * (1 + 0.10 * down), 2)
        )

        if is_met:
            gap_label = "met"
        elif not confirmed:
            gap_label = "not_assessed"
        else:
            gap_label = f"{current} \u2192 {required_level}"

        prereq_ids = [_norm_skill_id(p) for p in req.prerequisites if _norm_skill_id(p)]
        gap_analysis.append(
            {
                "skill_id": skill_id,
                "name": req.name or skill_id,
                "current_proficiency": current,
                "required_proficiency": required_level,
                "gap": gap_label,
                "gap_levels": gap_levels,
                "severity": severity,
                "priority": severity,
                "priority_score": priority_score,
                "weight": req.weight,
                "downstream_count": down,
                "is_met": is_met,
                "prerequisite_dependencies": prereq_ids,
                "prerequisite_status": {p: gap_status(p) if p in required_ids else ("has_skill" if is_confirmed(lookup.get(p, "unknown")) else "not_assessed") for p in prereq_ids},
                "recommended_learning_task": (
                    None
                    if is_met
                    else f"Build {required_level} proficiency in {req.name or skill_id}"
                ),
            }
        )

    unmet = [g for g in gap_analysis if not g["is_met"]]
    unmet_sorted = sorted(unmet, key=lambda g: (-g["priority_score"], g["skill_id"]))
    weighted_gap = round(sum(g["weight"] * (g["gap_levels"] / max(proficiency_order(g["required_proficiency"]), 1)) for g in unmet), 2)

    return {
        "gap_analysis": gap_analysis,
        "summary": {
            "total_required_skills": len(career_requirements),
            "skills_met": sum(1 for g in gap_analysis if g["is_met"]),
            "skills_gap": len(unmet),
            "skills_unknown": sum(1 for g in gap_analysis if g["gap"] == "not_assessed"),
            "priority_gaps": [g["skill_id"] for g in unmet_sorted],
            "weighted_gap": weighted_gap,
        },
    }


# ---------------------------------------------------------------------------
# Composite career compatibility
# ---------------------------------------------------------------------------

def _preference_match(profile: Dict[str, Any], career_doc: Dict[str, Any]) -> Optional[bool]:
    """None when the student stated no preference; else True/False match."""
    prefs: List[str] = []
    target = profile.get("target_career")
    if isinstance(target, str) and target.strip():
        prefs.append(target)
    for item in profile.get("career_preferences", []) or []:
        if isinstance(item, str) and item.strip():
            prefs.append(item)
    if not prefs:
        return None
    career_id = _norm_skill_id(career_doc.get("career_id", ""))
    title = _norm_text(career_doc.get("title") or career_doc.get("name") or "")
    title_slug = "-".join(title.split())
    for pref in prefs:
        key = _norm_text(pref)
        slug = "-".join(key.split())
        if key in {career_id, title} or slug == career_id or slug == title_slug:
            return True
    return False


# Phase 4: explicit, documented alias map (normalized alias -> skill_id).
# Only aliases of seeded skills are listed; no fuzzy matching is attempted,
# so unrelated technologies can never be equated.
SKILL_ALIASES: Dict[str, str] = {
    "js": "javascript",
    "ecmascript": "javascript",
    "reactjs": "react",
    "react.js": "react",
    "nodejs": "nodejs",
    "node": "nodejs",
    "node-js": "nodejs",
    "mongo": "mongodb",
    "py": "python",
    "html5": "html",
    "css3": "css",
    "rest": "rest-api",
    "restful-api": "rest-api",
}


def _evidence_variants(raw: str) -> Dict[str, str]:
    """Map normalized variant -> rule description for one evidence entry."""
    text = _norm_text(raw)
    slug = "-".join(text.split())
    dotless = slug.replace(".", "")
    variants: Dict[str, str] = {text: "exact", slug: "exact", dotless: "exact"}
    for key in (text, slug, dotless):
        target = SKILL_ALIASES.get(key)
        if target:
            variants[target] = f"alias:{key}->{target}"
    return variants


def _evidence_entries(profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Traceable evidence: [{entry: original, variants: {normalized: rule}}]."""
    entries: List[Dict[str, Any]] = []

    def add(value: Any):
        if isinstance(value, str) and _norm_text(value):
            entries.append({"entry": value.strip(), "variants": _evidence_variants(value)})

    for field in ("programming_languages", "technical_skills", "certifications", "interests", "completed_courses"):
        for item in profile.get(field, []) or []:
            add(item)
    for project in profile.get("projects", []) or []:
        if isinstance(project, str):
            add(project)
        elif isinstance(project, dict):
            add(project.get("title"))
            for tech in project.get("technologies", []) or []:
                add(tech)
    return entries


def calculate_career_compatibility(
    profile: Dict[str, Any],
    career_doc: Dict[str, Any],
    skills_by_id: Optional[Dict[str, Dict[str, Any]]] = None,
    weights: Optional[ScoringWeights] = None,
) -> Dict[str, Any]:
    """Composite compatibility for one career. See module docstring."""
    weights = weights or DEFAULT_WEIGHTS
    requirements = requirements_from_career_doc(career_doc)
    student_skills = profile.get("skill_proficiency", {}) or {}
    skill_result = calculate_match_score(student_skills, requirements)
    skill_score = float(skill_result["score"])

    components: Dict[str, Dict[str, Any]] = {
        "skill": {"score": skill_score, "weight": weights.skill, "available": True}
    }

    pref_match = _preference_match(profile, career_doc)
    if pref_match is not None:
        components["preference"] = {
            "score": 100.0 if pref_match else 0.0,
            "weight": weights.preference,
            "available": True,
            "matched": pref_match,
        }

    evidence_entries = _evidence_entries(profile)
    if evidence_entries and requirements:
        matched_evidence: List[str] = []
        matched_details: List[Dict[str, Any]] = []
        for req in requirements:
            skill_targets = {_norm_skill_id(req.skill_id), _norm_text(req.name)}
            skill_doc = (skills_by_id or {}).get(req.skill_id) or {}
            if skill_doc.get("name"):
                skill_targets.add(_norm_text(skill_doc["name"]))
                skill_targets.add(_norm_skill_id(skill_doc["name"]))
            for entry in evidence_entries:
                hit_variant = next(
                    (v for v in entry["variants"] if v in skill_targets or entry["variants"][v].endswith(f"->{req.skill_id}")),
                    None,
                )
                if hit_variant is not None:
                    rule = entry["variants"][hit_variant]
                    matched_evidence.append(req.skill_id)
                    matched_details.append(
                        {
                            "evidence_entry": entry["entry"],
                            "normalized_skill": req.skill_id,
                            "matching_rule": rule,
                            "exactness": "alias" if rule.startswith("alias:") else "exact",
                        }
                    )
                    break
        components["evidence"] = {
            "score": round(100.0 * len(matched_evidence) / len(requirements), 2),
            "weight": weights.evidence,
            "available": True,
            "matched_skill_ids": matched_evidence,
            "matched_details": matched_details,
        }

    total_weight = sum(c["weight"] for c in components.values())
    if total_weight <= 0:  # degenerate config: skill-only fallback
        components = {"skill": components["skill"]}
        total_weight = components["skill"]["weight"] or 1.0

    compatibility = round(
        sum(c["score"] * c["weight"] for c in components.values()) / total_weight, 2
    )
    breakdown = {
        name: {
            "score": c["score"],
            "weight_used": round(c["weight"] / total_weight, 4),
            **({k: c[k] for k in ("matched", "matched_skill_ids", "matched_details") if k in c}),
        }
        for name, c in components.items()
    }

    career_id = career_doc.get("career_id", "")
    title = career_doc.get("title") or career_doc.get("name") or career_id
    gap_result = identify_skill_gaps(student_skills, requirements)
    summary = gap_result["summary"]

    factors: List[str] = [
        f"Skill readiness {skill_score}%: {len(skill_result['met_skill_ids'])} of "
        f"{len(requirements)} required skills met, {len(skill_result['partial_skill_ids'])} partially met."
    ]
    if pref_match is True:
        factors.append("Matches your stated career preference.")
    elif pref_match is False:
        factors.append("Not among your stated career preferences.")
    if "evidence" in components:
        ev = components["evidence"]
        factors.append(
            f"Project/certification evidence covers {len(ev['matched_skill_ids'])} required skill(s)."
        )
    if summary["priority_gaps"]:
        factors.append(f"Top priority gaps: {', '.join(summary['priority_gaps'][:3])}.")

    return {
        "career_id": career_id,
        "career_title": title,
        "compatibility_score": compatibility,
        "match_score": compatibility,
        "skill_score": skill_score,
        "score_breakdown": breakdown,
        "weights": {"skill": weights.skill, "preference": weights.preference, "evidence": weights.evidence},
        "matched_skills": skill_result["matched_skill_ids"],
        "met_skills": skill_result["met_skill_ids"],
        "partial_skills": skill_result["partial_skill_ids"],
        "missing_skills": skill_result["missing_skill_ids"],
        "top_priority_gaps": summary["priority_gaps"][:5],
        "gap_summary": summary,
        "explanation": " ".join(factors),
        "explanation_factors": factors,
        "is_demonstration_data": bool(career_doc.get("is_demonstration_data", False)),
    }


def rank_careers(
    profile: Dict[str, Any],
    career_docs: List[Dict[str, Any]],
    skills_by_id: Optional[Dict[str, Dict[str, Any]]] = None,
    weights: Optional[ScoringWeights] = None,
) -> List[Dict[str, Any]]:
    """Rank careers by compatibility (ties: higher skill score, then career_id)."""
    ranked = [
        calculate_career_compatibility(profile, doc, skills_by_id=skills_by_id, weights=weights)
        for doc in career_docs
        if requirements_from_career_doc(doc)
    ]
    ranked.sort(key=lambda r: (-r["compatibility_score"], -r["skill_score"], r["career_id"]))
    return ranked
