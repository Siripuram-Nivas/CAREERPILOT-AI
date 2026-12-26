import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Bar, BarChart, CartesianGrid, Cell, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';
import { CheckCircle2, XCircle } from 'lucide-react';
import { careerApi } from '../services/api/careerApi';
import { assessmentApi } from '../services/api/assessmentApi';
import { analyticsApi } from '../services/api/analyticsApi';
import { ApiError } from '../services/api/client';
import {
  Badge, Button, Dialog, EmptyState, ErrorState, Field, LoadingState,
  PageHeader, ProgressBar, Select, StatCard,
} from '../components/common';
import type { AssessmentQuestion, AssessmentSubmitResult, AnalyticsData } from '../types/api';

const num = (v: unknown) => (typeof v === 'number' ? v : 0);
const asArray = <T,>(v: unknown): T[] => (Array.isArray(v) ? (v as T[]) : []);

/* ---------------- Placement Preparation (assessments) ---------------- */

export function PlacementPrepPage() {
  const queryClient = useQueryClient();
  const skillsQ = useQuery({ queryKey: ['skills'], queryFn: careerApi.listSkills });
  const historyQ = useQuery({ queryKey: ['assessment-history'], queryFn: assessmentApi.history });
  const [skillId, setSkillId] = useState('');
  const [questions, setQuestions] = useState<AssessmentQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [current, setCurrent] = useState(0);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [result, setResult] = useState<AssessmentSubmitResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [shuffle, setShuffle] = useState(false);

  const effectiveSkill = skillId || skillsQ.data?.[0]?.skill_id || '';

  const start = useMutation({
    mutationFn: () => assessmentApi.questions(effectiveSkill, undefined, shuffle, shuffle ? 42 : undefined),
    onSuccess: (data) => {
      setError(null);
      setResult(null);
      setQuestions(data.questions);
      setAnswers({});
      setCurrent(0);
    },
    onError: (e) => setError(e instanceof ApiError ? e.message : 'Could not load questions.'),
  });

  const submit = useMutation({
    mutationFn: () =>
      assessmentApi.submit({
        skill_id: effectiveSkill,
        answers: questions.map((q) => ({ question_id: q.question_id, selected_index: answers[q.question_id] })),
      }),
    onSuccess: (data) => {
      setResult(data);
      setQuestions([]);
      setConfirmOpen(false);
      queryClient.invalidateQueries({ queryKey: ['assessment-history'] });
      queryClient.invalidateQueries({ queryKey: ['analytics-assessments'] });
      queryClient.invalidateQueries({ queryKey: ['profile'] });
    },
    onError: (e) => {
      setConfirmOpen(false);
      setError(e instanceof ApiError ? e.message : 'Submission failed. Please retry.');
    },
  });

  const question = questions[current];
  const answeredCount = Object.keys(answers).length;

  return (
    <div>
      <PageHeader
        title="Placement Preparation"
        subtitle="Short skill quizzes scored entirely by the backend. Correct answers are never shown before you submit."
      />
      {error && <p role="alert" className="mb-4 rounded-[10px] bg-error px-3 py-2 text-sm font-medium text-red-800">{error}</p>}

      {!result && questions.length === 0 && (
        <section className="card mb-6 p-6" aria-labelledby="assess-start">
          <h2 id="assess-start" className="mb-4 text-lg font-bold">Start an assessment</h2>
          <div className="flex flex-wrap items-end gap-3">
            <Field label="Skill" htmlFor="assess-skill">
              <Select id="assess-skill" className="w-64" value={effectiveSkill} onChange={(e) => setSkillId(e.target.value)} disabled={skillsQ.isLoading}>
                {(skillsQ.data ?? []).map((s) => (<option key={s.skill_id} value={s.skill_id}>{s.name} ({s.category})</option>))}
              </Select>
            </Field>
            <label className="flex items-center gap-2 pb-2 text-sm">
              <input type="checkbox" className="h-4 w-4 accent-[#166534]" checked={shuffle} onChange={(e) => setShuffle(e.target.checked)} />
              Shuffle question order
            </label>
            <Button type="button" loading={start.isPending} disabled={!effectiveSkill} onClick={() => start.mutate()}>
              Begin assessment
            </Button>
          </div>
          <p className="mt-3 text-xs text-muted">
            Questions are difficulty-balanced by the backend. Your score, estimated mastery and confirmed proficiency are reported separately after submission.
          </p>
        </section>
      )}

      {question && (
        <section className="card p-6" aria-labelledby="assess-q">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm font-medium text-muted">
              Question <span className="tnum">{current + 1}</span> of <span className="tnum">{questions.length}</span>
              <span className="ml-2">· <span className="tnum">{answeredCount}</span> answered · <span className="tnum">{questions.length - answeredCount}</span> remaining</span>
            </p>
            <Badge tone="neutral">{question.topic} · {question.difficulty}</Badge>
          </div>
          <ProgressBar value={(answeredCount / questions.length) * 100} label="Answered progress" />
          <h2 id="assess-q" className="mt-5 text-lg font-semibold">{question.prompt}</h2>
          <div className="mt-4 space-y-2" role="radiogroup" aria-label="Answer options">
            {question.options.map((option, i) => {
              const selected = answers[question.question_id] === i;
              return (
                <label
                  key={i}
                  className={`flex cursor-pointer items-center gap-3 rounded-[10px] border px-4 py-3 text-sm transition-colors ${
                    selected ? 'border-primary bg-accent/30 font-semibold' : 'border-border hover:bg-bg'
                  }`}
                >
                  <input
                    type="radio"
                    name={question.question_id}
                    className="h-4 w-4 accent-[#166534]"
                    checked={selected}
                    onChange={() => setAnswers((a) => ({ ...a, [question.question_id]: i }))}
                  />
                  {option}
                </label>
              );
            })}
          </div>
          <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex gap-2">
              <Button type="button" variant="secondary" disabled={current === 0} onClick={() => setCurrent((c) => Math.max(0, c - 1))}>Previous</Button>
              <Button type="button" variant="secondary" disabled={current >= questions.length - 1} onClick={() => setCurrent((c) => Math.min(questions.length - 1, c + 1))}>Next</Button>
            </div>
            <div className="flex gap-1" aria-label="Question navigation">
              {questions.map((q, i) => (
                <button
                  key={q.question_id}
                  type="button"
                  aria-label={`Go to question ${i + 1}${answers[q.question_id] !== undefined ? ' (answered)' : ''}`}
                  aria-current={i === current}
                  onClick={() => setCurrent(i)}
                  className={`h-8 w-8 rounded-full text-xs font-semibold ${
                    i === current ? 'bg-primary text-white' : answers[q.question_id] !== undefined ? 'bg-success text-green-900' : 'border border-border hover:bg-bg'
                  }`}
                >
                  {i + 1}
                </button>
              ))}
            </div>
            <Button type="button" disabled={answeredCount < questions.length} onClick={() => setConfirmOpen(true)}>
              Submit assessment
            </Button>
          </div>
          {answeredCount < questions.length && (
            <p className="mt-2 text-xs text-muted">Answer every question to enable submission ({questions.length - answeredCount} remaining).</p>
          )}
        </section>
      )}

      <Dialog open={confirmOpen} title="Submit assessment?" onClose={() => setConfirmOpen(false)}>
        <p className="text-sm text-muted">
          You answered <span className="tnum font-semibold text-ink">{answeredCount}/{questions.length}</span> questions. The backend will score this attempt and record it in your history. This cannot be undone.
        </p>
        <div className="mt-5 flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={() => setConfirmOpen(false)}>Keep reviewing</Button>
          <Button type="button" loading={submit.isPending} onClick={() => submit.mutate()}>Submit for scoring</Button>
        </div>
      </Dialog>


      {result && (
        <section className="card mb-6 p-6" aria-labelledby="assess-result">
          <h2 id="assess-result" className="mb-4 text-lg font-bold">Assessment result — {result.skill_id}</h2>
          <div className="grid gap-4 sm:grid-cols-3">
            <StatCard label="Observed score" value={<span className="tnum">{result.score}/{result.max_score} ({result.percentage}%)</span>} hint={`Result: ${result.result}`} />
            <StatCard label="Estimated mastery" value={(result.estimated_mastery.suggested_proficiency ?? 'Not yet') as string} hint={`${result.estimated_mastery.basis} · ${result.estimated_mastery.confidence} confidence`} />
            <StatCard label="Confirmed proficiency" value={result.confirmed_proficiency} hint={result.profile_updated ? 'Profile updated from this attempt (opt-in)' : 'Profile unchanged'} />
          </div>
          <div className="mt-5">
            <ProgressBar value={result.percentage} label="Observed percentage" />
          </div>
          <p className="mt-4 text-sm"><span className="font-semibold">Recommended next step:</span> {result.recommendation}</p>
          {result.career_recommendations.length > 0 && (
            <div className="mt-3 text-sm">
              <p className="font-semibold">Related careers</p>
              <ul className="mt-1 list-disc space-y-1 pl-5 text-muted">
                {result.career_recommendations.map((r) => (
                  <li key={r.career_id}>
                    {r.career_title} requires {r.required_proficiency} (you: {r.current_proficiency})
                    {r.suggested_learning_task ? ` — ${r.suggested_learning_task}` : ''}
                  </li>
                ))}
              </ul>
            </div>
          )}
          <h3 className="mb-2 mt-6 font-semibold">Review</h3>
          <ul className="space-y-2">
            {result.answers.map((a) => (
              <li key={a.question_id} className="flex gap-2 rounded-[10px] border border-border px-3 py-2 text-sm">
                {a.is_correct ? <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-green-700" aria-hidden /> : <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-600" aria-hidden />}
                <span>
                  <span className="font-medium">{a.question_id}</span> — {a.is_correct ? 'correct' : 'incorrect'}
                  {a.explanation && <span className="block text-muted">{a.explanation}</span>}
                </span>
              </li>
            ))}
          </ul>
          <Button type="button" className="mt-5" onClick={() => setResult(null)}>Take another assessment</Button>
        </section>
      )}

      <section className="card p-6" aria-labelledby="assess-history">
        <h2 id="assess-history" className="mb-3 text-lg font-bold">Assessment history</h2>
        {historyQ.isLoading ? (
          <p className="text-sm text-muted">Loading history…</p>
        ) : historyQ.error ? (
          <ErrorState message="Could not load assessment history." onRetry={() => historyQ.refetch()} />
        ) : (historyQ.data ?? []).length === 0 ? (
          <p className="text-sm text-muted">No attempts yet.</p>
        ) : (
          <ul className="divide-y divide-border text-sm">
            {historyQ.data!.slice(0, 10).map((a) => (
              <li key={a.assessment_id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <span className="font-medium">{a.skill_id ?? a.assessment_type ?? 'Assessment'}</span>
                <span className="text-muted">
                  {typeof a.percentage === 'number' ? <><span className="tnum">{a.percentage}%</span> · </> : null}
                  {a.result ?? ''}
                  {a.taken_at ? <> · {new Date(a.taken_at).toLocaleDateString()}</> : null}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

/* ---------------- Progress Analytics ---------------- */

export function AnalyticsPage() {
  const dashQ = useQuery({ queryKey: ['analytics-dashboard'], queryFn: analyticsApi.dashboard });
  const skillsQ = useQuery({ queryKey: ['analytics-skills'], queryFn: analyticsApi.skills });
  const learningQ = useQuery({ queryKey: ['analytics-learning'], queryFn: analyticsApi.learning });
  const assessQ = useQuery({ queryKey: ['analytics-assessments'], queryFn: analyticsApi.assessments });
  const roadmapQ = useQuery({ queryKey: ['analytics-roadmap'], queryFn: analyticsApi.roadmap });

  const loading = dashQ.isLoading || skillsQ.isLoading || learningQ.isLoading || assessQ.isLoading || roadmapQ.isLoading;
  if (loading) return <LoadingState label="Loading analytics" />;
  if (dashQ.error || skillsQ.error || learningQ.error || assessQ.error || roadmapQ.error) {
    return <ErrorState message="Could not load analytics from the backend." onRetry={() => { dashQ.refetch(); skillsQ.refetch(); learningQ.refetch(); assessQ.refetch(); roadmapQ.refetch(); }} />;
  }

  const dash = (dashQ.data ?? {}) as AnalyticsData;
  const learn = (learningQ.data ?? {}) as AnalyticsData;
  const road = (roadmapQ.data ?? {}) as AnalyticsData;
  const weekly = asArray<Record<string, unknown>>(dash.weekly_learning_activity);
  const skillRows = asArray<Record<string, unknown>>((skillsQ.data ?? {}).skills);
  const assessHistory = asArray<Record<string, unknown>>((assessQ.data ?? {}).history);
  const bySkill = asArray<Record<string, unknown>>((assessQ.data ?? {}).results_by_skill);
  const ORDER: Record<string, number> = { unknown: 0, beginner: 1, intermediate: 2, advanced: 3 };

  return (
    <div>
      <PageHeader title="Progress Analytics" subtitle="Computed by the backend from your actual records. Empty states are shown when there is not enough data yet — nothing is estimated or fabricated." />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Completed tasks" value={<span className="tnum">{num(dash.completed_tasks)}</span>} />
        <StatCard label="Pending tasks" value={<span className="tnum">{num(dash.pending_tasks)}</span>} hint={`${num(dash.in_progress_tasks)} in progress`} />
        <StatCard label="Learning progress" value={<span className="tnum">{num(dash.learning_progress_percentage)}%</span>} />
        <StatCard label="Assessment attempts" value={<span className="tnum">{num(dash.assessment_attempts)}</span>} />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <section className="card p-6" aria-labelledby="an-weekly">
          <h2 id="an-weekly" className="mb-3 text-lg font-bold">Weekly learning activity</h2>
          {weekly.length ? (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={weekly}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                  <XAxis dataKey="week_start" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="completed" name="Completed" fill="#166534" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="events" name="Activity events" fill="#A7F3D0" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : <p className="text-sm text-muted">No weekly activity recorded yet.</p>}
        </section>

        <section className="card p-6" aria-labelledby="an-learn">
          <h2 id="an-learn" className="mb-3 text-lg font-bold">Learning hours</h2>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between"><dt className="text-muted">Completed (estimated task hours)</dt><dd className="tnum font-semibold">{num(learn.completed_learning_hours)}h</dd></div>
            <div className="flex justify-between"><dt className="text-muted">Estimated remaining workload</dt><dd className="tnum font-semibold">{num(learn.estimated_remaining_workload_hours)}h</dd></div>
            <div className="flex justify-between"><dt className="text-muted">Weekly planned hours</dt><dd className="tnum font-semibold">{num(learn.weekly_planned_hours)}h</dd></div>
            <div className="flex justify-between"><dt className="text-muted">Completed last 7 days</dt><dd className="tnum font-semibold">{num(learn.completed_hours_last_7_days)}h</dd></div>
          </dl>
          {(learn.insufficient_data as boolean | undefined) === true && <p className="mt-3 text-xs text-muted">Insufficient data: complete roadmap tasks to populate learning analytics.</p>}
        </section>

        <section className="card p-6" aria-labelledby="an-skills">
          <h2 id="an-skills" className="mb-3 text-lg font-bold">Skill proficiency</h2>
          {skillRows.length ? (
            <ul className="space-y-3">
              {skillRows.slice(0, 8).map((s) => {
                const recorded = String(s.recorded_proficiency ?? 'unknown');
                const required = s.required_proficiency ? String(s.required_proficiency) : null;
                return (
                  <li key={String(s.skill_id)}>
                    <div className="flex items-center justify-between text-sm">
                      <span className="font-medium">{String(s.skill_id)}</span>
                      <span className="text-xs text-muted">
                        {recorded}{required ? ` → ${required} required` : ''}
                        {s.is_mastered === true ? ' · mastered' : ''}
                      </span>
                    </div>
                    <div className="mt-1 h-2 overflow-hidden rounded-full bg-border">
                      <div className="h-full bg-primary" style={{ width: `${((ORDER[recorded] ?? 0) / 3) * 100}%` }} />
                    </div>
                  </li>
                );
              })}
            </ul>
          ) : <p className="text-sm text-muted">No skill proficiency recorded yet. Update your profile to see skill analytics.</p>}
          {((skillsQ.data ?? {}).insufficient_data as { skill_gap_changes?: boolean } | undefined)?.skill_gap_changes && <p className="mt-3 text-xs text-muted">Skill-gap trends need at least two assessments.</p>}
        </section>

        <section className="card p-6" aria-labelledby="an-assess">
          <h2 id="an-assess" className="mb-3 text-lg font-bold">Assessment performance</h2>
          {assessHistory.length ? (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={assessHistory.filter((a) => typeof a.percentage === 'number')}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                  <XAxis dataKey="skill_id" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v: unknown) => [`${v}%`, 'Observed score']} />
                  <Line type="monotone" dataKey="percentage" stroke="#166534" strokeWidth={2} dot />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : <p className="text-sm text-muted">No scored assessments yet.</p>}
          {bySkill.length > 0 && (
            <ul className="mt-3 space-y-1 text-sm text-muted">
              {bySkill.map((s) => (
                <li key={String(s.skill_id)}>
                  <span className="font-medium text-ink">{String(s.skill_id)}</span> —{' '}
                  <span className="tnum">{num(s.attempts)}</span> attempt(s), latest{' '}
                  <span className="tnum">{typeof s.latest_percentage === 'number' ? `${s.latest_percentage}%` : 'n/a'}</span>
                  {s.insufficient_data_for_trend === true ? ' · trend needs ≥2 attempts' : <> · change <span className="tnum">{num(s.improvement_percentage_points)} pts</span></>}
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card p-6 lg:col-span-2" aria-labelledby="an-road">
          <h2 id="an-road" className="mb-3 text-lg font-bold">Roadmap analytics</h2>
          {(road.insufficient_data as boolean | undefined) === true ? (
            <p className="text-sm text-muted">No roadmap yet. Generate one from the Learning Roadmap page.</p>
          ) : (
            <div className="grid gap-4 sm:grid-cols-3">
              <StatCard label="Completion" value={<span className="tnum">{num(road.completion_percentage)}%</span>} />
              <StatCard label="Milestones" value={<span className="tnum">{num(road.completed_milestones)}/{num(road.total_milestones)}</span>} />
              <StatCard label="Remaining workload" value={<span className="tnum">{num(road.estimated_remaining_hours)}h</span>} hint={typeof road.estimated_remaining_weeks === 'number' ? `≈ ${road.estimated_remaining_weeks} weeks at stated pace (estimate)` : 'Set weekly hours in profile'} />
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
