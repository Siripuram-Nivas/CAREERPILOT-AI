# CareerPilot AI — Career Recommendation Design (Phase 3)

Implementation: `app/ai_engine/recommendations/scoring.py`
(`calculate_match_score`, `calculate_career_compatibility`, `rank_careers`),
used by `app/api/v1/recommendations.py`. Algorithm version: `structured-engine-v2`.

## 1. Inputs (all from the authenticated student's own profile)

| Profile field | Used as |
|---------------|---------|
| `skill_proficiency` (map skill → level) | Skill-readiness component |
| `target_career`, `career_preferences` | Preference component |
| `projects[].title/technologies`, `technical_skills`, `programming_languages`, `certifications`, `interests`, `completed_courses` | Evidence component (textual matches only) |
| `available_hours_per_week` | Stored with the run; used by roadmap generation, not scoring |

Careers come from the `careers` collection (`required_skills[]` with
`skill_id`, `weight`, `required_proficiency`, `prerequisites`, `name`).
Skill names for matching come from `careers.required_skills[].name` and the
`skills` collection. **No career requirements, scores, or external resources
are hardcoded** — every number below is computed from those documents.

Not used, deliberately: `education_level` / `academic_branch` /
`current_year` / `college`. There is no validated mapping from those fields to
career requirements in the data model, so inventing one would be fabrication.
They remain profile information only.

## 2. Proficiency model

| Level | Order |
|-------|-------|
| `unknown` (absent or explicitly unassessed) | 0 |
| `beginner` | 1 |
| `intermediate` | 2 |
| `advanced` | 3 |

Unrecognized values normalize to `unknown`. *Confirmed* means one of the
three real levels.

## 3. Skill-readiness score (per career, 0–100)

```
ratio(s)     = min(order(current_s) / order(required_s), 1)   if confirmed, else 0
skill_score  = 100 × Σ(weight_s × ratio_s) / Σ(weight_s)
```

- Unknown/absent skills contribute 0 to the numerator but keep their weight
  in the denominator (the demand is real; the student's level is not proven).
  They are reported separately as `missing_skills` / `unknown_required_skill_ids`.
- Exceeding the requirement caps at the requirement weight (`ratio` ≤ 1).
- Phase 2 used absolute values (`beginner=0.5, intermediate=0.75, advanced=1.0`),
  which understated meeting a *beginner* requirement at 50%. Phase 3's ratio
  is requirement-relative: beginner vs beginner-required = 100% of that weight.

Per-career detail returned: `met_skills` (current ≥ required),
`partial_skills` (confirmed but below), `missing_skills` (absent/unknown),
`matched_skills` (any confirmed skill — Phase 2 field, preserved).

## 4. Composite compatibility score (0–100)

```
compatibility = Σ(w_c × score_c) / Σ(w_c)     over components that have input
```

| Component | Default weight | Score |
|-----------|----------------|-------|
| `skill` | 0.70 | skill-readiness score (always available) |
| `preference` | 0.15 | 100 if career matches `target_career` or any `career_preferences` entry (by id or title), else 0. Unavailable when the student stated no preference. |
| `evidence` | 0.15 | `100 × (# required skills with a textual evidence hit) / # required skills`. A hit = a normalized profile entry (project tech/title, technical skill, language, certification, interest, course) equals the skill id or name. Unavailable when all evidence fields are empty. |

Weights are configurable per request (`POST /api/v1/recommendations` body
`{"weights": {"skill": 1, "preference": 0, "evidence": 0}}`) or in code via
`ScoringWeights`. Negative weights and all-zero weights are rejected (`422`).
Unavailable components are dropped and the remaining weights renormalized —
so an empty profile scores a clean 0.0 everywhere rather than being penalized
for missing preference/evidence data.

### Worked example

Profile: `python=intermediate, sql=intermediate, statistics=advanced`,
`target_career=data-analyst`, one project using Python. Career `data-analyst`
(weights: statistics 9, python 9, sql 9, data-cleaning 8, data-visualization 7,
data-analysis-projects 4; all required intermediate):

- skill: (9 + 9 + 9) / 46 = **58.7**
- preference: **100**
- evidence: python hit → 1/6 = **16.67**
- compatibility: (0.70×58.7 + 0.15×100 + 0.15×16.67) / 1.00 = **58.59**

`match_score` in the API response equals `compatibility_score` (Phase 2
clients read `match_score`; the pure skill score is exposed separately as
`skill_score`, with the full `score_breakdown` and `weights`).

## 5. Ranking

Descending compatibility, then descending skill score, then `career_id`
ascending (deterministic even for all-zero empty profiles).

## 6. Explanations

Each recommendation carries `explanation` plus structured
`explanation_factors` generated from the computed numbers only, e.g.
"Skill readiness 58.7%: 3 of 6 required skills met, 0 partially met.
Matches your stated career preference. Project/certification evidence covers
1 required skill(s). Top priority gaps: data-cleaning, …".

## 7. History and refresh semantics

Every generation stores one `recommendation_history` document (owner,
algorithm version, weights used, per-career compatibility/skill scores,
breakdown, top priority gaps). History GET flattens entries per career and is
filtered by the JWT user's id. Recommendations are recomputed from the live
profile on every POST — updating `skill_proficiency` (directly or via an
assessment) changes subsequent scores with no cache to invalidate.

## 8. Assumptions and limitations

- Career `weight` values come from the (demonstration) knowledge base; the
  formula is only as good as those weights.
- Evidence matching is exact normalized-token equality against skill
  ids/names — no stemming, synonyms, or embeddings. "JS" will not match
  "javascript".
- Preference is binary (stated/not stated); ordering within
  `career_preferences` is not weighted.
- Education fields are intentionally unused (see §1).
