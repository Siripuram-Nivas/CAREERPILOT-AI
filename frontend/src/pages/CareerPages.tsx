import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, useNavigate } from 'react-router-dom';
import { Compass, Search, Sparkles } from 'lucide-react';
import { careerApi } from '../services/api/careerApi';
import { recommendationApi } from '../services/api/recommendationApi';
import { Badge, Button, Dialog, EmptyState, ErrorState, Input, LoadingState, PageHeader, ProgressBar } from '../components/common';
import { ApiError } from '../services/api/client';
import { useAuth } from '../context/AuthContext';
import type { CareerDetail, CareerSummary, Recommendation } from '../types/api';

/* ---------------- Career Discovery ---------------- */

export function CareerDiscoveryPage() {
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<CareerDetail | null>(null);
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const navigate = useNavigate();
  const careersQ = useQuery({ queryKey: ['careers'], queryFn: careerApi.listCareers });
  const detailQ = useQuery({
    queryKey: ['career', selected?.career_id],
    queryFn: () => careerApi.getCareer(selected!.career_id),
    enabled: !!selected,
  });
  const compareQ = useQuery({
    queryKey: ['careers-compare', compareIds.join(',')],
    queryFn: async () => Promise.all(compareIds.map((id) => careerApi.getCareer(id))),
    enabled: compareIds.length === 2,
  });

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return (careersQ.data ?? []).filter((c) => !q || c.title.toLowerCase().includes(q) || c.description.toLowerCase().includes(q));
  }, [careersQ.data, search]);

  const toggleCompare = (id: string) =>
    setCompareIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : prev.length >= 2 ? [prev[1], id] : [...prev, id]));

  if (careersQ.isLoading) return <LoadingState label="Loading careers" />;
  if (careersQ.error) return <ErrorState message="Could not load careers from the backend." onRetry={() => careersQ.refetch()} />;

  return (
    <div>
      <PageHeader title="Career Discovery" subtitle="Explore the supported career pathways from the CareerPilot knowledge base. Scores and requirements come from the backend." />
      <div className="relative mb-6 max-w-md">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" aria-hidden />
        <Input aria-label="Search careers" placeholder="Search careers…" className="pl-9" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>

      {filtered.length === 0 ? (
        <EmptyState title="No careers match your search" message="Try a different search term." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((career: CareerSummary) => (
            <article key={career.career_id} className="card flex flex-col p-6">
              <div className="mb-2 flex items-center justify-between">
                <Compass className="h-5 w-5 text-primary" aria-hidden />
                {career.is_demonstration_data && <Badge tone="accent">Demonstration data</Badge>}
              </div>
              <h2 className="text-lg font-bold">{career.title}</h2>
              <p className="mt-2 flex-1 text-sm text-muted">{career.description || 'No description provided by the backend.'}</p>
              <p className="mt-3 text-xs font-medium text-muted">
                <span className="tnum">{career.required_skill_count}</span> required skills
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                <Button type="button" onClick={() => setSelected(career as CareerDetail)}>View details</Button>
                <Button type="button" variant="secondary" onClick={() => navigate('/recommendations', { state: { careerId: career.career_id } })}>
                  <Sparkles className="h-4 w-4" aria-hidden /> Explore match
                </Button>
                <label className="inline-flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={compareIds.includes(career.career_id)} onChange={() => toggleCompare(career.career_id)} className="h-4 w-4 accent-[#166534]" />
                  Compare
                </label>
              </div>
            </article>
          ))}
        </div>
      )}

      {compareIds.length === 2 && compareQ.data && (
        <section className="card mt-6 overflow-x-auto p-6" aria-labelledby="compare-h">
          <h2 id="compare-h" className="mb-4 text-lg font-bold">Comparing {compareQ.data[0].title} vs {compareQ.data[1].title}</h2>
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-border text-muted">
                <th className="py-2 pr-4 font-medium">Required skill</th>
                <th className="py-2 pr-4 font-medium">{compareQ.data[0].title}</th>
                <th className="py-2 font-medium">{compareQ.data[1].title}</th>
              </tr>
            </thead>
            <tbody>
              {Array.from(new Set([...(compareQ.data[0].required_skills ?? []), ...(compareQ.data[1].required_skills ?? [])].map((s) => s.skill_id))).sort().map((sid) => {
                const a = compareQ.data![0].required_skills.find((s) => s.skill_id === sid);
                const b = compareQ.data![1].required_skills.find((s) => s.skill_id === sid);
                return (
                  <tr key={sid} className="border-b border-border/60">
                    <td className="py-2 pr-4 font-medium">{a?.name || b?.name || sid}</td>
                    <td className="py-2 pr-4">{a ? `${a.required_proficiency} (weight ${a.weight})` : '—'}</td>
                    <td className="py-2">{b ? `${b.required_proficiency} (weight ${b.weight})` : '—'}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </section>
      )}

      <Dialog open={!!selected} title={detailQ.data?.title ?? selected?.title ?? 'Career details'} onClose={() => setSelected(null)}>
        {detailQ.isLoading ? (
          <p className="text-sm text-muted">Loading career details…</p>
        ) : detailQ.error ? (
          <p role="alert" className="text-sm font-medium text-red-700">Could not load details for this career.</p>
        ) : detailQ.data ? (
          <div className="space-y-4 text-sm">
            <p className="text-muted">{detailQ.data.description}</p>
            <div>
              <h3 className="mb-2 font-semibold">Required skills</h3>
              <ul className="space-y-1.5">
                {detailQ.data.required_skills.map((s) => (
                  <li key={s.skill_id} className="flex flex-wrap items-center gap-2">
                    <span className="font-medium">{s.name || s.skill_id}</span>
                    <Badge tone="neutral">{s.required_proficiency}</Badge>
                    <span className="text-xs text-muted">weight <span className="tnum">{s.weight}</span></span>
                    {s.prerequisites.length > 0 && <span className="text-xs text-muted">needs: {s.prerequisites.join(', ')}</span>}
                  </li>
                ))}
              </ul>
            </div>
            {detailQ.data.learning_tasks.length > 0 && (
              <div>
                <h3 className="mb-2 font-semibold">Learning path outline</h3>
                <ol className="list-decimal space-y-1 pl-5 text-muted">
                  {detailQ.data.learning_tasks.map((t) => (
                    <li key={t.task_id}>{t.title}{t.estimated_hours ? <span> · <span className="tnum">{t.estimated_hours}h</span></span> : null}</li>
                  ))}
                </ol>
              </div>
            )}
            {detailQ.data.suggested_projects.length > 0 && (
              <div>
                <h3 className="mb-2 font-semibold">Suggested projects</h3>
                <ul className="list-disc space-y-1 pl-5 text-muted">
                  {detailQ.data.suggested_projects.map((p) => <li key={p}>{p}</li>)}
                </ul>
              </div>
            )}
            <Button type="button" onClick={() => navigate('/roadmap', { state: { careerId: detailQ.data!.career_id } })}>
              Build roadmap for this career
            </Button>
          </div>
        ) : null}
      </Dialog>
    </div>
  );
}

/* ---------------- AI Recommendations ---------------- */

function BreakdownBars({ rec }: { rec: Recommendation }) {
  const entries = Object.entries(rec.score_breakdown ?? {});
  if (!entries.length) return null;
  return (
    <div className="space-y-2" aria-label="Score breakdown from backend">
      {entries.map(([name, c]) => (
        <div key={name}>
          <div className="flex justify-between text-xs">
            <span className="font-medium capitalize">{name}</span>
            <span><span className="tnum font-semibold">{c.score}%</span> <span className="text-muted">(backend weight used <span className="tnum">{Math.round((c.weight_used ?? 0) * 100)}%</span>)</span></span>
          </div>
          <ProgressBar value={c.score} label={`${name} component score`} />
          {c.matched_details?.map((d, i) => (
            <p key={i} className="mt-1 text-xs text-muted">
              Evidence “{d.evidence_entry}” → {d.normalized_skill} ({d.matching_rule}, {d.exactness})
            </p>
          ))}
        </div>
      ))}
    </div>
  );
}

export function RecommendationsPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [expanded, setExpanded] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const historyQ = useQuery({ queryKey: ['recommendations-history'], queryFn: recommendationApi.history, enabled: !!user });
  const generate = useMutation({
    mutationFn: () => recommendationApi.generate({}),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ['recommendations-history'] });
    },
    onError: (e) => setError(e instanceof ApiError ? e.message : 'Could not generate recommendations.'),
  });

  const recommendations: Recommendation[] = generate.data?.recommendations ?? [];
  const shownFromHistory = !generate.data && (historyQ.data ?? []).length > 0;
  const historyTop = historyQ.data?.[0];

  return (
    <div>
      <PageHeader
        title="AI Recommendations"
        subtitle="Ranked by the backend compatibility engine (skill readiness, stated preference and profile evidence). Scores are never recalculated in the browser."
        actions={<Button type="button" onClick={() => generate.mutate()} loading={generate.isPending}>Generate recommendations</Button>}
      />
      {error && <p role="alert" className="mb-4 rounded-[10px] bg-error px-3 py-2 text-sm font-medium text-red-800">{error}</p>}

      {generate.isPending && <p role="status" className="mb-4 text-sm text-muted">Analyzing your profile against career requirements…</p>}

      {recommendations.length > 0 ? (
        <div className="space-y-4">
          {generate.data && (
            <p className="text-sm text-muted">
              Analysis <span className="font-mono text-xs">{generate.data.analysis_id}</span> · algorithm {generate.data.algorithm_version}
            </p>
          )}
          {recommendations.map((rec, idx) => (
            <article key={rec.career_id} className="card p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-lg font-bold">#{idx + 1} · {rec.career_title}</h2>
                  <p className="mt-1 text-sm text-muted">{rec.explanation}</p>
                </div>
                <div className="text-right">
                  <p className="tnum text-2xl font-bold text-primary">{rec.compatibility_score}%</p>
                  <p className="text-xs text-muted">compatibility (skill readiness <span className="tnum">{rec.skill_score}%</span>)</p>
                </div>
              </div>
              <div className="mt-4 grid gap-4 md:grid-cols-3">
                <div>
                  <h3 className="mb-1 text-sm font-semibold text-green-900">Matched skills</h3>
                  {rec.matched_skills.length ? rec.matched_skills.map((s) => <Badge key={s} tone="success"><span className="mr-1">{s}</span></Badge>) : <p className="text-sm text-muted">None confirmed yet</p>}
                </div>
                <div>
                  <h3 className="mb-1 text-sm font-semibold text-amber-900">Missing skills</h3>
                  {rec.missing_skills.length ? rec.missing_skills.map((s) => <Badge key={s} tone="warning"><span className="mr-1">{s}</span></Badge>) : <p className="text-sm text-muted">None missing</p>}
                </div>
                <div>
                  <h3 className="mb-1 text-sm font-semibold">Priority gaps</h3>
                  <p className="text-sm text-muted">{rec.top_priority_gaps.length ? rec.top_priority_gaps.join(', ') : 'No priority gaps'}</p>
                </div>
              </div>
              <button
                type="button"
                className="mt-4 text-sm font-semibold text-primary hover:underline"
                aria-expanded={expanded === rec.career_id}
                onClick={() => setExpanded(expanded === rec.career_id ? null : rec.career_id)}
              >
                Why was this career recommended? {expanded === rec.career_id ? '▲' : '▼'}
              </button>
              {expanded === rec.career_id && (
                <div className="mt-3 space-y-3 rounded-[10px] bg-bg p-4">
                  <BreakdownBars rec={rec} />
                  <ul className="list-disc space-y-1 pl-5 text-sm text-muted">
                    {rec.explanation_factors.map((f) => <li key={f}>{f}</li>)}
                  </ul>
                  <p className="text-sm">
                    <span className="font-semibold">Next step:</span>{' '}
                    {rec.top_priority_gaps.length
                      ? <>start with <span className="font-semibold">{rec.top_priority_gaps[0]}</span> (see Skill Gap Analysis), then generate a roadmap.</>
                      : 'your confirmed skills already meet this career’s requirements — try an assessment to validate proficiency.'}
                  </p>
                </div>
              )}
              <div className="mt-4 flex flex-wrap gap-2">
                <Link to="/skill-gaps" state={{ careerId: rec.career_id }} className="rounded-[10px] bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-dark">View skill gaps</Link>
                <Link to="/roadmap" state={{ careerId: rec.career_id }} className="rounded-[10px] border border-border bg-white px-4 py-2 text-sm font-semibold hover:bg-bg">Build roadmap</Link>
              </div>
            </article>
          ))}
        </div>
      ) : !generate.isPending ? (
        <EmptyState
          title={shownFromHistory ? 'Latest saved recommendation' : 'No recommendations generated yet'}
          message={
            shownFromHistory && historyTop
              ? `${historyTop.career_title} — compatibility ${historyTop.compatibility_score}% (from history). Generate fresh recommendations after updating your skills.`
              : 'Generate recommendations to compare your confirmed skills against each career pathway.'
          }
        />
      ) : null}

      <section className="card mt-6 p-6" aria-labelledby="rec-history">
        <h2 id="rec-history" className="mb-3 text-lg font-bold">Recommendation history</h2>
        {historyQ.isLoading ? (
          <p className="text-sm text-muted">Loading history…</p>
        ) : historyQ.error ? (
          <p role="alert" className="text-sm text-red-700">Could not load recommendation history.</p>
        ) : (historyQ.data ?? []).length === 0 ? (
          <p className="text-sm text-muted">No previous recommendation runs stored.</p>
        ) : (
          <ul className="divide-y divide-border text-sm">
            {historyQ.data!.slice(0, 10).map((h, i) => (
              <li key={`${h.analysis_id}-${h.career_id}`} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <span className="font-medium">{h.career_title}</span>
                <span className="text-muted">
                  compatibility <span className="tnum font-semibold text-ink">{h.compatibility_score}%</span>
                  {h.created_at ? <> · {new Date(h.created_at).toLocaleDateString()}</> : null}
                </span>
                <span className="sr-only">Entry {i + 1}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
