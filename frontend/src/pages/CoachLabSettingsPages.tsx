import { useMemo, useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { Bot, FlaskConical, Info, Send, User } from 'lucide-react';
import { aiCoachApi } from '../services/api/aiCoachApi';
import { aiLabApi } from '../services/api/aiLabApi';
import { careerApi } from '../services/api/careerApi';
import { profileApi } from '../services/api/profileApi';
import { ApiError } from '../services/api/client';
import {
  Badge, Button, EmptyState, ErrorState, Field, Input, LoadingState, PageHeader, Select, Textarea,
} from '../components/common';

interface ChatMsg { role: 'user' | 'assistant'; text: string; sources?: Array<{ title: string; section: string; relevance_score: number }> }

/** Render a coach answer as readable paragraphs/bullets. Technical metadata
 * (retrieval_status, generation_mode, scores) lives in the API response
 * fields for developers — it is never rendered as assistant text. A trailing
 * "Sources: ..." line from older responses is stripped defensively. */
function AssistantText({ text }: { text: string }) {
  const cleaned = text.replace(/\n*Sources\s*:[\s\S]*$/, '').trim();
  const lines = cleaned.split('\n');
  const blocks: React.ReactNode[] = [];
  let bullets: string[] = [];
  const flushBullets = (key: string) => {
    if (bullets.length) {
      blocks.push(
        <ul key={key} className="list-disc space-y-1 pl-5">
          {bullets.map((b, i) => (
            <li key={i}>{b}</li>
          ))}
        </ul>,
      );
      bullets = [];
    }
  };
  lines.forEach((line, i) => {
    const trimmed = line.trim();
    if (!trimmed) {
      flushBullets(`b-${i}`);
      return;
    }
    if (trimmed.startsWith('- ')) {
      bullets.push(trimmed.slice(2));
      return;
    }
    flushBullets(`b-${i}`);
    if (trimmed.startsWith('## ')) {
      blocks.push(
        <p key={i} className="font-semibold">
          {trimmed.slice(3)}
        </p>,
      );
    } else if (trimmed.endsWith(':') && trimmed.length <= 40) {
      blocks.push(
        <p key={i} className="mt-1 font-semibold">
          {trimmed}
        </p>,
      );
    } else {
      blocks.push(<p key={i}>{trimmed}</p>);
    }
  });
  flushBullets('b-end');
  return <div className="space-y-2">{blocks}</div>;
}

/* ---------------- AI Career Coach ---------------- */

const SUGGESTIONS = [
  'Why was this career recommended?',
  'What skills should I learn next?',
  'How can I improve my skill gaps?',
  'Explain my current learning roadmap.',
  'Which prerequisites are incomplete?',
];

export function CareerCoachPage() {
  const profileQ = useQuery({ queryKey: ['profile'], queryFn: profileApi.get });
  const careersQ = useQuery({ queryKey: ['careers'], queryFn: careerApi.listCareers });
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [draft, setDraft] = useState('');
  const [error, setError] = useState<string | null>(null);

  const send = useMutation({
    mutationFn: async (text: string) => {
      // Phase 7: grounded chat — backend retrieves knowledge-base evidence and
      // computes profile facts deterministically; sources are genuine index hits.
      const res = await aiCoachApi.chat(text);
      // Technical metadata (retrieval_status/generation_mode/…) stays in the
      // API response for developers; only the answer text and its sources
      // are shown to the student.
      return { text: res.response, sources: res.sources };
    },
    onSuccess: (res) => {
      setMessages((m) => [...m, { role: 'assistant', text: res.text, sources: res.sources }]);
    },
    onError: (e) => setError(e instanceof ApiError ? e.message : 'The coach could not answer right now.'),
  });

  const ask = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || send.isPending) return;
    setError(null);
    setMessages((m) => [...m, { role: 'user', text: trimmed }]);
    setDraft('');
    send.mutate(trimmed);
  };

  return (
    <div>
      <PageHeader
        title="AI Career Coach"
        subtitle="Profile-aware answers grounded in the CareerPilot knowledge base. Source references below are genuine retrieved documents; when evidence is insufficient the coach says so."
      />
      <div className="card flex h-[70vh] flex-col p-0">
        <div className="flex-1 space-y-4 overflow-y-auto p-5" role="log" aria-label="Coach conversation">
          {messages.length === 0 && (
            <EmptyState
              title="Ask the Career Coach"
              message="Try a suggested question below. Answers are generated from your actual profile by the backend agent."
            />
          )}
          {messages.map((m, i) => (
            <div key={i} className={`flex gap-3 ${m.role === 'user' ? 'flex-row-reverse' : ''}`}>
              <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${m.role === 'user' ? 'bg-accent/60 text-primary' : 'bg-primary text-white'}`} aria-hidden>
                {m.role === 'user' ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
              </span>
              <div className={`max-w-[80%] rounded-[16px] px-4 py-3 text-sm ${m.role === 'user' ? 'bg-bg' : 'bg-success/50'}`}>
                {m.role === 'user' ? (
                  <p className="whitespace-pre-wrap">{m.text}</p>
                ) : (
                  <AssistantText text={m.text} />
                )}
                {m.sources && m.sources.length > 0 && (
                  <div className="mt-3 border-t border-primary/20 pt-2">
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-primary">Sources</p>
                    <ul className="mt-1 list-disc pl-4 text-[11px] text-muted" aria-label="Sources">
                      {Array.from(new Map(m.sources.map((s) => [`${s.title} § ${s.section}`, s])).values()).map((src) => (
                        <li key={`${src.title} § ${src.section}`}>{src.title} § {src.section}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          ))}
          {send.isPending && <p role="status" className="text-sm text-muted">Coach is thinking…</p>}
          {error && <p role="alert" className="text-sm font-medium text-red-700">{error}</p>}
        </div>
        <div className="border-t border-border p-4">
          <div className="mb-3 flex flex-wrap gap-2">
            {SUGGESTIONS.map((s) => (
              <button key={s} type="button" onClick={() => ask(s)} className="rounded-full border border-border bg-white px-3 py-1.5 text-xs font-medium hover:bg-accent/40">
                {s}
              </button>
            ))}
          </div>
          <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); ask(draft); }}>
            <label htmlFor="coach-input" className="sr-only">Ask the career coach</label>
            <Input id="coach-input" value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="Ask about careers, skills, gaps…" />
            <Button type="submit" loading={send.isPending} aria-label="Send message">
              <Send className="h-4 w-4" aria-hidden /> Send
            </Button>
          </form>
        </div>
      </div>
      {careersQ.data && (
        <p className="mt-3 text-xs text-muted">
          Supported pathways: {careersQ.data.map((c) => c.title).join(' · ')}
        </p>
      )}
    </div>
  );
}

/* ---------------- AI Lab ---------------- */

function JsonResult({ data }: { data: unknown }) {
  if (data === undefined) return null;
  return (
    <pre className="mt-3 max-h-72 overflow-auto rounded-[10px] bg-bg p-4 text-xs" tabIndex={0} aria-label="Backend result">
      {JSON.stringify(data, null, 2)}
    </pre>
  );
}

function LabPanel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="card p-6" aria-labelledby={`lab-${title}`}>
      <h2 id={`lab-${title}`} className="mb-4 text-lg font-bold">{title}</h2>
      {children}
    </section>
  );
}

export function AILabPage() {
  const profileQ = useQuery({ queryKey: ['profile'], queryFn: profileApi.get });
  const careersQ = useQuery({ queryKey: ['careers'], queryFn: careerApi.listCareers });
  const skillsQ = useQuery({ queryKey: ['skills'], queryFn: careerApi.listSkills });

  const [bfsStart, setBfsStart] = useState('A');
  const [bfsGoal, setBfsGoal] = useState('D');
  const [bfsGraph, setBfsGraph] = useState('{\n  "A": ["B", "C"],\n  "B": ["D"],\n  "C": ["D"],\n  "D": []\n}');
  const [astarGraph, setAstarGraph] = useState('{\n  "A": [["B", 1], ["C", 2]],\n  "B": [["D", 1]],\n  "C": [["D", 1]],\n  "D": []\n}');
  const [heur, setHeur] = useState('{"A": 3, "B": 2, "C": 1, "D": 0}');
  const [prior, setPrior] = useState('high');
  const [perf, setPerf] = useState('good');
  const [planInit, setPlanInit] = useState({ dsa_completed: false, mock_interview: true, interview_ready: false });
  const [feat, setFeat] = useState({ skill_level: 3, math_preference: 0.5, python_interest: 0.8, project_experience: 2, stats_preference: 0.3 });
  const [parseError, setParseError] = useState<string | null>(null);

  const [board, setBoard] = useState<string[]>(['X', 'X', '', 'O', 'O', '', '', '', '']);
  const [mmPlayer, setMmPlayer] = useState('X');
  const [factsText, setFactsText] = useState('student_knows_html\nstudent_knows_css\nstudent_knows_javascript');
  const [kbSkill, setKbSkill] = useState('react');

  const parseJson = (text: string) => JSON.parse(text) as Record<string, unknown>;

  const bfs = useMutation({ mutationFn: () => aiLabApi.bfs(bfsStart, bfsGoal, parseJson(bfsGraph) as Record<string, string[]>) });
  const astar = useMutation({ mutationFn: () => aiLabApi.astar(bfsStart, bfsGoal, parseJson(astarGraph) as Record<string, Array<[string, number]>>, parseJson(heur) as Record<string, number>) });
  const bayes = useMutation({ mutationFn: () => aiLabApi.bayesian(prior, perf) });
  const minimax = useMutation({
    mutationFn: () => aiLabApi.minimax({ board: board.map((c) => (c === '' ? null : c)), player: mmPlayer }),
  });
  const inference = useMutation({
    mutationFn: () => aiLabApi.inference(factsText.split(/\r?\n/).map((f) => f.trim()).filter(Boolean)),
  });
  const kbPrereq = useMutation({
    mutationFn: () => aiLabApi.knowledgeQuery({ query_type: 'prerequisites', skill_id: kbSkill }),
  });
  const kbMatch = useMutation({
    mutationFn: () => aiLabApi.knowledgeQuery({ query_type: 'career_match', student_profile: (profileQ.data ?? {}) as unknown as Record<string, unknown> }),
  });
  const plan = useMutation({ mutationFn: () => aiLabApi.plan(planInit, { interview_ready: true }) });
  const predict = useMutation({ mutationFn: () => aiLabApi.classifierPredict(feat) });
  const train = useMutation({ mutationFn: () => aiLabApi.classifierTrain() });
  const coach = useMutation({
    mutationFn: () => aiCoachApi.analyze((profileQ.data ?? {}) as unknown as Record<string, unknown>),
  });

  const run = (fn: () => void) => () => {
    setParseError(null);
    try { fn(); } catch { setParseError('Invalid JSON in graph/heuristic input — fix it and retry.'); }
  };
  const anyError = [bfs, astar, bayes, minimax, inference, kbPrereq, kbMatch, plan, predict, train, coach].find((m) => m.error);
  const knowledge = useMemo(() => careersQ.data ?? [], [careersQ.data]);

  return (
    <div>
      <PageHeader
        title="AI Lab"
        subtitle="Live demonstrations of the nine FAI modules. Every result below is executed by the backend — nothing is simulated in the browser."
      />
      {parseError && <p role="alert" className="mb-4 rounded-[10px] bg-error px-3 py-2 text-sm font-medium text-red-800">{parseError}</p>}
      {anyError && (
        <p role="alert" className="mb-4 rounded-[10px] bg-error px-3 py-2 text-sm font-medium text-red-800">
          {anyError.error instanceof ApiError ? anyError.error.message : 'A demonstration failed. Check inputs and retry.'}
        </p>
      )}

      <div className="space-y-6">
        <LabPanel title="Module I — Career Coach Agent">
          <p className="mb-3 text-sm text-muted">Goal: perceive your profile, recommend careers, and suggest next actions. Runs the backend agent on your live profile.</p>
          <Button type="button" loading={coach.isPending} disabled={!profileQ.data} onClick={() => coach.mutate()}>
            Run agent on my profile
          </Button>
          {coach.data && (
            <div className="mt-3 text-sm">
              <p>{coach.data.explanation}</p>
              <ul className="mt-2 space-y-1">
                {coach.data.recommendations.slice(0, 3).map((r) => (
                  <li key={String(r.career_id)}><span className="font-medium">{String(r.career_title)}</span> — <span className="tnum">{String(r.match_score)}%</span></li>
                ))}
              </ul>
            </div>
          )}
          <JsonResult data={coach.data} />
        </LabPanel>

        <LabPanel title="Module II — BFS Search">
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Initial state"><Input value={bfsStart} onChange={(e) => setBfsStart(e.target.value)} /></Field>
            <Field label="Goal state"><Input value={bfsGoal} onChange={(e) => setBfsGoal(e.target.value)} /></Field>
            <div className="sm:col-span-2">
              <Field label="Graph (JSON: node → neighbours)"><Textarea rows={5} value={bfsGraph} onChange={(e) => setBfsGraph(e.target.value)} className="font-mono text-xs" /></Field>
            </div>
          </div>
          <Button type="button" className="mt-3" loading={bfs.isPending} onClick={run(() => bfs.mutate())}>Run BFS</Button>
          {bfs.data && (
            <p className="mt-3 text-sm">
              Path: <span className="font-semibold">{Array.isArray(bfs.data.path) ? (bfs.data.path as string[]).join(' → ') : '—'}</span>
              {' '}· goal reached: {String(bfs.data.goal_reached)} · expanded{' '}
              <span className="tnum">{String(bfs.data.nodes_expanded)}</span> nodes
            </p>
          )}
          <JsonResult data={bfs.data} />
        </LabPanel>

        <LabPanel title="Module III — A* Search">
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <Field label="Weighted graph (JSON: node → [[neighbour, cost], …])"><Textarea rows={5} value={astarGraph} onChange={(e) => setAstarGraph(e.target.value)} className="font-mono text-xs" /></Field>
            </div>
            <Field label="Heuristic (JSON)"><Input value={heur} onChange={(e) => setHeur(e.target.value)} className="font-mono text-xs" /></Field>
          </div>
          <Button type="button" className="mt-3" loading={astar.isPending} onClick={run(() => astar.mutate())}>Run A*</Button>
          {astar.data && (
            <p className="mt-3 text-sm">
              Path: <span className="font-semibold">{Array.isArray(astar.data.path) ? (astar.data.path as string[]).join(' → ') : '—'}</span>
              {' '}· total cost <span className="tnum">{String(astar.data.total_cost)}</span> · optimal: {String(astar.data.optimal)}
            </p>
          )}
          <JsonResult data={astar.data} />
        </LabPanel>

        <LabPanel title="Module IV — Minimax (Tic-Tac-Toe)">
          <p className="mb-3 text-sm text-muted">
            Real minimax with alpha-beta pruning over 3×3 Tic-Tac-Toe. Set the board and player, then run —
            the backend returns the optimal move, its minimax value, and nodes explored.
          </p>
          <div className="grid max-w-xs grid-cols-3 gap-2" role="group" aria-label="Tic-tac-toe board">
            {board.map((cell, i) => (
              <Select
                key={i}
                aria-label={`Board cell ${i + 1}`}
                value={cell}
                onChange={(e) => setBoard(board.map((c, j) => (j === i ? e.target.value : c)))}
              >
                <option value="">·</option>
                <option value="X">X</option>
                <option value="O">O</option>
              </Select>
            ))}
          </div>
          <div className="mt-3 flex flex-wrap items-end gap-3">
            <Field label="Player to move" htmlFor="mm-player">
              <Select id="mm-player" value={mmPlayer} onChange={(e) => setMmPlayer(e.target.value)} className="w-32">
                <option value="X">X</option>
                <option value="O">O</option>
              </Select>
            </Field>
            <Button type="button" loading={minimax.isPending} onClick={() => minimax.mutate()}>Run minimax</Button>
          </div>
          {minimax.data?.description ? <p className="mt-3 text-sm">{String(minimax.data.description)}</p> : null}
          {minimax.data?.best_move ? (
            <p className="mt-1 text-sm text-muted">
              Best move index <span className="tnum font-semibold text-ink">{String((minimax.data.best_move as Record<string, unknown>).index)}</span>{' '}
              (value <span className="tnum">{String(minimax.data.minimax_value)}</span>)
            </p>
          ) : null}
          <JsonResult data={minimax.data} />
        </LabPanel>

        <LabPanel title="Module V — Inference Engine">
          <p className="mb-3 text-sm text-muted">
            Forward chaining over the career-guidance rules. Enter facts (one per line), e.g.
            <code> student_knows_html</code>, <code>student_knows_css</code>, <code>student_knows_javascript</code>,{' '}
            <code>student_knows_python</code>, <code>student_knows_sql</code>, <code>student_knows_statistics</code>,{' '}
            <code>prerequisite_not_met</code>.
          </p>
          <Field label="Facts (one per line)" htmlFor="infer-facts">
            <Textarea id="infer-facts" rows={4} value={factsText} onChange={(e) => setFactsText(e.target.value)} className="font-mono text-xs" />
          </Field>
          <Button type="button" className="mt-3" loading={inference.isPending} onClick={() => inference.mutate()}>Run inference</Button>
          {inference.data && (
            <div className="mt-3 text-sm">
              <p>{String(inference.data.explanation ?? '')}</p>
              <p className="mt-1 text-muted">
                Activated rules: {Array.isArray(inference.data.activated_rules) ? (inference.data.activated_rules as string[]).join(', ') || 'none' : '—'}
              </p>
            </div>
          )}
          <JsonResult data={inference.data} />
        </LabPanel>

        <LabPanel title="Module VI — Knowledge Representation">
          <p className="mb-3 text-sm text-muted">Live knowledge base from the careers/skills APIs:</p>
          {careersQ.isLoading || skillsQ.isLoading ? (
            <p className="text-sm text-muted">Loading knowledge base…</p>
          ) : careersQ.error ? (
            <p role="alert" className="text-sm text-red-700">Could not load the knowledge base.</p>
          ) : (
            <div className="space-y-4 text-sm">
              {knowledge.map((c) => (
                <div key={c.career_id}>
                  <p className="font-semibold">{c.title} <span className="font-normal text-muted">({c.career_id})</span></p>
                  <p className="text-muted">{c.description}</p>
                  <p className="mt-1 text-xs text-muted">
                    Skills ({skillsQ.data?.length ?? 0} in catalogue): {(skillsQ.data ?? []).slice(0, 6).map((s) => s.skill_id).join(', ')}…
                  </p>
                </div>
              ))}
            </div>
          )}
          <div className="mt-5 border-t border-border pt-4">
            <h3 className="mb-2 font-semibold">Ask the knowledge base</h3>
            <div className="flex flex-wrap items-end gap-2">
              <Field label="Skill id" htmlFor="kb-skill">
                <Input id="kb-skill" value={kbSkill} onChange={(e) => setKbSkill(e.target.value)} className="w-44" />
              </Field>
              <Button type="button" variant="secondary" loading={kbPrereq.isPending} onClick={() => kbPrereq.mutate()}>
                Prerequisites for skill
              </Button>
              <Button type="button" variant="secondary" loading={kbMatch.isPending} onClick={() => kbMatch.mutate()}>
                Career match for my profile
              </Button>
            </div>
            {kbPrereq.data && (
              <p className="mt-2 text-sm text-muted">
                {String(kbPrereq.data.name ?? kbSkill)} needs:{' '}
                {Array.isArray(kbPrereq.data.prerequisite_skills) ? (kbPrereq.data.prerequisite_skills as string[]).join(', ') || 'nothing' : '—'}
              </p>
            )}
            <JsonResult data={kbPrereq.data ?? kbMatch.data} />
          </div>
        </LabPanel>


        <LabPanel title="Module VII — State-Space Planning (Interview Ready)">
          <p className="mb-3 text-sm text-muted">
            Actions: <code>complete_dsa</code> (no preconditions) and <code>become_interview_ready</code>{' '}
            (needs DSA + mock interview). Toggle the initial state and run the planner.
          </p>
          <div className="flex flex-wrap gap-4">
            {(Object.keys(planInit) as Array<keyof typeof planInit>).map((key) => (
              <label key={key} className="flex items-center gap-2 text-sm">
                <input type="checkbox" className="h-4 w-4 accent-[#166534]" checked={planInit[key]} onChange={(e) => setPlanInit((s) => ({ ...s, [key]: e.target.checked }))} />
                {key.replace(/_/g, ' ')}
              </label>
            ))}
          </div>
          <Button type="button" className="mt-3" loading={plan.isPending} onClick={() => plan.mutate()}>Generate plan</Button>
          {plan.data && (
            <p className="mt-3 text-sm">
              Goal reached: {String(plan.data.goal_reached)} · plan:{' '}
              <span className="font-semibold">{Array.isArray(plan.data.action_sequence) ? (plan.data.action_sequence as string[]).join(' → ') || '—' : '—'}</span>
              {plan.data.unreachable_goal_reason ? <> · {String(plan.data.unreachable_goal_reason)}</> : null}
            </p>
          )}
          <JsonResult data={plan.data} />
        </LabPanel>

        <LabPanel title="Module VIII — Bayesian Reasoning">
          <div className="flex flex-wrap gap-3">
            <Field label="Prior mastery" htmlFor="bayes-prior">
              <Select id="bayes-prior" value={prior} onChange={(e) => setPrior(e.target.value)} className="w-44">
                <option value="high">high</option><option value="low">low</option>
              </Select>
            </Field>
            <Field label="Assessment performance" htmlFor="bayes-perf">
              <Select id="bayes-perf" value={perf} onChange={(e) => setPerf(e.target.value)} className="w-44">
                <option value="good">good</option><option value="poor">poor</option>
              </Select>
            </Field>
          </div>
          <Button type="button" className="mt-3" loading={bayes.isPending} onClick={() => bayes.mutate()}>Run Bayesian update</Button>
          {bayes.data && (
            <p className="mt-3 text-sm">
              Posterior P(high) = <span className="tnum font-semibold">{String(bayes.data.posterior_probability)}</span>{' '}
              (prior <span className="tnum">{String(bayes.data.prior_probability)}</span>) → estimated mastery:{' '}
              <span className="font-semibold">{String(bayes.data.estimated_mastery)}</span>
            </p>
          )}
          <JsonResult data={bayes.data} />
        </LabPanel>

        <LabPanel title="Module IX — Learning Agent (ML Classifier)">
          <p className="mb-3 text-sm text-muted">Train the backend classifier, then predict a career from student features.</p>
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="secondary" loading={train.isPending} onClick={() => train.mutate()}>Train classifier</Button>
            <Button type="button" loading={predict.isPending} onClick={() => predict.mutate()}>Predict from features</Button>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            {(Object.keys(feat) as Array<keyof typeof feat>).map((key) => (
              <Field key={key} label={key.replace(/_/g, ' ')}>
                <Input
                  type="number" step="0.1"
                  value={feat[key]}
                  onChange={(e) => setFeat((f) => ({ ...f, [key]: Number(e.target.value) }))}
                />
              </Field>
            ))}
          </div>
          {predict.data && (
            <p className="mt-3 text-sm">
              Predicted: <span className="font-semibold">{String(predict.data.predicted_career)}</span> (confidence{' '}
              <span className="tnum">{String(predict.data.confidence)}</span>)
            </p>
          )}
          <JsonResult data={train.data ?? predict.data} />
        </LabPanel>
      </div>
    </div>
  );
}

/* ---------------- Settings ---------------- */

export function SettingsPage() {
  return (
    <div>
      <PageHeader title="Settings" subtitle="Account information and preferences. Learning/career preferences are edited in My Profile." />
      <div className="grid gap-4 md:grid-cols-2">
        <section className="card p-6" aria-labelledby="set-account">
          <h2 id="set-account" className="mb-3 text-lg font-bold">Account</h2>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between"><dt className="text-muted">Mode</dt><dd className="font-medium">Guest access</dd></div>
            <div className="flex justify-between"><dt className="text-muted">Authentication</dt><dd><Badge tone="success">Disabled</Badge></dd></div>
          </dl>
          <p className="mt-4 text-xs text-muted">No account or password is required.</p>
        </section>
        <section className="card p-6" aria-labelledby="set-prefs">
          <h2 id="set-prefs" className="mb-3 text-lg font-bold">Preferences</h2>
          <p className="text-sm text-muted">
            Weekly hours, learning preferences, career preferences and target career live in your profile (the only backend-supported store).
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <a href="/profile" className="rounded-[10px] bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-dark">Edit preferences in profile</a>
          </div>
          <p className="mt-4 flex items-start gap-2 text-xs text-muted">
            <FlaskConical className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
            AI Lab and Career Coach work without login on the backend, but live inside the authenticated shell here. No decorative settings are shown.
          </p>
        </section>
      </div>
    </div>
  );
}

export function NotFoundPage() {
  return (
    <EmptyState
      title="Page not found"
      message="The page you requested does not exist in CareerPilot AI."
    />
  );
}
