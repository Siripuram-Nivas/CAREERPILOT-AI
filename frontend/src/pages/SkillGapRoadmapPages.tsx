import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, useLocation } from 'react-router-dom';
import { CalendarRange, CheckCircle2, Lock } from 'lucide-react';
import { careerApi } from '../services/api/careerApi';
import { skillGapApi } from '../services/api/skillGapApi';
import { roadmapApi } from '../services/api/roadmapApi';
import { profileApi } from '../services/api/profileApi';
import { ApiError } from '../services/api/client';
import {
  Badge, Button, EmptyState, ErrorState, Field, LoadingState, PageHeader, ProgressBar, Select,
} from '../components/common';
import type { Roadmap, RoadmapTask, SkillGap } from '../types/api';

const ORDER: Record<string, number> = { unknown: 0, beginner: 1, intermediate: 2, advanced: 3 };
const levelNum = (v: string) => ORDER[v] ?? 0;

function severityTone(s: string): 'success' | 'warning' | 'error' | 'neutral' {
  if (s === 'none') return 'success';
  if (s === 'high') return 'error';
  if (s === 'medium') return 'warning';
  return 'neutral';
}

export function SkillGapPage() {
  const location = useLocation();
  const stateCareer = (location.state as { careerId?: string } | null)?.careerId;
  const careersQ = useQuery({ queryKey: ['careers'], queryFn: careerApi.listCareers });
  const skillsQ = useQuery({ queryKey: ['skills'], queryFn: careerApi.listSkills });
  const profileQ = useQuery({ queryKey: ['profile'], queryFn: profileApi.get });
  const [careerId, setCareerId] = useState<string>('');
  const [category, setCategory] = useState<string>('');

  const effectiveCareer = careerId || stateCareer || profileQ.data?.target_career || careersQ.data?.[0]?.career_id || '';

  const gapsQ = useQuery({
    queryKey: ['skill-gaps', effectiveCareer],
    queryFn: () => skillGapApi.analyze(effectiveCareer),
    enabled: !!effectiveCareer,
  });

  const categoryBySkill = useMemo(
    () => Object.fromEntries((skillsQ.data ?? []).map((s) => [s.skill_id, s.category])),
    [skillsQ.data],
  );
  const categories = useMemo(
    () => Array.from(new Set((skillsQ.data ?? []).map((s) => s.category).filter(Boolean))).sort(),
    [skillsQ.data],
  );

  const gaps: SkillGap[] = gapsQ.data?.gaps ?? [];
  const filtered = category ? gaps.filter((g) => (categoryBySkill[g.skill_id] ?? '') === category) : gaps;
  const priority = [...filtered].filter((g) => !g.is_met).sort((a, b) => b.priority_score - a.priority_score);

  return (
    <div>
      <PageHeader
        title="Skill Gap Analysis"
        subtitle="Your confirmed proficiency compared with the career's required skills. Unknown means unassessed — it is shown separately from a confirmed beginner level."
      />
      <div className="mb-6 flex flex-wrap gap-3">
        <Field label="Target career" htmlFor="gap-career">
          <Select id="gap-career" className="w-64" value={effectiveCareer} onChange={(e) => setCareerId(e.target.value)} disabled={careersQ.isLoading}>
            {(careersQ.data ?? []).map((c) => (
              <option key={c.career_id} value={c.career_id}>{c.title}</option>
            ))}
          </Select>
        </Field>
        <Field label="Skill category" htmlFor="gap-cat">
          <Select id="gap-cat" className="w-48" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All categories</option>
            {categories.map((c) => (<option key={c} value={c}>{c}</option>))}
          </Select>
        </Field>
      </div>

      {gapsQ.isLoading ? (
        <LoadingState label="Analyzing skill gaps" />
      ) : gapsQ.error ? (
        <ErrorState
          message={gapsQ.error instanceof ApiError ? gapsQ.error.message : 'Skill-gap analysis failed.'}
          onRetry={() => gapsQ.refetch()}
        />
      ) : gaps.length === 0 ? (
        <EmptyState title="No gap data" message="Select a career with required skills to see your comparison." />
      ) : (
        <>
          <div className="mb-6 grid gap-4 sm:grid-cols-4">
            <div className="card p-4 text-center"><p className="tnum text-2xl font-bold">{gapsQ.data!.summary.total_skills}</p><p className="text-xs text-muted">Required skills</p></div>
            <div className="card p-4 text-center"><p className="tnum text-2xl font-bold text-green-800">{gapsQ.data!.summary.skills_met}</p><p className="text-xs text-muted">Met</p></div>
            <div className="card p-4 text-center"><p className="tnum text-2xl font-bold text-amber-800">{gapsQ.data!.summary.skills_with_gaps}</p><p className="text-xs text-muted">With gaps</p></div>
            <div className="card p-4 text-center"><p className="tnum text-2xl font-bold">{gapsQ.data!.summary.skills_unknown}</p><p className="text-xs text-muted">Not assessed</p></div>
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <section className="card p-6 lg:col-span-2" aria-labelledby="gap-bars">
              <h2 id="gap-bars" className="mb-4 text-lg font-bold">Skill comparison</h2>
              <ul className="space-y-4">
                {filtered.map((g) => (
                  <li key={g.skill_id}>
                    <div className="mb-1 flex flex-wrap items-center gap-2 text-sm">
                      <span className="font-semibold">{g.name}</span>
                      <Badge tone={severityTone(g.severity)}>{g.is_met ? 'Met' : g.severity}</Badge>
                      <span className="text-xs text-muted">
                        {g.current_proficiency} → {g.required_proficiency} · weight <span className="tnum">{g.weight}</span>
                        {g.downstream_count > 0 && <> · unlocks <span className="tnum">{g.downstream_count}</span> skill(s)</>}
                      </span>
                    </div>
                    <div className="grid grid-cols-2 gap-2" aria-hidden>
                      <div>
                        <div className="h-2.5 overflow-hidden rounded-full bg-border">
                          <div className={`h-full ${g.current_proficiency === 'unknown' ? 'bg-muted/50' : 'bg-primary'}`} style={{ width: `${(levelNum(g.current_proficiency) / 3) * 100}%` }} />
                        </div>
                        <p className="mt-0.5 text-[11px] text-muted">You: {g.current_proficiency}</p>
                      </div>
                      <div>
                        <div className="h-2.5 overflow-hidden rounded-full bg-border">
                          <div className="h-full bg-ink/70" style={{ width: `${(levelNum(g.required_proficiency) / 3) * 100}%` }} />
                        </div>
                        <p className="mt-0.5 text-[11px] text-muted">Required: {g.required_proficiency}</p>
                      </div>
                    </div>
                    {g.recommended_learning_task && !g.is_met && (
                      <p className="mt-1 text-xs text-muted">Next: {g.recommended_learning_task}</p>
                    )}
                  </li>
                ))}
              </ul>
              {filtered.length === 0 && <p className="text-sm text-muted">No skills in this category for this career.</p>}
            </section>

            <aside className="card h-fit p-6" aria-labelledby="gap-priority">
              <h2 id="gap-priority" className="mb-3 text-lg font-bold">Priority skills</h2>
              {priority.length === 0 ? (
                <p className="text-sm text-muted">All required skills are met. Consider an assessment to validate proficiency.</p>
              ) : (
                <ol className="space-y-3">
                  {priority.slice(0, 6).map((g, i) => (
                    <li key={g.skill_id} className="rounded-[10px] border border-border p-3">
                      <p className="text-sm font-semibold">{i + 1}. {g.name} <Badge tone={severityTone(g.severity)}>{g.severity}</Badge></p>
                      <p className="tnum mt-1 text-xs text-muted">priority score {g.priority_score} · gap {g.gap_levels} level(s)</p>
                      {g.recommended_learning_task && <p className="mt-1 text-xs text-muted">{g.recommended_learning_task}</p>}
                    </li>
                  ))}
                </ol>
              )}
              <Link to="/roadmap" state={{ careerId: effectiveCareer }} className="mt-4 inline-block rounded-[10px] bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-dark">
                Build roadmap →
              </Link>
            </aside>
          </div>
        </>
      )}
    </div>
  );
}

