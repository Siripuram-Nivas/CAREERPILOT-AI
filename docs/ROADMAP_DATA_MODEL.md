# Roadmap Task Data Model — Decision (Phase 4)

## Decision: Option A — tasks stay EMBEDDED in `roadmaps` documents

`roadmaps.tasks[]` is the single source of truth for task state. The
`roadmap_tasks` collection is **deprecated/unused**: its index specs were
removed from `INDEX_SPECS` in Phase 4, so application startup/seed no longer
creates it (the Phase 4 seed on Atlas created exactly 10 collections, and
`roadmap_tasks` was not among them). If an older database already has the
empty collection/indexes, they are harmless and may be dropped manually;
no data migration is needed because nothing was ever written there.

## Why embedded wins at this scale

| Criterion | Embedded (chosen) | Separate `roadmap_tasks` |
|-----------|-------------------|--------------------------|
| Task count per roadmap | Seed careers: 6–8 tasks; even a 5× larger curriculum ≈ 40 tasks ≈ tens of KB vs MongoDB's 16 MB document limit | — |
| Atomicity | Task status PATCH is one `update_one` on the roadmap doc (`tasks.{i}.completion_status`); roadmap + tasks can never diverge | Status updates would need two writes (roadmap counters + task) with partial-failure risk |
| Read pattern | Every API read wants the whole roadmap (tasks, phases, schedule) — one document fetch | Join/extra round-trips per read |
| Query needs | Ownership queries filter by `roadmaps.student_id` (indexed); no cross-roadmap task queries exist | Would only pay off for global task analytics across all roadmaps |
| Duplicate state | None — progress *log* records are events, not task state; current status derives from the embedded task (latest-per-task in analytics) | Risk of the exact conflicting-copies problem Phase 4 forbids |

## Backward compatibility

- Existing roadmap documents (embedded tasks, Phase 2/3 shape) are read
  unchanged; Phase 4 only *adds* fields (`phases`, `milestones`,
  `already_mastered_tasks`, `schedule`, per-task enrichment).
- `roadmap_tasks` indexes in `docs/DATABASE_SCHEMA.md` history are noted as
  removed; no API ever read or wrote that collection.

## When to revisit

Normalize only if a future phase needs per-task queries across thousands of
roadmaps (e.g. global task analytics, task-level permissions) or roadmaps
grow beyond ~hundreds of tasks. The planner/scheduler are pure functions
over task dicts, so such a migration would not touch business logic.
