import { useEffect, useState, type FormEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  ArrowUpRight,
  BarChart3,
  Bot,
  BrainCircuit,
  Code2,
  Compass,
  FlaskConical,
  GraduationCap,
  Map,
  Route,
  Search,
  Sparkles,
  Target,
  TrendingUp,
} from 'lucide-react';
import { careerApi } from '../services/api/careerApi';
import type { CareerSummary } from '../types/api';
import '../styles/landing.css';

/*
 * CareerPilot AI landing page.
 *
 * Visual structure and design tokens follow the provided STRADE template
 * (pale-green ground, ink type, lime accent, dashed dividers, rounded frames,
 * pill actions, CSS scroll-driven motion). All copy, links and career data
 * are CareerPilot's own: career cards prefer the live /api/v1/careers records
 * and fall back to the three pathways actually present in the seeded
 * knowledge base. No statistics, salaries or outcomes are invented.
 */

const SKILL_LABELS: Record<string, string[]> = {
  'full-stack-developer': ['HTML', 'CSS', 'JavaScript', 'React', 'Node.js', 'MongoDB', 'REST API'],
  'data-analyst': ['Statistics', 'Python', 'SQL', 'Data Cleaning', 'Data Visualization'],
  'ai-ml-engineer': ['Python', 'Mathematics', 'Statistics', 'ML Fundamentals', 'Model Evaluation'],
};

const FALLBACK_CAREERS: CareerSummary[] = [
  {
    career_id: 'full-stack-developer',
    title: 'Full Stack Developer',
    description: 'Build web applications end to end — accessible interfaces, backend services, REST APIs and database persistence.',
    is_active: true,
    is_demonstration_data: true,
    required_skill_count: 8,
  },
  {
    career_id: 'data-analyst',
    title: 'Data Analyst',
    description: 'Turn raw data into decisions using statistics, Python, SQL, data cleaning, visualization and analytical projects.',
    is_active: true,
    is_demonstration_data: true,
    required_skill_count: 6,
  },
  {
    career_id: 'ai-ml-engineer',
    title: 'AI/ML Engineer',
    description: 'Python, mathematics and statistics foundations through machine learning fundamentals, evaluation and applied AI projects.',
    is_active: true,
    is_demonstration_data: true,
    required_skill_count: 6,
  },
];

const CAREER_ICONS: Record<string, typeof Code2> = {
  'full-stack-developer': Code2,
  'data-analyst': BarChart3,
  'ai-ml-engineer': BrainCircuit,
};

const FAQS: Array<{ q: string; a: string }> = [
  {
    q: 'What is CareerPilot AI?',
    a: 'CareerPilot AI is an AI-based intelligent career guidance and planning system. It helps students compare their confirmed skills with career requirements, understand skill gaps and prerequisites, and follow a personalized learning roadmap.',
  },
  {
    q: 'How does career recommendation work?',
    a: 'Recommendations come from a deterministic scoring engine. It combines skill readiness against a career’s required skills, any stated career preference, and evidence from your profile such as projects and interests. The breakdown is shown in the app so you can trace every score.',
  },
  {
    q: 'How does skill-gap analysis work?',
    a: 'For a selected career, CareerPilot compares your current proficiency with the required proficiency for each skill. It separates skills already met, skills below the required level, and skills that have not been assessed yet — then ranks the gaps by priority, including which other skills depend on them.',
  },
  {
    q: 'What is a personalized learning roadmap?',
    a: 'A roadmap orders a career’s learning tasks by their prerequisite dependencies and your available hours per week. Tasks you have already mastered are marked as satisfied, independent tasks can run in parallel, and blocked tasks are not presented as ready.',
  },
  {
    q: 'What is the AI Career Coach?',
    a: 'The AI Career Coach answers career questions using retrieval over the CareerPilot knowledge base, grounded in cited sources. When you are signed in it can also use facts from your own profile — your confirmed skills, target career and next roadmap tasks. It does not invent scores or sources, and it says so when the knowledge base has no relevant answer.',
  },
  {
    q: 'Can I explore CareerPilot AI without registering?',
    a: 'Yes. Career discovery and the AI Career Coach can be explored right away. Recording skills and generating personalized recommendations and roadmaps works best once you build your student profile in the app.',
  },
  {
    q: 'Does CareerPilot AI use real-time job-market data?',
    a: 'No. CareerPilot uses a curated educational knowledge base built into the project, not a live job-market feed. Career descriptions, required skills and learning tasks are demonstration pathway content, clearly labelled as such in the app.',
  },
];

