"""Pace-based weekly roadmap scheduling (Phase 4) — pure logic, no DB.

Sits *on top of* the dependency planner (``roadmap_service``): it consumes
the planner's tasks (ids, prerequisites, durations, priorities, statuses)
and allocates them into calendar weeks respecting

- prerequisite weeks strictly earlier than the dependent task's week
  (unless the prerequisite is already completed/mastered),
- the student's weekly hour capacity,
- task priority ordering, with independent tasks filling leftover capacity.

Completed tasks are skipped. Tasks longer than one week of capacity are
scheduled alone (flagged ``exceeds_weekly_capacity``) rather than split —
splitting would misrepresent the underlying task records. Cyclic leftovers
are reported as unscheduled. Schedules are estimates, never guarantees.
"""

from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Set


def _duration(task: Dict[str, Any]) -> float:
    value = task.get("estimated_duration", task.get("estimated_hours", 0))
    try:
        return max(float(value or 0), 0.0)
    except (TypeError, ValueError):
        return 0.0


def schedule_tasks(
    tasks: List[Dict[str, Any]],
    available_hours_per_week: int,
    completed_task_ids: Optional[Set[str]] = None,
    start_date: Optional[date] = None,
) -> Dict[str, Any]:
    """Allocate tasks into weeks. Raises ValueError for non-positive capacity."""
    if not isinstance(available_hours_per_week, (int, float)) or isinstance(available_hours_per_week, bool):
        raise ValueError("available_hours_per_week must be a positive number")
    capacity = float(available_hours_per_week)
    if capacity <= 0:
        raise ValueError("available_hours_per_week must be greater than zero")

    completed = set(completed_task_ids or set())
    for task in tasks:
        if task.get("completion_status") == "complete":
            completed.add(task.get("task_id"))

    pending = [t for t in tasks if t.get("task_id") not in completed]
    by_id = {t.get("task_id"): t for t in pending}
    start = start_date or date.today()

    def sort_key(task: Dict[str, Any]):
        return (
            int(task.get("sequence_position") or task.get("priority") or 99),
            int(task.get("phase_number") or 99),
            str(task.get("task_id")),
        )

    scheduled_week: Dict[str, int] = {}
    weeks: List[Dict[str, Any]] = []
    remaining = list(pending)
    week_number = 0

    while remaining:
        # Ready = all pending prerequisites scheduled in an *earlier* week
        # (completed prerequisites are satisfied before week 1).
        ready = []
        for task in remaining:
            prereqs = [
                p for p in (task.get("prerequisite_task_ids") or [])
                if p in by_id  # pending-task prerequisites only
            ]
            if all(p in scheduled_week and scheduled_week[p] < week_number + 1 for p in prereqs):
                ready.append(task)
        if not ready:
            break  # cycle or unsatisfiable prerequisites

        week_number += 1
        ready.sort(key=sort_key)
        capacity_left = capacity
        allocated: List[Dict[str, Any]] = []
        allocated_hours = 0.0
        progressed = False

        for task in ready:
            duration = _duration(task)
            if duration > capacity:
                if allocated:
                    continue  # oversized tasks get a week of their own
                allocated.append({
                    "task_id": task.get("task_id"),
                    "estimated_hours": duration,
                    "exceeds_weekly_capacity": True,
                })
                allocated_hours += duration
                scheduled_week[task.get("task_id")] = week_number
                progressed = True
                break
            if duration <= capacity_left:
                allocated.append({
                    "task_id": task.get("task_id"),
                    "estimated_hours": duration,
                    "exceeds_weekly_capacity": False,
                })
                allocated_hours += duration
                capacity_left -= duration
                scheduled_week[task.get("task_id")] = week_number
                progressed = True

        if not progressed:
            # Should not happen (an oversized/zero task always progresses),
            # but guard against an unbounded loop.
            break

        allocated_ids = {a["task_id"] for a in allocated}
        remaining = [t for t in remaining if t.get("task_id") not in allocated_ids]
        week_start = start + timedelta(weeks=week_number - 1)
        weeks.append(
            {
                "week_number": week_number,
                "week_start_date": week_start.isoformat(),
                "task_ids": [a["task_id"] for a in allocated],
                "tasks": allocated,
                "allocated_hours": round(allocated_hours, 2),
                "capacity_hours": capacity,
                "remaining_capacity_hours": round(max(capacity - allocated_hours, 0.0), 2),
            }
        )

    unscheduled = [
        {
            "task_id": t.get("task_id"),
            "reason": "prerequisite_cycle_or_unsatisfied_dependency",
        }
        for t in sorted(remaining, key=sort_key)
    ]
    remaining_hours = round(sum(_duration(t) for t in remaining), 2)
    total_pending_hours = round(sum(_duration(t) for t in pending), 2)

    finish_date = None
    if weeks:
        finish_date = (start + timedelta(weeks=week_number - 1)).isoformat()

    return {
        "available_hours_per_week": capacity,
        "weeks": weeks,
        "total_weeks": week_number,
        "estimated_finish_week_start": finish_date,
        "remaining_workload_hours": remaining_hours,
        "pending_workload_hours": total_pending_hours,
        "completed_task_ids": sorted(completed),
        "unscheduled_tasks": unscheduled,
        "is_estimate_only": True,
        "note": "Estimated schedule based on task estimates and stated weekly "
                "availability; not a guaranteed completion date.",
    }
