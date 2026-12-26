"""Assessment scoring service (Phase 3) — pure logic, no DB access.

Questions come from the server-side bank; clients never see correct answers
before submission. Scoring, the indicative proficiency suggestion, and
next-step recommendations are computed here.
"""

import random
from typing import Any, Dict, List, Optional, Sequence

from app.ai_engine.assessments.question_bank import (
    known_skills,
    public_questions,
    questions_for_skill,
)
from app.ai_engine.recommendations.scoring import (
    CONFIRMED_LEVELS,
    normalize_proficiency,
    proficiency_order,
)

PASS_THRESHOLD = 0.6


def _norm(skill_id: Any) -> str:
    return "-".join(str(skill_id or "").strip().lower().split())


def has_assessment(skill_id: str) -> bool:
    return _norm(skill_id) in known_skills()


def public_questions_for_skill(skill_id: str) -> List[Dict[str, Any]]:
    return public_questions(_norm(skill_id))


def suggested_proficiency(ratio: float) -> Optional[str]:
    """Conservative indicative level from a 3-question quiz.

    The bank deliberately never suggests 'advanced' from three items; an
    opt-in profile update only ever raises proficiency (see score_submission).
    """
    if ratio >= 0.8:
        return "intermediate"
    if ratio >= 0.5:
        return "beginner"
    return None


def score_submission(
    skill_id: str,
    answers: List[Dict[str, Any]],
    current_proficiency: Optional[str] = None,
    update_profile: bool = False,
) -> Dict[str, Any]:
    """Score a complete submission. Raises ValueError on invalid payloads."""
    skill = _norm(skill_id)
    bank = questions_for_skill(skill)
    if not bank:
        raise LookupError(f"No assessment available for skill '{skill}'")
    if not isinstance(answers, list) or not answers:
        raise ValueError("answers must be a non-empty list")

    by_id = {q["question_id"]: q for q in bank}
    seen: set = set()
    results: List[Dict[str, Any]] = []
    correct_count = 0
    for answer in answers:
        if not isinstance(answer, dict):
            raise ValueError("Each answer must be an object with question_id and selected_index")
        qid = answer.get("question_id")
        selected = answer.get("selected_index")
        if qid not in by_id:
            raise ValueError(f"Unknown question_id '{qid}' for skill '{skill}'")
        if qid in seen:
            raise ValueError(f"Duplicate answer for question '{qid}'")
        seen.add(qid)
        if not isinstance(selected, int) or isinstance(selected, bool):
            raise ValueError("selected_index must be an integer option index")
        question = by_id[qid]
        if selected < 0 or selected >= len(question["options"]):
            raise ValueError(f"selected_index out of range for question '{qid}'")
        is_correct = selected == question["correct_index"]
        correct_count += int(is_correct)
        results.append(
            {
                "question_id": qid,
                "selected_index": selected,
                "correct_index": question["correct_index"],
                "is_correct": is_correct,
                "explanation": question["explanation"],
            }
        )

    missing = [qid for qid in by_id if qid not in seen]
    if missing:
        raise ValueError(f"Incomplete submission; unanswered question(s): {', '.join(sorted(missing))}")

    total = len(bank)
    ratio = correct_count / total
    passed = ratio >= PASS_THRESHOLD
    suggestion = suggested_proficiency(ratio)

    current = normalize_proficiency(current_proficiency) if current_proficiency else "unknown"
    profile_update: Optional[Dict[str, str]] = None
    if update_profile and suggestion and suggestion in CONFIRMED_LEVELS:
        if proficiency_order(suggestion) > proficiency_order(current):
            profile_update = {skill: suggestion}

    if passed:
        next_steps = [
            f"You demonstrated the assessed {skill} concepts ({correct_count}/{total}).",
        ]
        if suggestion:
            next_steps.append(f"Indicative proficiency from this quiz: {suggestion}.")
        next_steps.append("Apply the skill in a small project, then reassess to confirm higher proficiency.")
    else:
        next_steps = [
            f"Review the fundamentals of {skill} and retry the assessment.",
            "Work through the explanations for incorrect answers before retaking.",
        ]

    confirmed = (profile_update or {}).get(skill) or current
    return {
        "skill_id": skill,
        "observed_score": {
            "score": correct_count,
            "max_score": total,
            "percentage": round(ratio * 100, 2),
            "result": "pass" if passed else "fail",
        },
        "estimated_mastery": {
            "ratio": round(ratio, 4),
            "suggested_proficiency": suggestion,
            "basis": f"{total}-item quiz",
            "confidence": "low",
        },
        "confirmed_proficiency": confirmed,
        "score": correct_count,
        "max_score": total,
        "percentage": round(ratio * 100, 2),
        "result": "pass" if passed else "fail",
        "passed": passed,
        "suggested_proficiency": suggestion,
        "current_proficiency": current,
        "profile_update": profile_update,
        "answers": results,
        "next_steps": next_steps,
        "recommendation": " ".join(next_steps),
    }


# ---------------------------------------------------------------------------
# Phase 4: balanced selection + simple adaptive mode
# ---------------------------------------------------------------------------