const READINESS_ROWS = [
  { skill: 'HTML', required: 'Beginner', current: 'Beginner', status: 'Matched' },
  { skill: 'CSS', required: 'Beginner', current: 'Beginner', status: 'Matched' },
  { skill: 'JavaScript', required: 'Intermediate', current: 'Intermediate', status: 'Matched' },
  { skill: 'React', required: 'Intermediate', current: 'Not assessed', status: 'Priority gap' },
  { skill: 'REST API', required: 'Intermediate', current: 'Not assessed', status: 'Priority gap' },
];

const STEPS = [
  {
    n: '1',
    title: 'Discover yourself',
    text: 'Create a student profile and record your skills, interests and career preferences.',
    icon: Search,
  },
  {
    n: '2',
    title: 'Analyze your potential',
    text: 'Get career recommendations, skill-gap analysis and prerequisite awareness for your target career.',
    icon: Target,
  },
  {
    n: '3',
    title: 'Build your roadmap',
    text: 'Follow a structured learning roadmap, complete assessments and track your progress step by step.',
    icon: Map,
  },
];

export default function LandingPage() {
  const [sent, setSent] = useState(false);
  const [navHidden, setNavHidden] = useState(false);

  const careersQ = useQuery({
    queryKey: ['landing-careers'],
    queryFn: careerApi.listCareers,
    retry: 0,
  });
  const careers = careersQ.data?.length ? careersQ.data : FALLBACK_CAREERS;

  // Mirror the template's hide-on-scroll navigation (revealed again on scroll-up/focus).
  useEffect(() => {
    let last = window.scrollY;
    let ticking = false;
    const update = () => {
      ticking = false;
      const y = window.scrollY;
      const delta = y - last;
      if (Math.abs(delta) < 4) return;
      if (delta > 0 && y > window.innerHeight) setNavHidden(true);
      else if (delta < 0) setNavHidden(false);
      last = y;
    };
    const onScroll = () => {
      if (!ticking) {
        ticking = true;
        requestAnimationFrame(update);
      }
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  const onContactSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }
    form.reset();
    setSent(true);
  };

  return (
    <div className="cp-landing" data-8b-section="landing">
      <header id="top-nav" data-hidden={navHidden || undefined}>
        <Link to="/" className="cp-brand" aria-label="CareerPilot AI home">
          <span className="cp-brand-mark" aria-hidden>
            <GraduationCap />
          </span>
          <span className="cp-brand-name">CareerPilot&nbsp;AI</span>
        </Link>
        <nav aria-label="Main" className="cp-nav-links">
          <a href="#top">Home</a>
          <a href="#careers">Explore Careers</a>
          <a href="#how">How It Works</a>
          <Link to="/ai-lab">AI Lab</Link>
        </nav>
        <Link to="/dashboard" className="cp-btn cp-btn-dark">
          Get Started <ArrowUpRight aria-hidden />
        </Link>
      </header>

      <main>
        {/* HERO — replaces the template's product drop */}
        <section id="top" className="cp-hero" data-8b-section="drop">
          <div className="cp-hero-head">
            <p className="cp-eyebrow">AI-powered career guidance</p>
            <h1>
              <span>Your future.</span>
              <span>Mapped with intelligence.</span>
            </h1>
            <p className="cp-hero-copy">
              Discover the right career path, understand your skill gaps, and build a personalized
              learning roadmap with CareerPilot AI — navigate your skills, discover your career,
              build your future.
            </p>
          </div>

          <div className="cp-hero-body">
            <div className="cp-hero-visual" role="img" aria-label="Illustrated map of a student journey from current skills through a learning roadmap to a target career">
              <div className="cp-tile cp-tile-main">
                <Compass aria-hidden />
                <strong>Start here</strong>
                <span>Your profile &amp; confirmed skills</span>
              </div>
              <div className="cp-tile cp-tile-step">
                <Target aria-hidden />
                <strong>Skill gaps</strong>
                <span>Matched · missing · not assessed</span>
              </div>
              <div className="cp-tile cp-tile-step">
                <Route aria-hidden />
                <strong>Roadmap</strong>
                <span>Prerequisites in order</span>
              </div>
              <div className="cp-tile cp-tile-goal">
                <TrendingUp aria-hidden />
                <strong>Target career</strong>
                <span>Full Stack · Data · AI/ML</span>
              </div>
            </div>

            <div className="cp-hero-side">
              <dl className="cp-specs">
                <div>
                  <dt>Built for</dt>
                  <dd>Students planning their next step</dd>
                </div>
                <div>
                  <dt>Guided by</dt>
                  <dd>Your skills, gaps &amp; prerequisites</dd>
                </div>
                <div>
                  <dt>Outcomes</dt>
                  <dd>Recommendations · roadmap · AI Coach</dd>
                </div>
              </dl>
              <div className="cp-hero-cta">
                <Link to="/careers" className="cp-btn cp-btn-lime">
                  Explore Your Career <ArrowRight aria-hidden />
                </Link>
                <p>Make your next career decision with clarity.</p>
              </div>
            </div>
          </div>
        </section>

        {/* CAREER PATHWAYS — replaces the lookbook */}
        <section id="careers" className="cp-careers" data-8b-section="lookbook" aria-labelledby="careers-h">
          <div className="cp-track">
            <div className="cp-careers-intro">
              <h2 id="careers-h">
                <span>Explore career</span>
                <span>possibilities</span>
              </h2>
              <p>Discover career directions that connect your interests, skills, and learning goals.</p>
              <Link to="/careers" className="cp-text-link">
                Open Career Discovery <ArrowRight aria-hidden />
              </Link>
              {careersQ.isError && (
                <p className="cp-note">Showing the pathways built into CareerPilot while the live career list is unavailable.</p>
              )}
            </div>

            {careers.map((career) => {
              const Icon = CAREER_ICONS[career.career_id] ?? Compass;
              const labels = SKILL_LABELS[career.career_id] ?? [];
              return (
                <article key={career.career_id} className="cp-career-card">
                  <div className="cp-career-photo" aria-hidden>
                    <Icon />
                  </div>
                  <h3>{career.title}</h3>
                  <p>{career.description}</p>
                  {labels.length > 0 && (
                    <ul className="cp-career-skills">
                      {labels.slice(0, 4).map((s) => (
                        <li key={s}>
                          <span>{s}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                  <p className="cp-career-count">
                    {career.required_skill_count} required skills in the knowledge base
                    {career.is_demonstration_data ? ' · demonstration pathway' : ''}
                  </p>
                  <Link to="/careers" className="cp-text-link">
                    Explore this pathway <ArrowUpRight aria-hidden />
                  </Link>
                </article>
              );
            })}
          </div>
        </section>

        {/* SKILL READINESS — replaces the wear test */}
        <section id="readiness" className="cp-readiness" data-8b-section="wear-test" aria-labelledby="readiness-h">
          <div className="cp-readiness-head">
            <h2 id="readiness-h">
              <span>Understand where</span>
              <span>your skills stand</span>
            </h2>
            <p>
              CareerPilot AI compares your current skills with the requirements of your selected
              career and identifies areas to improve — matched, missing and not-yet-assessed skills
              stay clearly separate.
            </p>
          </div>

          <div className="cp-readiness-visual" role="img" aria-label="Illustration of a skill comparison table for the Full Stack Developer pathway">
            <Sparkles aria-hidden />
            <strong>Full Stack Developer</strong>
            <span>Illustrative example</span>
          </div>

          <div className="cp-table-wrap">
            <table className="cp-table">
              <caption>Illustrative example: a profile with HTML, CSS and JavaScript recorded</caption>
              <thead>
                <tr>
                  <th scope="col">Skill</th>
                  <th scope="col">Required</th>
                  <th scope="col">Current</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {READINESS_ROWS.map((row) => (
                  <tr key={row.skill}>
                    <th scope="row">{row.skill}</th>
                    <td>{row.required}</td>
                    <td>{row.current}</td>
                    <td>
                      <span className={row.status === 'Matched' ? 'cp-pill cp-pill-ok' : 'cp-pill'}>
                        {row.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="cp-note">
              Example only — your own table is generated from your recorded proficiency in Skill Gap
              Analysis. Priority gaps are ranked by the backend scoring engine; nothing is scored in
              the browser.
            </p>
            <Link to="/skill-gaps" className="cp-btn cp-btn-dark">
              Check your skill gaps <ArrowRight aria-hidden />
            </Link>
          </div>
        </section>

        {/* HOW IT WORKS — replaces repairs */}
        <section id="how" className="cp-how" data-8b-section="repair" aria-labelledby="how-h">
          <div className="cp-how-head">
            <h2 id="how-h">
              <span>From ambition</span>
              <span>to action</span>
            </h2>
            <div>
              <p>Turn your career goals into a practical learning journey.</p>
              <Link to="/dashboard" className="cp-btn cp-btn-lime">
                Start in the app <ArrowRight aria-hidden />
              </Link>
            </div>
          </div>

          <ol className="cp-how-cards">
            {STEPS.map((step) => (
              <li key={step.n} className="cp-how-card">
                <div className="cp-how-photo" aria-hidden>
                  <step.icon />
                </div>
                <p className="cp-how-step">
                  {step.n}. {step.title}
                </p>
                <p>{step.text}</p>
              </li>
            ))}
          </ol>
        </section>

        {/* AI FEATURES — replaces the two stores */}
        <section id="features" className="cp-features" data-8b-section="stores" aria-labelledby="features-h">
          <h2 id="features-h">
            <span>One platform.</span>
            <span>Smarter career decisions.</span>
          </h2>

          <div className="cp-features-list">
            <article className="cp-feature">
              <div className="cp-feature-info">
                <p className="cp-eyebrow">AI Career Coach</p>
                <h3>Guidance grounded in your profile</h3>
                <p>Get career guidance grounded in your profile and CareerPilot&apos;s knowledge base.</p>
                <ul>
                  <li>Career-related questions</li>
                  <li>Skill-gap guidance</li>
                  <li>Learning recommendations</li>
                  <li>Knowledge-grounded answers with sources</li>
                </ul>
                <Link to="/coach" className="cp-btn cp-btn-dark">
                  Ask the AI Coach <ArrowRight aria-hidden />
                </Link>
              </div>
              <div className="cp-feature-photo cp-feature-photo-coach" aria-hidden>
                <Bot />
              </div>
            </article>

            <article className="cp-feature">
              <div className="cp-feature-info">
                <p className="cp-eyebrow">AI Learning Lab</p>
                <h3>Explore the intelligence behind it</h3>
                <p>Explore the artificial intelligence concepts powering CareerPilot AI.</p>
                <ul>
                  <li>BFS and A* search</li>
                  <li>Minimax algorithm</li>
                  <li>Rule-based inference</li>
                  <li>Knowledge representation &amp; RAG</li>
                  <li>State-space planning</li>
                  <li>Bayesian reasoning</li>
                  <li>Machine learning demonstration</li>
                </ul>
                <Link to="/ai-lab" className="cp-btn cp-btn-dark">
                  Open the AI Lab <ArrowRight aria-hidden />
                </Link>
              </div>
              <div className="cp-feature-photo cp-feature-photo-lab" aria-hidden>
                <FlaskConical />
              </div>
            </article>
          </div>
        </section>

        {/* ROADMAP — replaces the run club */}
        <section id="roadmap" className="cp-roadmap" data-8b-section="club" aria-labelledby="roadmap-h">
          <div className="cp-roadmap-panel">
            <div className="cp-roadmap-head">
              <h2 id="roadmap-h">
                <span>Your next step</span>
                <span>starts here.</span>
              </h2>
              <p>
                Build skills progressively with a learning roadmap that considers your career goals,
                current proficiency, and prerequisite dependencies.
              </p>
              <Link to="/roadmap" className="cp-btn cp-btn-lime">
                Start Your Career Journey <ArrowRight aria-hidden />
              </Link>
            </div>

            <div className="cp-roadmap-visual" role="img" aria-label="Illustrated roadmap progressing through three stages">
              <Route aria-hidden />
            </div>

            <div className="cp-lanes">
              {[
                ['01', 'Discover your gaps', 'See exactly which required skills are met, below level, or not yet assessed.'],
                ['02', 'Learn the prerequisites', 'Follow tasks in dependency order — blocked tasks are never shown as ready.'],
                ['03', 'Track your progress', 'Complete assessments and watch completed, in-progress and pending tasks update.'],
              ].map(([num, title, text]) => (
                <div key={num} className="cp-lane">
                  <p className="cp-lane-run">
                    <span className="cp-lane-pace">{num}</span>
                    <span>{title}</span>
                    <span className="cp-lane-group">{text}</span>
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* FAQ */}
        <section id="faq" className="cp-faq" data-8b-section="faq" aria-labelledby="faq-h">
          <h2 id="faq-h">
            <span>Before</span>
            <span>you ask</span>
          </h2>
          <div className="cp-faq-list">
            {FAQS.map((faq) => (
              <details key={faq.q}>
                <summary>{faq.q}</summary>
                <p>{faq.a}</p>
              </details>
            ))}
          </div>
        </section>

        {/* CONTACT */}
        <section id="contact" className="cp-contact" data-8b-section="contact" aria-labelledby="contact-h">
          <h2 id="contact-h" className="cp-contact-mark" aria-label="Shape your future.">
            <span className="cp-contact-word">Shape your future.</span>
          </h2>

          <div className="cp-contact-body">
            <div className="cp-contact-details">
              <p className="cp-contact-lead">
                Have questions or suggestions about CareerPilot AI? We&apos;d love to hear from you.
              </p>
              <dl className="cp-contact-lines">
                <div>
                  <dt>Project</dt>
                  <dd>CareerPilot AI — AI-Based Intelligent Career Guidance and Planning System</dd>
                </div>
                <div>
                  <dt>Explore</dt>
                  <dd>
                    <Link to="/careers">Career Discovery</Link> · <Link to="/coach">AI Career Coach</Link> ·{' '}
                    <Link to="/ai-lab">AI Lab</Link>
                  </dd>
                </div>
              </dl>
            </div>

            <form className="cp-contact-form" onSubmit={onContactSubmit} noValidate={false}>
              <label>
                Name
                <input className="cp-field" name="name" autoComplete="name" required />
              </label>
              <label>
                Email
                <input className="cp-field" name="email" type="email" autoComplete="email" required />
              </label>
              <label className="cp-wide">
                Message
                <textarea className="cp-field" name="message" rows={5} required />
              </label>
              <button type="submit" className="cp-btn cp-btn-dark cp-wide">
                Send Message <ArrowRight aria-hidden />
              </button>
              {sent && (
                <p className="cp-contact-status" role="status">
                  Thanks for writing — this form is a frontend demonstration and no message service is
                  connected yet, so nothing was sent.
                </p>
              )}
            </form>
          </div>
        </section>
      </main>

      <footer id="footer" data-8b-section="footer">
        <div className="cp-foot-top">
          <Link to="/" className="cp-foot-logo" aria-label="CareerPilot AI home">
            CareerPilot AI
          </Link>
          <nav aria-label="Footer">
            <ul>
              <li>
                <a href="#top">Home</a>
              </li>
              <li>
                <a href="#careers">Explore Careers</a>
              </li>
              <li>
                <Link to="/ai-lab">AI Lab</Link>
              </li>
              <li>
                <a href="#contact">Contact</a>
              </li>
            </ul>
          </nav>
          <div className="cp-foot-blurb">
            <p>AI-Based Intelligent Career Guidance and Planning System.</p>
            <p>Navigate your skills. Discover your career. Build your future.</p>
          </div>
        </div>
        <p className="cp-foot-legal">© 2026 CareerPilot AI. Built to help students navigate their future.</p>
      </footer>
    </div>
  );
}
