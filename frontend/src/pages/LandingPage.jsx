import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  BookOpen,
  Check,
  CheckCircle2,
  FileText,
  Layers,
  Loader2,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
  Trash2,
} from 'lucide-react';
import Logo from '../components/Logo.jsx';
import DiscoveryLoader from '../components/DiscoveryLoader.jsx';
import {
  deleteProject,
  extractErrorMessage,
  listProjects,
  startProjectStream,
} from '../api/client.js';

const STARTER_CHIPS = [
  { label: 'E-commerce store', idea: 'I need an e-commerce website.' },
  {
    label: 'Static portfolio',
    idea: 'I need a simple static portfolio website to showcase my photography and receive contact enquiries.',
  },
  {
    label: 'Booking platform',
    idea: 'I want an online booking platform for a local dental clinic with appointment reminders.',
  },
  {
    label: 'Real-time team app',
    idea: 'I want a real-time team collaboration app with shared boards and live chat.',
  },
];

const TRANSFORM_MODES = [
  {
    key: 'ecommerce',
    label: 'E-Commerce',
    input: '"I need an e-commerce website."',
    category: 'E-Commerce • Retail',
    question: 'How should customers purchase products?',
    confirmed: ['Product catalogue with variants', 'Online payment & COD options', 'Next-day delivery (24–48 hrs)'],
    stack: ['Next.js', 'PostgreSQL', 'Stripe'],
    note: 'Direct checkout path automatically skips enquiry-only screens.',
  },
  {
    key: 'portfolio',
    label: 'Portfolio',
    input: '"I need a simple static portfolio website."',
    category: 'Portfolio • Brand Showcase',
    question: 'How will you share project details and receive enquiries?',
    confirmed: ['Responsive project gallery', 'Case study detail pages', 'Email contact form'],
    stack: ['HTML/CSS/JS', 'Netlify'],
    note: 'Lightweight hosting — no unnecessary database or backend.',
  },
  {
    key: 'booking',
    label: 'Booking',
    input: '"I want a booking site for a dental clinic."',
    category: 'Booking • Services',
    question: 'Should bookings confirm immediately or after staff approval?',
    confirmed: ['Instant slot selection', 'Email & SMS reminders', 'Staff schedule view'],
    stack: ['React', 'FastAPI', 'PostgreSQL'],
    note: 'Prevents double-bookings with clear cancellation rules.',
  },
  {
    key: 'realtime',
    label: 'Real-Time App',
    input: '"I want a team app with live chat and shared boards."',
    category: 'Collaboration • Real-Time',
    question: 'How many users may be active in one workspace at once?',
    confirmed: ['Live board synchronization', 'Workspace role permissions', 'Searchable message history'],
    stack: ['React', 'Socket.IO', 'Redis'],
    note: 'Includes persistent WebSocket hosting instead of static serverless.',
  },
];

const INITIAL_STAGES = {
  understanding: { status: 'active', message: 'Understanding your project idea...' },
  areas: { status: 'pending', message: 'Identifying relevant requirement areas...' },
  questions: { status: 'pending', message: 'Preparing contextual questions...' },
  session: { status: 'pending', message: 'Organizing your discovery session...' },
};

