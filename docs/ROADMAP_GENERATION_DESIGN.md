# CareerPilot AI — Roadmap Generation Design (Phase 3)

Implementation: `app/services/roadmap_service.py`
(`build_personalized_roadmap`, `roadmap_progress_summary`); API in
`app/api/v1/roadmaps.py` + `app/api/v1/progress.py`.

## 1. Inputs

- Career document: `learning_tasks[]` (`task_id`, `skill_id`, `title`,
  `description`, `estimated_hours`, `prerequisites` (task ids), `order`) —
  or, for careers without learning tasks, `required_skills[]`
  (`prerequisites` are skill ids, mapped to synthesized tasks).
- `skills` collection documents (names, categories, proficiency-level
  descriptions) for enrichment.
- Student profile: `skill_proficiency`, `available_hours_per_week`
  (request value overrides profile; ≤0 or absent defaults to 10).

## 2. Personalization (proficiency adaptation)

For each source task, the linked skill's required level comes from the
career's `required_skills`. If the student's confirmed proficiency is
**at or above** that level, the task is moved to `already_mastered_tasks`
(with current/required levels and reason) instead of the pending sequence.
Its dependents treat it as a satisfied prerequisite
(`satisfied_prerequisite_task_ids`), so e.g. a student who already knows
JavaScript at the required level starts React immediately.

## 3. Dependency-aware sequencing

Kahn topological sort over remaining tasks using effective prerequisites
(pending-task prerequisites only), with deterministic tie-breaking by
(declared `order`, `task_id`). Each task gets:

- `sequence_position` — position in the merged sequence;
- `phase_number` — dependency depth: 1 + max(depth of prerequisites),
  1 when unconstrained. Tasks in the same phase have no dependency between
  them and may run **in parallel** (`can_start_immediately` = phase 1);
- `estimated_weeks` = estimated_hours / hours-per-week.

Phases are returned as groups (`task_ids`, `skill_ids`, `estimated_hours`,
`depends_on_phase_numbers`, `can_run_in_parallel`), plus one milestone per
phase with completion criteria ("all N tasks complete" + proficiency
demonstration). If prerequisites contain a cycle, the cyclic remainder is
appended in declared order, `sequence_valid=false` and a
`prerequisite_cycle_detected` warning is stored — generation never hangs or
silently drops tasks. Unknown prerequisite ids are ignored.

## 4. Task enrichment (derived, never invented)

| Field | Derivation |
|-------|-----------|
| `task_kind` | `major_project` when the skill category is "Project Practice", the title says capstone, or the skill is a project skill; `mini_project` when title/description mention a project; else `learning_task` |
| `learning_objectives` | The task description + "Reach at least `<required>` proficiency in `<skill>`" (+ the skill's level description from `skills.proficiency_levels` when present) |
| `practical_assignment` | For major projects: the career's first `suggested_projects` entry; otherwise the task description |
| `mini_project` / `major_project` | The assignment when of that kind, else `null` |
| `completion_criteria` | Complete the task; demonstrate the required proficiency; for major projects, deliver an artifact based on the suggested project |
| `current_proficiency` / `required_proficiency` | Student vs career requirement for the linked skill |

`recommended_resources` is carried over from the career document only
(empty in the seed data — no URLs are fabricated).

## 5. Progress, resume, and synchronization

- `completion_percentage` (headline, Phase 2 contract) is count-based:
  completed / total pending tasks. `weighted_completion_percentage`
  (hours-weighted) is reported alongside.
- `roadmap_progress_summary` computes `next_task_ids` (pending tasks whose
  prerequisites are all complete), `in_progress_task_ids`,
  `resume_task_ids` (in-progress first, then next), per-phase milestone
  completion, and completed/pending id lists. These appear on
  `GET /api/v1/roadmaps/current`, `GET /api/v1/roadmaps/{id}`, task PATCH
  responses, and `GET /api/v1/progress` (`summary` + `roadmap_progress`).
- `PATCH /api/v1/roadmaps/tasks/{task_id}` updates the task **and** writes a
  progress record (`source: "roadmap_task_update"`).
  `POST /api/v1/progress` with a task in the student's current (owned)
  roadmap likewise syncs the roadmap task status. Both directions are
  owner-filtered; statuses are validated
  (`not_started | in_progress | complete`). Repeating the same PATCH is
  idempotent for roadmap state (it appends another progress log entry).
- Completing a task does **not** by itself raise a profile proficiency —
  proficiency changes come from profile edits or assessments (§Assessment).

## 6. Worked example (seed Full Stack pathway, empty profile)

Phases: 1 = {fs-01-html, fs-06-mongodb} (parallel) · 2 = {fs-02-css,
fs-03-javascript} · 3 = {fs-04-react, fs-05-nodejs} · 4 = {fs-07-rest-api} ·
5 = {fs-08-capstone}. 134 total hours. With `html=advanced` (required
beginner), `javascript=advanced` and `mongodb=intermediate` (both required
intermediate), those three tasks move to `already_mastered_tasks` and React
becomes phase-1 / immediately startable.

## 7. Limitations

- Task hours/prerequisites come from the knowledge base; no adaptive
  re-estimation from actual student pace yet.
- `roadmap_tasks` collection remains unused (tasks embedded in `roadmaps`),
  as in Phase 2.
- Parallel phases are advisory groupings, not a scheduler with calendars.