_DIFFICULTY_RANK = {"beginner": 1, "intermediate": 2, "advanced": 3}


def select_questions(
    skill_id: str,
    count: Optional[int] = None,
    shuffle: bool = False,
    seed: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Difficulty-balanced, topic-diverse selection from the skill's bank.

    Picks alternate beginner/intermediate items (bank order within a
    difficulty) so short quizzes still span difficulty and topics.
    """
    skill = _norm(skill_id)
    bank = questions_for_skill(skill)
    if not bank:
        raise LookupError(f"No assessment available for skill '{skill}'")
    if count is None:
        count = len(bank)
    if not isinstance(count, int) or isinstance(count, bool) or count < 1 or count > len(bank):
        raise ValueError(f"count must be between 1 and {len(bank)} for skill '{skill}'")

    pools: Dict[str, List[Dict[str, Any]]] = {}
    for question in bank:
        pools.setdefault(question["difficulty"], []).append(question)
    for pool in pools.values():
        pool.sort(key=lambda q: q["question_id"])

    difficulties = sorted(pools.keys(), key=lambda d: _DIFFICULTY_RANK.get(d, 99))
    selected: List[Dict[str, Any]] = []
    turn = 0
    while len(selected) < count:
        difficulty = difficulties[turn % len(difficulties)]
        turn += 1
        pool = pools.get(difficulty) or []
        if pool:
            selected.append(pool.pop(0))
        if all(not v for v in pools.values()):
            break

    public = [
        {k: v for k, v in q.items() if k not in ("correct_index", "explanation")}
        for q in selected
    ]
    for item in public:
        item["options"] = list(item["options"])
    if shuffle:
        random.Random(seed).shuffle(public)
    return public


def adaptive_next(
    skill_id: str,
    answers: Sequence[Dict[str, Any]],
    count: int = 3,
) -> Dict[str, Any]:
    """Stateless adaptive step: correct -> same/higher difficulty, wrong -> lower.

    The client sends answers-so-far; the server validates them, reports a
    provisional (not confirmed) estimate, and returns the next question.
    """
    skill = _norm(skill_id)
    bank = questions_for_skill(skill)
    if not bank:
        raise LookupError(f"No assessment available for skill '{skill}'")
    if not isinstance(count, int) or isinstance(count, bool) or count < 1 or count > len(bank):
        raise ValueError(f"count must be between 1 and {len(bank)} for skill '{skill}'")

    by_id = {q["question_id"]: q for q in bank}
    seen: set = set()
    results: List[Dict[str, Any]] = []
    for answer in answers or []:
        if not isinstance(answer, dict):
            raise ValueError("Each answer must be an object with question_id and selected_index")
        qid = answer.get("question_id")
        selected = answer.get("selected_index")
        if qid not in by_id:
            raise ValueError(f"Unknown question_id '{qid}' for skill '{skill}'")
        if qid in seen:
            raise ValueError(f"Duplicate answer for question '{qid}'")
        seen.add(qid)
        question = by_id[qid]
        if not isinstance(selected, int) or isinstance(selected, bool) or not (0 <= selected < len(question["options"])):
            raise ValueError(f"selected_index out of range for question '{qid}'")
        results.append({"question": question, "is_correct": selected == question["correct_index"]})

    if len(results) > count:
        raise ValueError("More answers than the requested assessment length")

    correct = sum(1 for r in results if r["is_correct"])
    answered = len(results)
    ratio = (correct / answered) if answered else 0.0
    difficulty_path = [r["question"]["difficulty"] for r in results]

    if answered >= count:
        return {
            "complete": True,
            "next_question": None,
            "answered_count": answered,
            "correct_count": correct,
            "observed_ratio": round(ratio, 4),
            "provisional_suggested_proficiency": suggested_proficiency(ratio),
            "difficulty_path": difficulty_path,
            "decision": "Assessment length reached; submit collected answers via "
                          "POST /assessments/submit for the final scored record.",
        }

    if not results:
        preference = ["intermediate", "beginner", "advanced"]
        decision = "Start at intermediate difficulty (or the hardest available)."
    elif results[-1]["is_correct"]:
        preference = ["intermediate", "advanced", "beginner"]
        decision = "Previous answer correct: offering same/higher difficulty."
    else:
        preference = ["beginner", "intermediate", "advanced"]
        decision = "Previous answer incorrect: offering lower difficulty."

    unused = [q for q in bank if q["question_id"] not in seen]
    unused.sort(key=lambda q: (preference.index(q["difficulty"]) if q["difficulty"] in preference else 99, q["question_id"]))
    nxt = unused[0] if unused else None
    if nxt is not None:
        difficulty_path = difficulty_path + [nxt["difficulty"]]

    return {
        "complete": nxt is None,
        "next_question": (
            {k: v for k, v in nxt.items() if k not in ("correct_index", "explanation")}
            if nxt else None
        ),
        "answered_count": answered,
        "correct_count": correct,
        "observed_ratio": round(ratio, 4) if answered else None,
        "provisional_suggested_proficiency": suggested_proficiency(ratio) if answered else None,
        "difficulty_path": difficulty_path,
        "decision": decision,
    }