export default function LandingPage() {
  const navigate = useNavigate();
  const [idea, setIdea] = useState('');
  const [activeModeKey, setActiveModeKey] = useState('ecommerce');
  const [placeholderIdx, setPlaceholderIdx] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [showLoader, setShowLoader] = useState(false);
  const [loaderStages, setLoaderStages] = useState(INITIAL_STAGES);
  const [loaderPreview, setLoaderPreview] = useState(null);
  const [loaderError, setLoaderError] = useState('');
  const [slowNotice, setSlowNotice] = useState(false);
  const [error, setError] = useState('');
  const [recentProjects, setRecentProjects] = useState([]);
  const [loadingList, setLoadingList] = useState(true);

  const submittingRef = useRef(false);
  const abortRef = useRef(null);
  const slowTimerRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    const interval = window.setInterval(() => {
      setPlaceholderIdx((i) => (i + 1) % STARTER_CHIPS.length);
    }, 3800);
    return () => window.clearInterval(interval);
  }, []);

  useEffect(() => {
    let active = true;
    listProjects()
      .then((data) => {
        if (active) setRecentProjects(Array.isArray(data) ? data : []);
      })
      .catch(() => {
        if (active) setRecentProjects([]);
      })
      .finally(() => {
        if (active) setLoadingList(false);
      });
    return () => {
      active = false;
      abortRef.current?.abort();
      if (slowTimerRef.current) window.clearTimeout(slowTimerRef.current);
    };
  }, []);

  function resetTimers() {
    if (slowTimerRef.current) {
      window.clearTimeout(slowTimerRef.current);
      slowTimerRef.current = null;
    }
    setSlowNotice(false);
  }

  function handleCancelLoader() {
    abortRef.current?.abort();
    abortRef.current = null;
    resetTimers();
    submittingRef.current = false;
    setSubmitting(false);
    setShowLoader(false);
    setLoaderError('');
  }

  async function runDiscoveryStart(trimmed) {
    if (submittingRef.current) return;
    submittingRef.current = true;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setError('');
    setLoaderError('');
    setLoaderPreview(null);
    setLoaderStages(INITIAL_STAGES);
    setSubmitting(true);
    setShowLoader(true);
    resetTimers();

    slowTimerRef.current = window.setTimeout(() => {
      setSlowNotice(true);
    }, 5500);

    try {
      const result = await startProjectStream(trimmed, {
        signal: controller.signal,
        onEvent: (evt) => {
          if (evt.event === 'stage' && evt.stage) {
            setLoaderStages((prev) => ({
              ...prev,
              [evt.stage]: {
                status: evt.status || 'active',
                message: evt.message || prev[evt.stage]?.message,
              },
            }));
            if (evt.preview) {
              setLoaderPreview(evt.preview);
            }
          }
        },
      });
      resetTimers();
      submittingRef.current = false;
      setSubmitting(false);
      navigate(`/projects/${result.project.id}/discover`, {
        state: { bootstrap: result },
      });
    } catch (err) {
      resetTimers();
      submittingRef.current = false;
      setSubmitting(false);
      if (err?.name === 'AbortError') {
        return;
      }
      const msg = extractErrorMessage(err);
      setLoaderError(msg);
      setError(msg);
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const trimmed = idea.trim();
    if (trimmed.length < 5) {
      setError('Please describe your idea in at least a short sentence.');
      inputRef.current?.focus();
      return;
    }
    await runDiscoveryStart(trimmed);
  }

  function handleKeyDown(e) {
    if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
      handleSubmit(e);
    }
  }

  async function handleDelete(projectId, e) {
    e.preventDefault();
    e.stopPropagation();
    try {
      await deleteProject(projectId);
      setRecentProjects((prev) => prev.filter((p) => p.id !== projectId));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  }

  const activeMode =
    TRANSFORM_MODES.find((m) => m.key === activeModeKey) || TRANSFORM_MODES[0];
  const isReady = idea.trim().length >= 5;

  return (
    <div className="min-h-screen bg-surface text-ink">
      {/* Crisp Minimal Top Bar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/70 bg-white/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
          <Logo />
          <nav className="flex items-center gap-5 text-sm font-medium text-slate-600">
            <a href="#preview" className="hidden transition hover:text-[#204B51] sm:inline">
              How it shapes briefs
            </a>
            {recentProjects.length > 0 && (
              <a href="#saved-projects" className="transition hover:text-[#204B51]">
                Saved briefs ({recentProjects.length})
              </a>
            )}
            <button
              type="button"
              onClick={() => inputRef.current?.focus()}
              className="rounded-full bg-[#204B51] px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-[#0D9488]"
            >
              New Brief
            </button>
          </nav>
        </div>
      </header>

      <main>
        {/* Focused Centered Studio Hero */}
        <section className="bg-br-hero relative overflow-hidden border-b border-slate-200/70">
          <div
            aria-hidden="true"
            className="bg-br-dot-grid pointer-events-none absolute inset-0 opacity-60 [mask-image:radial-gradient(ellipse_at_center,black_40%,transparent_88%)]"
          />

          <div className="relative mx-auto max-w-4xl px-4 pb-16 pt-12 text-center sm:px-6 sm:pb-20 sm:pt-16">
            {/* Minimal Status Pill */}
            <div className="inline-flex items-center gap-2 rounded-full border border-[#0D9488]/25 bg-white/90 px-3.5 py-1.5 text-xs font-semibold text-[#204B51] shadow-sm">
              <Sparkles className="h-3.5 w-3.5 text-[#0D9488]" />
              Adaptive Project Requirement Discovery
            </div>

            {/* Bold Centered Headline */}
            <h1 className="mx-auto mt-6 max-w-3xl text-4xl font-extrabold tracking-[-0.03em] text-[#183153] sm:text-6xl sm:leading-[1.08]">
              Turn Your Ideas Into{' '}
              <span className="bg-gradient-to-r from-[#0D9488] to-[#2563EB] bg-clip-text text-transparent">
                Clear Project Plans.
              </span>
            </h1>

            <p className="mx-auto mt-5 max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
              Write one sentence below. BriefReady asks the right follow-ups, explains every
              choice plainly, and turns your answers into a client-ready PDF brief.
            </p>

            {/* Studio Prompt Box with Luminous Hairline Border */}
            <form onSubmit={handleSubmit} className="mx-auto mt-9 max-w-3xl text-left">
              <div className="rounded-[24px] bg-gradient-to-r from-[#0D9488]/35 via-[#3B82F6]/30 to-[#204B51]/35 p-[1.5px] shadow-mintcard transition focus-within:from-[#0D9488]/70 focus-within:via-[#3B82F6]/60 focus-within:to-[#0D9488]/70">
                <div className="rounded-[22.5px] bg-white p-4 sm:p-5">
                  {/* Inner Top Row */}
                  <div className="flex items-center justify-between gap-2 pb-2.5">
                    <label
                      htmlFor="project-idea"
                      className="text-xs font-bold uppercase tracking-wider text-[#204B51]"
                    >
                      What are you planning to build?
                    </label>
                    {isReady && (
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DDF5EF] px-2.5 py-0.5 text-[11px] font-semibold text-[#0D9488] transition">
                        <span className="h-1.5 w-1.5 rounded-full bg-[#0D9488]" />
                        Ready to discover
                      </span>
                    )}
                  </div>

                  {/* Spacious Airy Input */}
                  <textarea
                    ref={inputRef}
                    id="project-idea"
                    rows={4}
                    value={idea}
                    onKeyDown={handleKeyDown}
                    onChange={(e) => {
                      setIdea(e.target.value);
                      if (error) setError('');
                    }}
                    placeholder={STARTER_CHIPS[placeholderIdx].idea}
                    className="w-full resize-none bg-transparent text-base leading-relaxed text-[#183153] placeholder:text-slate-400 focus:outline-none sm:text-lg"
                  />

                  {error && (
                    <div className="mb-3 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs font-medium text-rose-700">
                      {error}
                    </div>
                  )}

                  {/* Clean Bottom Action Bar */}
                  <div className="mt-2 flex flex-col gap-3 border-t border-slate-100 pt-3.5 sm:flex-row sm:items-center sm:justify-between">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {STARTER_CHIPS.map((chip) => {
                        const selected = idea === chip.idea;
                        return (
                          <button
                            key={chip.label}
                            type="button"
                            onClick={() => {
                              setIdea(chip.idea);
                              setError('');
                              inputRef.current?.focus();
                            }}
                            className={`rounded-full px-3 py-1 text-[11px] font-semibold transition ${
                              selected
                                ? 'bg-[#DDF5EF] text-[#204B51] ring-1 ring-[#0D9488]/40'
                                : 'bg-slate-100 text-slate-600 hover:bg-[#E8F3FF] hover:text-[#204B51]'
                            }`}
                          >
                            {chip.label}
                          </button>
                        );
                      })}
                    </div>

                    <button
                      type="submit"
                      disabled={submitting}
                      className="inline-flex shrink-0 items-center justify-center gap-2 rounded-full bg-[#204B51] px-6 py-2.5 text-sm font-bold text-white shadow-md transition hover:-translate-y-0.5 hover:bg-[#0D9488] focus:outline-none focus:ring-4 focus:ring-[#DDF5EF] disabled:translate-y-0 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {submitting ? (
                        <>
                          <Loader2 className="h-4 w-4 animate-spin" />
                          Starting...
                        </>
                      ) : (
                        <>
                          Start Discovery
                          <ArrowRight className="h-4 w-4" />
                        </>
                      )}
                    </button>
                  </div>
                </div>
              </div>

              <div className="mt-3 flex flex-wrap items-center justify-center gap-x-5 gap-y-1 text-xs text-slate-500">
                <span>Press Ctrl + Enter to start</span>
                <span className="hidden sm:inline">•</span>
                <span>One smart question at a time</span>
                <span className="hidden sm:inline">•</span>
                <span>Editable before exporting PDF</span>
              </div>
            </form>
          </div>
        </section>

        {/* Interactive One-Sentence → Structured Brief Transformation */}
        <section id="preview" className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <div className="flex flex-col items-center justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-[#0D9488]">
                See the clarity
              </span>
              <h2 className="mt-1 text-2xl font-extrabold tracking-tight text-[#183153] sm:text-3xl">
                From one rough sentence to a client-ready brief
              </h2>
            </div>

            {/* Clean Segmented Mode Tabs */}
            <div className="inline-flex flex-wrap gap-1 rounded-full bg-slate-200/70 p-1">
              {TRANSFORM_MODES.map((m) => (
                <button
                  key={m.key}
                  type="button"
                  onClick={() => setActiveModeKey(m.key)}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                    activeModeKey === m.key
                      ? 'bg-white text-[#204B51] shadow-sm'
                      : 'text-slate-600 hover:text-[#204B51]'
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-7 grid items-stretch gap-4 lg:grid-cols-12">
            {/* BEFORE: Simple Sentence */}
            <div className="flex flex-col justify-between rounded-3xl border border-slate-200 bg-white p-6 shadow-card lg:col-span-4">
              <div>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-3 py-1 text-[11px] font-bold uppercase tracking-wide text-slate-500">
                  1. You start with
                </span>
                <p className="mt-5 text-xl font-bold leading-snug text-[#183153]">
                  {activeMode.input}
                </p>
              </div>
              <div className="mt-6 border-t border-slate-100 pt-4">
                <div className="text-[11px] font-bold uppercase tracking-wide text-[#0D9488]">
                  First adaptive question
                </div>
                <p className="mt-1 text-xs font-medium text-slate-600">{activeMode.question}</p>
              </div>
            </div>

            {/* ARROW BRIDGE (Desktop) */}
            <div className="hidden items-center justify-center lg:col-span-1 lg:flex">
              <div className="flex h-11 w-11 items-center justify-center rounded-full bg-[#DDF5EF] text-[#0D9488] shadow-sm ring-4 ring-white">
                <ArrowRight className="h-5 w-5" />
              </div>
            </div>

            {/* AFTER: Structured Output */}
            <div className="rounded-3xl border border-[#0D9488]/25 bg-gradient-to-br from-[#DDF5EF]/45 via-white to-[#E8F3FF]/50 p-6 shadow-elevated lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-[#204B51] px-3 py-1 text-[11px] font-bold uppercase tracking-wide text-white">
                  <FileText className="h-3.5 w-3.5 text-[#DDF5EF]" />
                  2. BriefReady builds
                </span>
                <span className="rounded-full bg-white px-3 py-1 text-[11px] font-semibold text-[#204B51] shadow-sm ring-1 ring-slate-200">
                  {activeMode.category}
                </span>
              </div>

              <div className="mt-5 grid gap-4 sm:grid-cols-2">
                <div className="rounded-2xl border border-white bg-white/95 p-4 shadow-sm">
                  <div className="text-[11px] font-bold uppercase tracking-wide text-[#0D9488]">
                    Confirmed Scope
                  </div>
                  <ul className="mt-2.5 space-y-2">
                    {activeMode.confirmed.map((item) => (
                      <li key={item} className="flex items-start gap-2 text-xs font-semibold text-[#183153]">
                        <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-[#DDF5EF] text-[#0D9488]">
                          <Check className="h-2.5 w-2.5" />
                        </span>
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="flex flex-col justify-between rounded-2xl border border-white bg-white/95 p-4 shadow-sm">
                  <div>
                    <div className="text-[11px] font-bold uppercase tracking-wide text-[#2563EB]">
                      Tailored Tech Stack
                    </div>
                    <div className="mt-2.5 flex flex-wrap gap-1.5">
                      {activeMode.stack.map((tech) => (
                        <span
                          key={tech}
                          className="rounded-lg border border-[#3B82F6]/20 bg-[#E8F3FF] px-2.5 py-1 text-xs font-bold text-[#183153]"
                        >
                          {tech}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="mt-4 flex items-start gap-1.5 rounded-xl bg-slate-50 px-3 py-2 text-[11px] text-slate-600">
                    <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#0D9488]" />
                    <span>{activeMode.note}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Minimal 3-Column Bento Pillars */}
          <div className="mt-6 grid gap-4 md:grid-cols-3">
            {[
              {
                icon: MessageSquareText,
                title: 'Adaptive, not static',
                desc: 'Skips irrelevant branches automatically and flags vague phrases like "fast delivery" until clarified.',
                tone: 'bg-[#DDF5EF] text-[#0D9488]',
              },
              {
                icon: BookOpen,
                title: 'Plain-language guidance',
                desc: 'Tap "Not sure? Explain this" on any question to understand tradeoffs before choosing.',
                tone: 'bg-[#E8F3FF] text-[#2563EB]',
              },
              {
                icon: Layers,
                title: 'Honest, client-ready PDF',
                desc: 'Keeps suggestions pending until approved and automatically hides empty sections when exporting.',
                tone: 'bg-slate-100 text-[#204B51]',
              },
            ].map((pillar) => {
              const Icon = pillar.icon;
              return (
                <div
                  key={pillar.title}
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card transition hover:border-[#0D9488]/40"
                >
                  <div className={`inline-flex h-10 w-10 items-center justify-center rounded-xl ${pillar.tone}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-3.5 text-sm font-bold text-[#183153]">{pillar.title}</h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{pillar.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        {/* Saved Projects */}
        {!loadingList && recentProjects.length > 0 && (
          <section
            id="saved-projects"
            className="mx-auto max-w-6xl border-t border-slate-200 px-4 py-14 sm:px-6"
          >
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-[#0D9488]">
                Your Workspace
              </span>
              <h2 className="mt-1 text-xl font-bold text-[#183153]">Continue a Saved Project</h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Resume discovery, review requirements, or export an updated PDF anytime.
              </p>
            </div>
            <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {recentProjects.map((project) => (
                <Link
                  key={project.id}
                  to={`/projects/${project.id}/discover`}
                  className="group overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-card transition hover:-translate-y-0.5 hover:border-[#0D9488]/50 hover:shadow-elevated"
                >
                  <div className="h-1 w-full bg-gradient-to-r from-[#DDF5EF] via-[#0D9488]/70 to-[#3B82F6]/70" />
                  <div className="flex flex-col justify-between p-5">
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <span className="rounded-md bg-[#E8F3FF] px-2.5 py-0.5 text-[11px] font-semibold text-[#183153]">
                          {project.category}
                        </span>
                        <button
                          type="button"
                          onClick={(e) => handleDelete(project.id, e)}
                          title="Delete project"
                          className="rounded-md p-1 text-slate-400 opacity-70 transition hover:bg-rose-50 hover:text-rose-600 hover:opacity-100"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      <h3 className="mt-3 text-sm font-bold text-[#183153] group-hover:text-[#0D9488]">
                        {project.title}
                      </h3>
                      <p className="mt-1.5 line-clamp-2 text-xs text-slate-500">
                        "{project.initial_idea}"
                      </p>
                    </div>
                    <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-[11px] font-semibold">
                      <span className="inline-flex items-center gap-1 capitalize text-[#0D9488]">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        {project.status.replace(/_/g, ' ')}
                      </span>
                      <span className="text-slate-500 group-hover:text-[#204B51]">Resume →</span>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          </section>
        )}
      </main>

      <footer className="border-t border-slate-200 bg-white py-6">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-2 px-4 text-xs text-slate-500 sm:flex-row sm:px-6">
          <span>BriefReady — Project Requirement Discovery</span>
          <span>Clear scope, right-sized tech decisions, client-ready briefs.</span>
        </div>
      </footer>

      {showLoader && (
        <DiscoveryLoader
          stageState={loaderStages}
          preview={loaderPreview}
          idea={idea.trim()}
          error={loaderError}
          slowNotice={slowNotice}
          onRetry={() => runDiscoveryStart(idea.trim())}
          onCancel={handleCancelLoader}
        />
      )}
    </div>
  );
}
