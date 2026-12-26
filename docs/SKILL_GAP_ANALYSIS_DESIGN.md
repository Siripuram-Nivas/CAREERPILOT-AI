# CareerPilot AI — Skill-Gap Analysis Design (Phase 3)

Implementation: `identify_skill_gaps` in
`app/ai_engine/recommendations/scoring.py`; API
`POST /api/v1/skill-gaps/analyze` in `app/api/v1/skill_gaps.py`.

## 1. Inputs

- Career document `required_skills[]` (`skill_id`, `name`, `weight`,
  `required_proficiency`, `prerequisites`) from `careers`.
- Student `student_profiles.skill_proficiency` (JWT owner only).
- Career `learning_tasks[]` (for the recommended task per skill).

## 2. Per-skill computation

Levels use the order `unknown=0 < beginner=1 < intermediate=2 < advanced=3`
(unrecognized values normalize to `unknown`; only the three real levels are
*confirmed*).

```
gap_levels    = max(required_order − current_order, 0)     # absent/unknown current = 0
gap_ratio     = gap_levels / required_order
severity      = gap_levels → 0 none | 1 low | 2 medium | 3 high
downstream(s) = # other required skills whose prerequisites include s
priority_score= weight × (0.25 + 0.75 × gap_ratio) × (1 + 0.10 × downstream)   (0 if met)
```

`priority` in the response equals `severity` (kept for Phase 2 compatibility);
`priority_score` is the sortable measure. `priority_gaps` in the summary is
the unmet skill list sorted by `priority_score` descending (ties by skill id).

`gap` label: `"met"` when satisfied; `"not_assessed"` when the skill is absent
or `unknown`; otherwise `"<current> → <required>"` (e.g. `"beginner → advanced"`).

`prerequisite_status` reports each prerequisite skill as `"has_skill"`
(confirmed, any level) or `"not_assessed"`. A prerequisite at a lower-than-
required level still counts as present for sequencing purposes; the detailed
per-requirement gap for that prerequisite is reported in its own row.

## 3. Worked example (computed, not assumed)

Requirements: html w4→advanced, javascript w9→advanced (prereq html),
react w8→intermediate (prereq javascript), nodejs w8→intermediate
(prereq javascript). Student: `javascript=beginner`.

| Skill | Current | Required | gap_levels | Severity | downstream | priority_score |
|-------|---------|----------|-----------|----------|-----------|----------------|
| html | unknown | advanced | 3 | high | 1 | 4 × 1.0 × 1.1 = 4.4 |
| javascript | beginner | advanced | 2 | medium | 2 | 9 × 0.75 × 1.2 = 8.1 |
| react | unknown | intermediate | 2 | medium | 0 | 8 × 1.0 = 8.0 |
| nodejs | unknown | intermediate | 2 | medium | 0 | 8 × 1.0 = 8.0 |

Sorted priority: javascript (8.1) → nodejs/react (8.0, id order) → html (4.4).
Note javascript ranks first despite react/nodejs having equal raw gap scores,
because two other skills depend on it — that is the prerequisite effect.

## 4. Response shape

Per gap: `skill_id`, `name`, `current_proficiency`, `required_proficiency`,
`gap`, `gap_levels`, `severity`, `priority`, `priority_score`, `weight`,
`downstream_count`, `is_met`, `prerequisite_dependencies`,
`prerequisite_status`, `learning_task_id`, `recommended_learning_task`.

`recommended_learning_task` is the title of the career's first
`learning_tasks` entry for that skill (real knowledge-base data); if the
career has no such task it falls back to a generic
"Build <level> proficiency in <skill>" instruction. No external URLs or
course names are ever generated.

Summary: `total_skills`, `skills_with_gaps`, `skills_met`, `skills_unknown`,
`weighted_gap` (= Σ weight × gap_ratio over unmet skills), and
`average_gap_severity` (weight-averaged gap_levels over unmet skills:
≥2.5 high, ≥1.5 medium, >0 low, none when all met).

## 5. Assumptions / limitations

- Absent and `unknown` are both treated as order 0 for gap size, but remain
  distinguishable in output (`not_assessed` + current level `unknown`).
- `downstream` counts direct dependents only (no transitive closure).
- Weights are the knowledge base's; priority is relative within one career.
