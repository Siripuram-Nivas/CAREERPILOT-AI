# Progress Analytics API (Phase 4)

Implementation: `app/services/analytics_service.py` (pure aggregations) +
`app/api/v1/analytics.py`. All five endpoints require a Bearer token and read
only the caller's documents (`student_id`/`user_id` = JWT `_id`).
Latest progress record per task wins (records are an append-only log).
No sample/hardcoded values; trends require ≥2 data points or return
`insufficient_data` flags.

## Endpoints

### `GET /api/v1/analytics/dashboard`
`completed_tasks`, `in_progress_tasks`, `pending_tasks`, `tracked_tasks`
(latest-per-task counts), `active_roadmaps`, `assessment_attempts`,
`learning_progress_percentage`, `weekly_learning_activity`
(`[{week_start, events, completed}]`, last 8 ISO weeks present in data),
`insufficient_data` (true only when progress+assessments+roadmaps all empty).

### `GET /api/v1/analytics/skills`
Per skill (union of profile proficiency, target-career requirements,
assessment suggestions): `recorded_proficiency` (confirmed profile value),
`suggested_proficiency` (latest quiz suggestion), `required_proficiency`
(from the profile's `target_career` career doc, else `null`), `gap_levels`,
`assessment_attempts`, `is_mastered`; plus `mastered_competencies`,
`target_career_id`, `skill_gap_changes` (empty + `insufficient_data` flag
until ≥2 assessments exist — no fabricated trend).

### `GET /api/v1/analytics/learning`
`completed_learning_hours` (durations from roadmap tasks for completed
latest-per-task progress), `estimated_remaining_workload_hours` (pending +
in-progress durations on the latest roadmap), `weekly_planned_hours`
(profile availability), `completed_hours_last_7_days`,
`actual_vs_planned_last_7_days {planned_hours, actual_est_hours, difference_hours}`,
`insufficient_data`.

### `GET /api/v1/analytics/assessments`
`total_attempts`, `results_by_skill[]` (`attempts`, `latest_percentage`,
`average_percentage`, `improvement_percentage_points` = latest − first,
`insufficient_data_for_trend` when <2 scored attempts), chronological
`history` (ids/scores only — stored answer keys are stripped before output).

### `GET /api/v1/analytics/roadmap`
Current roadmap (profile pointer, else latest): count + hours-weighted
completion, `completed_milestones/total_milestones` (+ per-phase),
`remaining_tasks`, `blocked_tasks` (unmet prerequisite ids),
`estimated_remaining_hours`, `estimated_remaining_weeks` (at stated weekly
hours; `null` when availability is 0/unknown). Empty roadmap → zeroed
response with `insufficient_data: true`.

## Notes

- Hours are *estimated* task durations, stated as such in field names.
- Queries are simple owner-filtered finds + `sort` (indexes:
  `idx_progress_student_id`, `idx_assessments_student_taken`,
  `idx_roadmaps_student_id`); aggregation is in Python over the caller's
  records only, which is proportionate at this scale.
- Tests: `tests/test_phase4_scheduling_analytics.py` (empty, populated,
  trend, ownership cases).