/* ---------------- Roadmap ---------------- */

export function RoadmapTaskCard({ task, blocked, onToggle, toggling }: {
  task: RoadmapTask;
  blocked: boolean;
  onToggle: (task: RoadmapTask) => void;
  toggling: boolean;
}) {
  const done = task.completion_status === 'complete';
  return (
    <li className={`rounded-[10px] border p-4 ${done ? 'border-green-200 bg-success/40' : 'border-border bg-white'}`}>
      <div className="flex items-start gap-3">
        <input
          type="checkbox"
          aria-label={done ? `Mark ${task.title} incomplete` : `Mark ${task.title} complete`}
          className="mt-1 h-4 w-4 shrink-0 accent-[#166534]"
          checked={done}
          disabled={toggling}
          onChange={() => onToggle(task)}
        />
        <div className="min-w-0 flex-1">
          <p className={`text-sm font-semibold ${done ? 'line-through opacity-70' : ''}`}>{task.title}</p>
          <p className="mt-1 text-sm text-muted">{task.description}</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {task.task_kind && <Badge tone="accent">{task.task_kind.replace(/_/g, ' ')}</Badge>}
            {task.required_proficiency && <Badge tone="neutral">target: {task.required_proficiency}</Badge>}
            {typeof task.estimated_hours === 'number' && <Badge tone="neutral"><span className="tnum">{task.estimated_hours}h</span></Badge>}
            {blocked && !done && (
              <Badge tone="warning"><Lock className="mr-1 h-3 w-3" aria-hidden /> blocked by prerequisites</Badge>
            )}
            {done && <Badge tone="success"><CheckCircle2 className="mr-1 h-3 w-3" aria-hidden /> complete</Badge>}
          </div>
          {task.prerequisite_task_ids.length > 0 && (
            <p className="mt-1 text-xs text-muted">After: {task.prerequisite_task_ids.join(', ')}</p>
          )}
          {blocked && !done && (
            <p className="mt-1 text-xs font-medium text-amber-800">
              Complete its prerequisites first — the backend validates task order.
            </p>
          )}
          {task.learning_objectives && task.learning_objectives.length > 0 && (
            <ul className="mt-2 list-disc space-y-0.5 pl-5 text-xs text-muted">
              {task.learning_objectives.map((o) => <li key={o}>{o}</li>)}
            </ul>
          )}
        </div>
      </div>
    </li>
  );
}

