import { useEffect, useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { Plus, Trash2 } from 'lucide-react';
import { profileApi } from '../services/api/profileApi';
import { careerApi } from '../services/api/careerApi';
import { ApiError } from '../services/api/client';
import { Button, EmptyState, ErrorState, Field, Input, LoadingState, PageHeader, ProgressBar, Select } from '../components/common';
import type { Profile } from '../types/api';

const LEVELS = ['', 'beginner', 'intermediate', 'advanced', 'unknown'];
const splitList = (value: string) => value.split(',').map((s) => s.trim()).filter(Boolean);
const joinList = (value: string[] | undefined) => (value ?? []).join(', ');

interface ProjectRow { title: string; description: string; technologies: string; link: string }

function ProfileForm({ onboarding = false }: { onboarding?: boolean }) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const profileQuery = useQuery({ queryKey: ['profile'], queryFn: profileApi.get });
  const completionQuery = useQuery({ queryKey: ['profile-completion'], queryFn: profileApi.completion });
  const skillsQuery = useQuery({ queryKey: ['skills'], queryFn: careerApi.listSkills });
  const careersQuery = useQuery({ queryKey: ['careers'], queryFn: careerApi.listCareers });

  const [form, setForm] = useState({
    full_name: '', college: '', academic_branch: '', current_year: '', education_level: '',
    programming_languages: '', technical_skills: '', tools_and_frameworks: '', certifications: '',
    interests: '', career_preferences: '', completed_courses: '', learning_goals: '',
    target_career: '', preferred_learning_path: '', learning_preferences: '', available_hours_per_week: '0',
  });
  const [proficiency, setProficiency] = useState<Record<string, string>>({});
  const [projects, setProjects] = useState<ProjectRow[]>([]);
  const [customSkill, setCustomSkill] = useState('');
  const [customLevel, setCustomLevel] = useState('beginner');
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    const p = profileQuery.data;
    if (!p) return;
    setForm({
      full_name: p.full_name ?? '', college: p.college ?? '', academic_branch: p.academic_branch ?? '',
      current_year: p.current_year ? String(p.current_year) : '', education_level: p.education_level ?? '',
      programming_languages: joinList(p.programming_languages), technical_skills: joinList(p.technical_skills),
      tools_and_frameworks: joinList(p.tools_and_frameworks), certifications: joinList(p.certifications),
      interests: joinList(p.interests), career_preferences: joinList(p.career_preferences),
      completed_courses: joinList(p.completed_courses), learning_goals: joinList(p.learning_goals),
      target_career: p.target_career ?? '', preferred_learning_path: p.preferred_learning_path ?? '',
      learning_preferences: p.learning_preferences ?? '', available_hours_per_week: String(p.available_hours_per_week ?? 0),
    });
    setProficiency(p.skill_proficiency ?? {});
    setProjects((p.projects ?? []).map((pr) => ({
      title: pr.title ?? '',
      description: pr.description ?? '',
      technologies: joinList(pr.technologies),
      link: pr.link ?? '',
    })));
  }, [profileQuery.data]);

  const knownSkills = useMemo(() => skillsQuery.data ?? [], [skillsQuery.data]);
  const extraSkills = useMemo(
    () => Object.keys(proficiency).filter((id) => !knownSkills.some((s) => s.skill_id === id)),
    [proficiency, knownSkills],
  );

  const save = useMutation({
    mutationFn: async () => {
      const payload: Record<string, unknown> = {
        full_name: form.full_name || undefined,
        college: form.college || undefined,
        academic_branch: form.academic_branch || undefined,
        education_level: form.education_level || undefined,
        current_year: form.current_year ? Number(form.current_year) : undefined,
        programming_languages: splitList(form.programming_languages),
        technical_skills: splitList(form.technical_skills),
        tools_and_frameworks: splitList(form.tools_and_frameworks),
        certifications: splitList(form.certifications),
        interests: splitList(form.interests),
        career_preferences: splitList(form.career_preferences),
        completed_courses: splitList(form.completed_courses),
        learning_goals: splitList(form.learning_goals),
        target_career: form.target_career || undefined,
        preferred_learning_path: form.preferred_learning_path || undefined,
        learning_preferences: form.learning_preferences || undefined,
        available_hours_per_week: Number(form.available_hours_per_week || 0),
        skill_proficiency: Object.fromEntries(Object.entries(proficiency).filter(([, v]) => v)),
        projects: projects.filter((pr) => pr.title.trim()).map((pr) => ({
          title: pr.title.trim(),
          description: pr.description,
          technologies: splitList(pr.technologies),
          link: pr.link || undefined,
        })),
      };
      return profileApi.patch(payload);
    },
    onSuccess: () => {
      setMessage('Profile saved.');
      queryClient.invalidateQueries({ queryKey: ['profile'] });
      queryClient.invalidateQueries({ queryKey: ['profile-completion'] });
      queryClient.invalidateQueries({ queryKey: ['me'] });
      if (onboarding) navigate('/recommendations');
    },
    onError: (e) => setMessage(e instanceof ApiError ? e.message : 'Could not save profile.'),
  });

  if (profileQuery.isLoading) return <LoadingState />;
  if (profileQuery.error) {
    return <ErrorState message={profileQuery.error instanceof ApiError ? profileQuery.error.message : 'Could not load your profile.'} onRetry={() => profileQuery.refetch()} />;
  }
  const p: Profile | undefined = profileQuery.data;

  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  return (
    <div>
      <PageHeader
        title={onboarding ? 'Complete your profile' : 'My Profile'}
        subtitle="Your skills and preferences drive recommendations, gap analysis and your roadmap. Nothing here is scored by the browser — the backend owns all calculations."
      />
      {completionQuery.data && (
        <div className="card mb-6 p-5">
          <p className="mb-2 text-sm font-semibold">
            Profile completion: <span className="tnum">{completionQuery.data.completion_percentage}%</span>
            <span className="ml-2 font-normal text-muted">
              ({completionQuery.data.completed_fields.length}/{completionQuery.data.total_fields} required fields)
            </span>
          </p>
          <ProgressBar value={completionQuery.data.completion_percentage} />
          {completionQuery.data.missing_fields.length > 0 && (
            <p className="mt-2 text-xs text-muted">Still missing: {completionQuery.data.missing_fields.join(', ').replace(/_/g, ' ')}</p>
          )}
        </div>
      )}
      {message && (
        <p role="status" className="mb-4 rounded-[10px] bg-success px-3 py-2 text-sm font-medium text-green-900">
          {message}
        </p>
      )}

      <form
        className="space-y-6"
        onSubmit={(e) => {
          e.preventDefault();
          setMessage(null);
          save.mutate();
        }}
      >
        <section className="card space-y-4 p-6" aria-labelledby="sec-personal">
          <h2 id="sec-personal" className="text-lg font-bold">Personal & academic</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Full name" htmlFor="full_name"><Input id="full_name" value={form.full_name} onChange={set('full_name')} /></Field>
            <Field label="College" htmlFor="college"><Input id="college" value={form.college} onChange={set('college')} /></Field>
            <Field label="Academic branch" htmlFor="academic_branch"><Input id="academic_branch" value={form.academic_branch} onChange={set('academic_branch')} /></Field>
            <Field label="Current year (1–8)" htmlFor="current_year"><Input id="current_year" type="number" min={1} max={8} value={form.current_year} onChange={set('current_year')} /></Field>
            <Field label="Education level" htmlFor="education_level"><Input id="education_level" value={form.education_level} onChange={set('education_level')} placeholder="e.g. undergrad" /></Field>
            <Field label="Available learning hours / week (0–40)" htmlFor="hours"><Input id="hours" type="number" min={0} max={40} value={form.available_hours_per_week} onChange={set('available_hours_per_week')} /></Field>
          </div>
        </section>

        <section className="card space-y-4 p-6" aria-labelledby="sec-skills">
          <h2 id="sec-skills" className="text-lg font-bold">Technical skills & proficiency</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Programming languages (comma separated)" htmlFor="langs" hint="e.g. Python, JavaScript"><Input id="langs" value={form.programming_languages} onChange={set('programming_languages')} /></Field>
            <Field label="Technical skills (comma separated)" htmlFor="ts"><Input id="ts" value={form.technical_skills} onChange={set('technical_skills')} /></Field>
            <Field label="Tools & frameworks (comma separated)" htmlFor="tools"><Input id="tools" value={form.tools_and_frameworks} onChange={set('tools_and_frameworks')} /></Field>
            <Field label="Certifications (comma separated)" htmlFor="certs"><Input id="certs" value={form.certifications} onChange={set('certifications')} /></Field>
          </div>
          <div>
            <h3 className="mb-2 text-sm font-semibold">Skill proficiency</h3>
            {skillsQuery.isLoading ? (
              <p className="text-sm text-muted">Loading skill catalogue…</p>
            ) : (
              <ul className="grid gap-2 sm:grid-cols-2">
                {knownSkills.map((s) => (
                  <li key={s.skill_id} className="flex items-center justify-between gap-3 rounded-[10px] border border-border px-3 py-2">
                    <span className="text-sm">
                      {s.name} <span className="text-xs text-muted">({s.category})</span>
                    </span>
                    <Select
                      aria-label={`Proficiency for ${s.name}`}
                      className="w-36"
                      value={proficiency[s.skill_id] ?? ''}
                      onChange={(e) => setProficiency((prev) => ({ ...prev, [s.skill_id]: e.target.value }))}
                    >
                      {LEVELS.map((l) => (
                        <option key={l || 'none'} value={l}>{l || 'Not assessed'}</option>
                      ))}
                    </Select>
                  </li>
                ))}
                {extraSkills.map((id) => (
                  <li key={id} className="flex items-center justify-between gap-3 rounded-[10px] border border-border px-3 py-2">
                    <span className="text-sm">{id} <span className="text-xs text-muted">(custom)</span></span>
                    <Select aria-label={`Proficiency for ${id}`} className="w-36" value={proficiency[id] ?? ''} onChange={(e) => setProficiency((prev) => ({ ...prev, [id]: e.target.value }))}>
                      {LEVELS.map((l) => (<option key={l || 'none'} value={l}>{l || 'Not assessed'}</option>))}
                    </Select>
                  </li>
                ))}
              </ul>
            )}
            <div className="mt-3 flex flex-wrap items-end gap-2">
              <Field label="Add another skill id" htmlFor="custom-skill">
                <Input id="custom-skill" value={customSkill} onChange={(e) => setCustomSkill(e.target.value)} placeholder="e.g. git" />
              </Field>
              <Select aria-label="New skill level" value={customLevel} onChange={(e) => setCustomLevel(e.target.value)} className="w-40">
                {LEVELS.filter(Boolean).map((l) => (<option key={l} value={l}>{l}</option>))}
              </Select>
              <Button
                type="button" variant="secondary"
                onClick={() => {
                  const id = customSkill.trim().toLowerCase();
                  if (!id) return;
                  setProficiency((prev) => ({ ...prev, [id]: customLevel }));
                  setCustomSkill('');
                }}
              >
                <Plus className="h-4 w-4" aria-hidden /> Add skill
              </Button>
            </div>
          </div>
        </section>

        <section className="card space-y-4 p-6" aria-labelledby="sec-projects">
          <h2 id="sec-projects" className="text-lg font-bold">Projects</h2>
          {projects.length === 0 && <p className="text-sm text-muted">No projects yet. Add one to strengthen your evidence profile.</p>}
          {projects.map((pr, i) => (
            <div key={i} className="grid gap-3 rounded-[10px] border border-border p-4 sm:grid-cols-2">
              <Field label="Project title"><Input value={pr.title} onChange={(e) => setProjects(projects.map((x, j) => (j === i ? { ...x, title: e.target.value } : x)))} /></Field>
              <Field label="Technologies (comma separated)"><Input value={pr.technologies} onChange={(e) => setProjects(projects.map((x, j) => (j === i ? { ...x, technologies: e.target.value } : x)))} /></Field>
              <Field label="Description"><Input value={pr.description} onChange={(e) => setProjects(projects.map((x, j) => (j === i ? { ...x, description: e.target.value } : x)))} /></Field>
              <Field label="Link (optional, http/https)"><Input value={pr.link} onChange={(e) => setProjects(projects.map((x, j) => (j === i ? { ...x, link: e.target.value } : x)))} /></Field>
              <button type="button" className="justify-self-start text-sm font-medium text-red-700 hover:underline" onClick={() => setProjects(projects.filter((_, j) => j !== i))} aria-label={`Remove project ${pr.title || i + 1}`}>
                <Trash2 className="mr-1 inline h-4 w-4" aria-hidden /> Remove
              </button>
            </div>
          ))}
          <Button type="button" variant="secondary" onClick={() => setProjects([...projects, { title: '', description: '', technologies: '', link: '' }])}>
            <Plus className="h-4 w-4" aria-hidden /> Add project
          </Button>
        </section>

        <section className="card space-y-4 p-6" aria-labelledby="sec-career">
          <h2 id="sec-career" className="text-lg font-bold">Career & learning preferences</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Target career" htmlFor="target">
              <Select id="target" value={form.target_career} onChange={set('target_career')}>
                <option value="">Not set</option>
                {(careersQuery.data ?? []).map((c) => (
                  <option key={c.career_id} value={c.career_id}>{c.title}</option>
                ))}
              </Select>
            </Field>
            <Field label="Preferred learning path" htmlFor="path"><Input id="path" value={form.preferred_learning_path} onChange={set('preferred_learning_path')} placeholder="e.g. project-based" /></Field>
            <Field label="Career preferences (comma separated)" htmlFor="prefs"><Input id="prefs" value={form.career_preferences} onChange={set('career_preferences')} /></Field>
            <Field label="Interests (comma separated)" htmlFor="interests"><Input id="interests" value={form.interests} onChange={set('interests')} /></Field>
            <Field label="Completed courses (comma separated)" htmlFor="courses"><Input id="courses" value={form.completed_courses} onChange={set('completed_courses')} /></Field>
            <Field label="Learning goals (comma separated)" htmlFor="goals"><Input id="goals" value={form.learning_goals} onChange={set('learning_goals')} /></Field>
            <Field label="Learning preferences" htmlFor="learnpref"><Input id="learnpref" value={form.learning_preferences} onChange={set('learning_preferences')} placeholder="e.g. practical, project-based" /></Field>
          </div>
          {p && <p className="text-xs text-muted">Account email: {p.email} (managed at registration, not editable here).</p>}
        </section>

        <div className="flex flex-wrap gap-3">
          <Button type="submit" loading={save.isPending}>{onboarding ? 'Save & continue to recommendations' : 'Save profile'}</Button>
          {onboarding && (
            <Button type="button" variant="secondary" onClick={() => navigate('/dashboard')}>Skip for now</Button>
          )}
        </div>
      </form>
    </div>
  );
}

export function ProfilePage() {
  return <ProfileForm />;
}

export function OnboardingPage() {
  return <ProfileForm onboarding />;
}

export function SettingsPagePlaceholder() {
  return <EmptyState title="Settings" message="Account details are shown on the Settings page." />;
}
