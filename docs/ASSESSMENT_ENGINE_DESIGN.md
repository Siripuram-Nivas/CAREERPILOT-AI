# CareerPilot AI — Assessment Engine Design (Phase 3)

Implementation: question bank `app/ai_engine/assessments/question_bank.py`,
scoring `app/services/assessment_service.py`, API
`app/api/v1/assessments.py`.

## 1. Question bank

- 3 authored MCQs per seeded skill × 18 skills = 54 questions.
  Difficulties: q1–q2 `beginner`, q3 `intermediate`.
- Each record (server-side): `question_id` (`<skill>-q<n>`), `skill_id`,
  `prompt`, `options` (4), `correct_index`, `difficulty`, `explanation`.
- Content is original fundamental-concept material for the seeded skills;
  no external sources/URLs are cited or invented.

## 2. Answer secrecy

- `GET /api/v1/assessments/questions?skill_id=...` returns only
  `question_id`, `skill_id`, `prompt`, `options`, `difficulty`.
  `correct_index` and `explanation` are stripped server-side.
- Stored `answers` keep `correct_index` internally, but every serializer
  recursively removes `correct_index` from API output (submit response and
  history included). `is_correct` and `explanation` are shown after
  submission for review.

## 3. Submission and scoring

`POST /api/v1/assessments/submit` `{skill_id, answers[], update_profile?}`

Validation (all `422` unless noted): non-empty answers; every bank question
answered exactly once (duplicates, unknown ids, missing ids rejected);
`selected_index` an in-range integer; unknown skill → `404`; unauthenticated
→ `401`. Client-supplied identity/score fields are ignored.

```
percentage = 100 × correct / total_bank_questions       (complete submissions only)
passed     = percentage ≥ 60
```

Result stored on the caller's `assessments` document (`assessment_type:
"skill_quiz"`, score/max, percentage, result, passed, suggested proficiency,
answers). `POST /api/v1/assessments` (manual client-reported record) is
preserved unchanged from Phase 2.

## 4. Proficiency evaluation

Conservative mapping (a 3-item quiz never suggests `advanced`):

| percentage | suggested_proficiency |
|------------|----------------------|
| ≥ 80 | `intermediate` |
| ≥ 50 | `beginner` |
| < 50 | `null` (not yet demonstrated) |

Profile update is **opt-in** (`update_profile: true`) and only ever raises
proficiency to the suggested level when it exceeds the current one — a bad
quiz day cannot downgrade a student. `profile_updated` in the response says
whether the profile changed.

## 5. Recommendations from results

The submit response includes `next_steps`/`recommendation` derived from the
outcome, plus `career_recommendations`: every career whose
`required_skills` include the assessed skill, with its required level, the
student's current level, and that career's real learning-task title for the
skill (from `learning_tasks`). Because recommendations are recomputed from
the live profile, an opt-in proficiency update immediately changes later
compatibility scores (covered by tests).

## 6. Limitations

- 3 items per skill is a smoke-level check, not a psychometric instrument;
  treat `suggested_proficiency` as indicative.
- No timed/attempt-limited sessions, item randomization, or adaptive testing.
- Question bank is code data, not a DB collection — editing questions is a
  deploy, which also keeps answer keys out of API-readable collections.


## Phase 4 additions

- **Topics:** every question carries a `topic` (index-aligned per skill in
  `question_bank.TOPICS`, e.g. javascript: variables/types/async), exposed in
  public questions for coverage display.
- **Configurable length & balanced selection:** `GET /questions?count=N`
  picks difficulty-alternating items (beginner, intermediate, …) so short
  quizzes span difficulties/topics; `count` outside `1..bank` → 422.
- **Shuffle:** `?shuffle=true&seed=<int>` shuffles with a seeded RNG
  (deterministic for a given seed — useful for tests/demos).
- **Adaptive (stateless):** `POST /assessments/adaptive {skill_id, answers?, count?}`.
  Starts at intermediate; correct → same/higher difficulty next, incorrect →
  beginner next; never repeats a question; returns `next_question` (answer-free),
  `difficulty_path`, and a *provisional* estimate. The client finally calls
  `/submit` with the collected answers for the scored, persisted record.
  The bank has only two difficulties per skill, so adaptation saturates
  quickly — it is a transparent heuristic, not a validated CAT instrument.
- **Distinguished outputs:** submit responses add `observed_score`
  (score/max/percentage/result — what was measured), `estimated_mastery`
  (ratio + suggested proficiency + `basis` + `confidence: low`),
  `confirmed_proficiency` (profile value after the opt-in, never-downgrade
  update). Keep these three concepts separate in any UI copy.