export function RoadmapPage() {
  const location = useLocation();
  const stateCareer = (location.state as { careerId?: string } | null)?.careerId;
  const queryClient = useQueryClient();
  const careersQ = useQuery({ queryKey: ['careers'], queryFn: careerApi.listCareers });
  const profileQ = useQuery({ queryKey: ['profile'], queryFn: profileApi.get });
  const currentQ = useQuery({ queryKey: ['roadmap-current'], queryFn: roadmapApi.current });
  const [careerId, setCareerId] = useState('');
  const [hours, setHours] = useState('');
  const [error, setError] = useState<string | null>(null);

  const effectiveCareer = careerId || stateCareer || profileQ.data?.target_career || careersQ.data?.[0]?.career_id || '';

  const generate = useMutation({
    mutationFn: () => roadmapApi.generate(effectiveCareer, hours ? Number(hours) : undefined),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ['roadmap-current'] });
      queryClient.invalidateQueries({ queryKey: ['analytics-roadmap'] });
      queryClient.invalidateQueries({ queryKey: ['progress'] });
    },
    onError: (e) => setError(e instanceof ApiError ? e.message : 'Could not generate roadmap.'),
  });

  const toggle = useMutation({
    mutationFn: ({ task }: { task: RoadmapTask }) =>
      roadmapApi.updateTask(task.task_id, task.completion_status === 'complete' ? 'not_started' : 'complete'),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ['roadmap-current'] });
      queryClient.invalidateQueries({ queryKey: ['progress'] });
      queryClient.invalidateQueries({ queryKey: ['analytics-dashboard'] });
    },
    onError: (e) => setError(e instanceof ApiError ? e.message : 'Could not update task. The backend decides task order.'),
  });

  const reschedule = useMutation({
    mutationFn: () => roadmapApi.reschedule(currentQ.data!.roadmap_id, hours ? Number(hours) : undefined),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ['roadmap-current'] });
    },
    onError: (e) => setError(e instanceof ApiError ? e.message : 'Could not reschedule roadmap.'),
  });

  // Prefer the live current-roadmap query (refreshed after mutations) over
  // the generate mutation snapshot, which would otherwise shadow updates.
  const roadmap = currentQ.data?.roadmap_id ? currentQ.data : generate.data ?? currentQ.data;
  const statusById = useMemo(
    () => Object.fromEntries((roadmap?.tasks ?? []).map((t) => [t.task_id, t.completion_status])),
    [roadmap],
  );
  const isBlocked = (task: RoadmapTask) =>
    task.completion_status !== 'complete' &&
    task.prerequisite_task_ids.some((p) => statusById[p] !== 'complete');

  return (
    <div>
      <PageHeader
        title="Learning Roadmap"
        subtitle="Dependency-aware tasks personalized to your current proficiency, allocated into weeks by your available hours. Estimates only — not guaranteed dates."
      />
      <form
        className="card mb-6 flex flex-wrap items-end gap-3 p-5"
        onSubmit={(e) => {
          e.preventDefault();
          if (!effectiveCareer) return;
          generate.mutate();
        }}
      >
        <Field label="Target career" htmlFor="rm-career">
          <Select id="rm-career" className="w-64" value={effectiveCareer} onChange={(e) => setCareerId(e.target.value)} disabled={careersQ.isLoading}>
            {(careersQ.data ?? []).map((c) => (<option key={c.career_id} value={c.career_id}>{c.title}</option>))}
          </Select>
        </Field>
        <Field label="Hours / week (optional)" htmlFor="rm-hours" hint="Defaults to your profile">
          <input id="rm-hours" type="number" min={1} max={40} className="w-40 rounded-[10px] border border-border px-3 py-2 text-sm" value={hours} onChange={(e) => setHours(e.target.value)} />
        </Field>
        <Button type="submit" loading={generate.isPending}>Generate roadmap</Button>
        {roadmap?.roadmap_id && (
          <Button type="button" variant="secondary" loading={reschedule.isPending} onClick={() => reschedule.mutate()}>
            <CalendarRange className="h-4 w-4" aria-hidden /> Recalculate schedule
          </Button>
        )}
      </form>
      {error && <p role="alert" className="mb-4 rounded-[10px] bg-error px-3 py-2 text-sm font-medium text-red-800">{error}</p>}

      {currentQ.isLoading && !generate.data ? (
        <LoadingState label="Loading roadmap" />
      ) : currentQ.error && !generate.data ? (
        <ErrorState message="Could not load your current roadmap." onRetry={() => currentQ.refetch()} />
      ) : !roadmap || !roadmap.roadmap_id ? (
        <EmptyState title="No roadmap yet" message="Generate a roadmap above. Tasks you have already mastered will be skipped automatically." />
      ) : (
        <div className="space-y-6">
          <section className="card p-6" aria-labelledby="rm-summary">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 id="rm-summary" className="text-lg font-bold">{roadmap.roadmap_name}</h2>
                <p className="mt-1 text-sm text-muted">
                  <span className="tnum">{roadmap.completed_tasks}/{roadmap.total_tasks}</span> complete ·{' '}
                  <span className="tnum">{roadmap.completion_percentage}%</span> ·{' '}
                  <span className="tnum">{roadmap.total_estimated_hours}h</span> estimated ·{' '}
                  <span className="tnum">{roadmap.available_hours_per_week}h/week</span>
                </p>
              </div>
              {(Array.isArray(roadmap.warnings) ? (roadmap.warnings as string[]) : []).map((w) => <Badge key={w} tone="warning">{w}</Badge>)}
            </div>
            <div className="mt-4"><ProgressBar value={roadmap.completion_percentage} label="Roadmap completion" /></div>
            {roadmap.already_mastered_tasks.length > 0 && (
              <p className="mt-3 text-sm text-muted">
                Already mastered (skipped): {roadmap.already_mastered_tasks.map((t) => String(t.title ?? t.task_id)).join(', ')}
              </p>
            )}
          </section>

          {roadmap.phases.length > 0 && (
            <section aria-labelledby="rm-phases">
              <h2 id="rm-phases" className="mb-3 text-lg font-bold">Phases & milestones</h2>
              <ol className="relative space-y-4 border-l-2 border-border pl-6">
                {roadmap.phases.map((phase) => (
                  <li key={phase.phase_number}>
                    <p className="font-semibold">{phase.title}</p>
                    <p className="text-sm text-muted">
                      <span className="tnum">{phase.estimated_hours}h</span> · {phase.task_ids.length} task(s)
                      {phase.can_run_in_parallel ? ' · can run in parallel' : ''}
                      {phase.depends_on_phase_numbers.length > 0 && <> · after phase(s) {phase.depends_on_phase_numbers.join(', ')}</>}
                    </p>
                    <MilestoneLine roadmap={roadmap} phaseNumber={phase.phase_number} />
                  </li>
                ))}
              </ol>
            </section>
          )}

          <section aria-labelledby="rm-tasks">
            <h2 id="rm-tasks" className="mb-3 text-lg font-bold">Tasks</h2>
            <ul className="space-y-3">
              {roadmap.tasks.map((task) => (
                <RoadmapTaskCard
                  key={task.task_id}
                  task={task}
                  blocked={isBlocked(task)}
                  toggling={toggle.isPending}
                  onToggle={(t) => toggle.mutate({ task: t })}
                />
              ))}
            </ul>
          </section>

          {roadmap.schedule && (
            <section className="card p-6" aria-labelledby="rm-schedule">
              <h2 id="rm-schedule" className="mb-1 text-lg font-bold">Weekly schedule (estimate)</h2>
              <p className="mb-4 text-sm text-muted">
                {roadmap.schedule.note} Total:{' '}
                <span className="tnum">{roadmap.schedule.total_weeks}</span> week(s) at{' '}
                <span className="tnum">{roadmap.schedule.available_hours_per_week}h</span>/week
                {roadmap.schedule.estimated_finish_week_start && <> · finishing around week of {roadmap.schedule.estimated_finish_week_start}</>}.
              </p>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-border text-muted">
                      <th className="py-2 pr-4 font-medium">Week</th>
                      <th className="py-2 pr-4 font-medium">Tasks</th>
                      <th className="py-2 font-medium">Hours</th>
                    </tr>
                  </thead>
                  <tbody>
                    {roadmap.schedule.weeks.map((w) => {
                      const titleById = Object.fromEntries(roadmap.tasks.map((t) => [t.task_id, t.title]));
                      return (
                        <tr key={w.week_number} className="border-b border-border/60">
                          <td className="py-2 pr-4">Week <span className="tnum">{w.week_number}</span><span className="block text-xs text-muted">{w.week_start_date}</span></td>
                          <td className="py-2 pr-4">{w.task_ids.map((id) => titleById[id] ?? id).join(', ')}</td>
                          <td className="tnum py-2">{w.allocated_hours}/{w.capacity_hours}h</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              {roadmap.schedule.unscheduled_tasks.length > 0 && (
                <p className="mt-3 text-sm font-medium text-amber-800">
                  Unscheduled (dependency cycle): {roadmap.schedule.unscheduled_tasks.map((u) => u.task_id).join(', ')}
                </p>
              )}
            </section>
          )}
        </div>
      )}
    </div>
  );
}

function MilestoneLine({ roadmap, phaseNumber }: { roadmap: Roadmap; phaseNumber: number }) {
  const milestone = roadmap.milestones.find((m) => m.phase_number === phaseNumber);
  if (!milestone) return null;
  const done = milestone.task_ids.every((id) => roadmap.tasks.find((t) => t.task_id === id)?.completion_status === 'complete');
  return (
    <p className="text-xs text-muted">
      Milestone: {milestone.title} {done ? '✓' : ''} — {milestone.criteria.join('; ')}
    </p>
  );
}
