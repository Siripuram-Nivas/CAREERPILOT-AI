import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { BookOpenCheck, ClipboardList, Compass, Sparkles, Target } from 'lucide-react';
import { analyticsApi } from '../services/api/analyticsApi';
import { profileApi } from '../services/api/profileApi';
import { roadmapApi } from '../services/api/roadmapApi';
import { recommendationApi } from '../services/api/recommendationApi';
import { assessmentApi } from '../services/api/assessmentApi';
import { careerApi } from '../services/api/careerApi';
import { Badge, EmptyState, ErrorState, LoadingState, PageHeader, ProgressBar, StatCard } from '../components/common';
import { useAuth } from '../context/AuthContext';
import type { AnalyticsData } from '../types/api';

const num = (v: unknown) => (typeof v === 'number' ? v : 0);
const str = (v: unknown) => (typeof v === 'string' ? v : '');

export default function DashboardPage() {
  const { user } = useAuth();
  const profileQ = useQuery({ queryKey: ['profile'], queryFn: profileApi.get });
  const completionQ = useQuery({ queryKey: ['profile-completion'], queryFn: profileApi.completion });
  const dashQ = useQuery({ queryKey: ['analytics-dashboard'], queryFn: analyticsApi.dashboard });
  const roadmapQ = useQuery({ queryKey: ['roadmap-current'], queryFn: roadmapApi.current });
  const historyQ = useQuery({ queryKey: ['recommendations-history'], queryFn: recommendationApi.history });
  const assessQ = useQuery({ queryKey: ['assessment-history'], queryFn: assessmentApi.history });
  const careersQ = useQuery({ queryKey: ['careers'], queryFn: careerApi.listCareers });

  const loading = profileQ.isLoading || dashQ.isLoading;
  if (loading) return <LoadingState label="Loading your dashboard" />;
  if (profileQ.error || dashQ.error) {
    return (
      <ErrorState
        message="We could not load your dashboard data. Check that the backend is running, then retry."
        onRetry={() => {
          profileQ.refetch();
          dashQ.refetch();
        }}
      />
    );
  }

  const profile = profileQ.data;
  const dash = (dashQ.data ?? {}) as AnalyticsData;
  const firstName = (user?.full_name ?? profile?.full_name ?? 'Student').split(' ')[0];
  const targetTitle =
    careersQ.data?.find((c) => c.career_id === profile?.target_career)?.title ?? profile?.target_career ?? null;
  const latestHistory = historyQ.data?.[0];
  const roadmap = roadmapQ.data;
  const nextTaskTitle = roadmap?.tasks.find((t) => roadmap.next_task_ids.includes(t.task_id))?.title;
  const weekly = (Array.isArray(dash.weekly_learning_activity) ? dash.weekly_learning_activity : []) as Array<Record<string, unknown>>;
  const recentAssessment = assessQ.data?.[0];

  return (
    <div>
      <PageHeader
        title={`Welcome back, ${firstName}`}
        subtitle={
          targetTitle
            ? `Your target career is ${targetTitle}.`
            : 'Set a target career in your profile to personalize recommendations and roadmaps.'
        }
        actions={<Link to="/profile" className="inline-flex items-center rounded-[10px] bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-dark">Update profile</Link>}
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Completed tasks" value={<span className="tnum">{num(dash.completed_tasks)}</span>} icon={<BookOpenCheck className="h-5 w-5" aria-hidden />} />
        <StatCard label="Pending tasks" value={<span className="tnum">{num(dash.pending_tasks)}</span>} hint={roadmap ? `${roadmap.total_tasks} tasks in current roadmap` : 'No active roadmap'} icon={<ClipboardList className="h-5 w-5" aria-hidden />} />
        <StatCard label="Assessment attempts" value={<span className="tnum">{num(dash.assessment_attempts)}</span>} hint={recentAssessment?.skill_id ? `Latest: ${recentAssessment.skill_id}` : undefined} icon={<Target className="h-5 w-5" aria-hidden />} />
        <StatCard
          label="Profile completion"
          value={<span className="tnum">{completionQ.data?.completion_percentage ?? 0}%</span>}
          hint={completionQ.data && !completionQ.data.is_complete ? `${completionQ.data.missing_fields.length} required fields missing` : 'Complete'}
          icon={<Compass className="h-5 w-5" aria-hidden />}
        />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <section className="card p-6" aria-labelledby="dash-rec">
          <div className="mb-3 flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-primary" aria-hidden />
            <h2 id="dash-rec" className="text-lg font-bold">Top career recommendation</h2>
          </div>
          {latestHistory ? (
            <div>
              <p className="font-semibold">{latestHistory.career_title}</p>
              <p className="mt-1 text-sm text-muted">
                Compatibility <span className="tnum font-semibold text-ink">{latestHistory.compatibility_score}%</span>
                {typeof latestHistory.skill_score === 'number' && (
                  <> · skill readiness <span className="tnum">{latestHistory.skill_score}%</span></>
                )}
              </p>
              <div className="mt-3">
                <ProgressBar value={latestHistory.compatibility_score} label="Backend compatibility score" />
              </div>
              {latestHistory.top_priority_gaps.length > 0 && (
                <p className="mt-3 text-sm text-muted">
                  Top gaps: {latestHistory.top_priority_gaps.slice(0, 3).join(', ')}
                </p>
              )}
              <Link to="/recommendations" className="mt-4 inline-block text-sm font-semibold text-primary hover:underline">
                View full recommendations →
              </Link>
            </div>
          ) : (
            <EmptyState
              title="No recommendations yet"
              message="Generate ranked career recommendations from your current profile skills."
              action={<Link to="/recommendations" className="mt-2 inline-block rounded-[10px] bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-dark">Generate recommendations</Link>}
            />
          )}
        </section>

        <section className="card p-6" aria-labelledby="dash-road">
          <h2 id="dash-road" className="mb-3 text-lg font-bold">Current learning roadmap</h2>
          {roadmap && roadmap.roadmap_id ? (
            <div>
              <p className="font-semibold">{roadmap.roadmap_name}</p>
              <p className="mt-1 text-sm text-muted">
                <span className="tnum">{roadmap.completed_tasks}/{roadmap.total_tasks}</span> tasks complete ·{' '}
                <span className="tnum">{roadmap.completion_percentage}%</span>
              </p>
              <div className="mt-3"><ProgressBar value={roadmap.completion_percentage} label="Roadmap progress" /></div>
              {nextTaskTitle && <p className="mt-3 text-sm">Up next: <span className="font-semibold">{nextTaskTitle}</span></p>}
              <Link to="/roadmap" className="mt-4 inline-block text-sm font-semibold text-primary hover:underline">
                Open roadmap →
              </Link>
            </div>
          ) : (
            <EmptyState
              title="No active roadmap"
              message="Generate a personalized roadmap for a target career to see weekly tasks here."
              action={<Link to="/roadmap" className="mt-2 inline-block rounded-[10px] bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-dark">Build my roadmap</Link>}
            />
          )}
        </section>

        <section className="card p-6" aria-labelledby="dash-week">
          <h2 id="dash-week" className="mb-3 text-lg font-bold">Weekly learning activity</h2>
          {weekly.length ? (
            <ul className="space-y-2">
              {weekly.slice(-4).map((w) => (
                <li key={String(w.week_start)} className="flex items-center justify-between text-sm">
                  <span className="text-muted">Week of {str(w.week_start)}</span>
                  <span>
                    <span className="tnum font-semibold">{num(w.completed)}</span> completed ·{' '}
                    <span className="tnum">{num(w.events)}</span> events
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-muted">No recorded learning activity yet. Completing roadmap tasks will appear here.</p>
          )}
        </section>

        <section className="card p-6" aria-labelledby="dash-assess">
          <h2 id="dash-assess" className="mb-3 text-lg font-bold">Recent assessment</h2>
          {recentAssessment ? (
            <div className="space-y-1 text-sm">
              <p><span className="font-semibold">{recentAssessment.skill_id ?? 'Skill assessment'}</span>{recentAssessment.result ? <Badge tone={recentAssessment.result === 'pass' ? 'success' : 'warning'}><span className="ml-1">{recentAssessment.result}</span></Badge> : null}</p>
              {typeof recentAssessment.percentage === 'number' && <p>Observed score: <span className="tnum font-semibold">{recentAssessment.percentage}%</span></p>}
              {recentAssessment.suggested_proficiency && <p className="text-muted">Suggested proficiency (estimated): {recentAssessment.suggested_proficiency}</p>}
              <Link to="/placement" className="inline-block pt-2 font-semibold text-primary hover:underline">Placement preparation →</Link>
            </div>
          ) : (
            <p className="text-sm text-muted">No assessments yet. Try a skill quiz in Placement Preparation.</p>
          )}
        </section>
      </div>
    </div>
  );
}
