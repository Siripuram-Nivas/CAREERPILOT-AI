# Roadmap Scheduling (Phase 4)

Implementation: `app/services/scheduling_service.py` — a layer **above** the
dependency planner (`roadmap_service.build_personalized_roadmap`). The
planner owns tasks/prerequisites/phases; the scheduler only allocates weeks.
It never edits the task graph.

## Algorithm (greedy weekly list scheduling)

```
pending = tasks not completed (mastered tasks count as completed)
repeat per week w = 1, 2, …:
  ready = pending tasks whose pending-prerequisites were scheduled in a week < w
          (prerequisites already completed/mastered are satisfied from the start)
  sort ready by (sequence_position, phase_number, task_id)
  fill week w up to capacity (hours/week), skipping tasks that don't fit and
  trying smaller later tasks for the leftover capacity
  a task longer than a full week is scheduled alone, flagged
  exceeds_weekly_capacity, instead of being split
leftover (cycle / unsatisfiable) -> unscheduled_tasks with reason
```

Dependency rule: a dependent task is never in the same week as its pending
prerequisite — it waits for a strictly later week (or the prerequisite was
already completed before scheduling begins).

## Inputs / edge cases

| Case | Behavior |
|------|----------|
| `available_hours_per_week` ≤ 0 | `ValueError` → API `422` |
| Task duration > weekly capacity | Alone in its week, `exceeds_weekly_capacity: true` |
| Cyclic prerequisites | Remaining tasks listed in `unscheduled_tasks` (`prerequisite_cycle_or_unsatisfied_dependency`); scheduler terminates |
| Completed / mastered tasks | Excluded (`completed_task_ids`), satisfy dependents from week 1 |
| Availability change / task completion | Re-running the (pure) scheduler with current statuses/hours produces the new plan — rescheduling |

## Output

```json
{
  "available_hours_per_week": 10,
  "weeks": [{"week_number": 1, "weeks_start_date": "…", "task_ids": [...],
             "tasks": [{"task_id": "...", "estimated_hours": 6, "exceeds_weekly_capacity": false}],
             "allocated_hours": 9, "capacity_hours": 10, "remaining_capacity_hours": 1}],
  "total_weeks": 2,
  "estimated_finish_week_start": "…",
  "remaining_workload_hours": 0,
  "pending_workload_hours": 38,
  "completed_task_ids": [...],
  "unscheduled_tasks": [],
  "is_estimate_only": true,
  "note": "Estimated schedule … not a guaranteed completion date."
}
```

## API

- `POST /api/v1/roadmaps/generate` computes and stores `schedule` on the
  roadmap document; roadmap responses include it.
- `POST /api/v1/roadmaps/{roadmap_id}/schedule` `{available_hours_per_week?}`
  (owner-only; falls back to stored/profile hours; `0` → 422) recomputes and
  persists `schedule` + hours. Tasks/phases are untouched.

## Example (capacity 10)

A: 6 h (no prereq), B: 10 h (needs A), C: 3 h (independent) →
week 1: A + C (9 h), week 2: B (10 h). React-style dependents never share a
week with their prerequisite.

Tests: `tests/test_phase4_scheduling_analytics.py`
(capacity, dependency weeks, parallel fill, excessive tasks, cycles,
completed skipping, API generate/reschedule/ownership).
