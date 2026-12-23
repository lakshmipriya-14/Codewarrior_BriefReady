import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  ArrowLeft,
  Check,
  CheckSquare,
  FileText,
  Info,
  MessageSquare,
  Sparkles,
} from 'lucide-react';
import Logo from './Logo.jsx';
import AssistantBotDrawer from './AssistantBotDrawer.jsx';

export default function WorkspaceHeader({
  project,
  metrics,
  aiMode,
  aiNotice,
  activeTab,
  onProjectUpdated,
  assistantOpenRequest,
  onAssistantOpenHandled,
}) {
  const location = useLocation();
  const projectId = project?.id;

  const currentTab =
    activeTab ||
    (location.pathname.includes('/review')
      ? 'review'
      : location.pathname.includes('/brief')
      ? 'brief'
      : 'discover');

  const tabs = [
    {
      key: 'discover',
      label: 'Discovery',
      to: `/projects/${projectId}/discover`,
      icon: MessageSquare,
    },
    {
      key: 'review',
      label: 'Review',
      to: `/projects/${projectId}/review`,
      icon: CheckSquare,
      badge:
        metrics && metrics.unclear_count + metrics.pending_suggestions > 0
          ? metrics.unclear_count + metrics.pending_suggestions
          : null,
    },
    {
      key: 'brief',
      label: 'Project Brief',
      to: `/projects/${projectId}/brief`,
      icon: FileText,
    },
  ];

  const timelineSteps = [
    { key: 'idea', label: 'Idea', to: null },
    { key: 'discover', label: 'Discover', to: projectId ? `/projects/${projectId}/discover` : null },
    { key: 'review', label: 'Review', to: projectId ? `/projects/${projectId}/review` : null },
    { key: 'brief', label: 'Project Brief', to: projectId ? `/projects/${projectId}/brief` : null },
  ];

  const activeIdx =
    currentTab === 'brief' ? 3 : currentTab === 'review' ? 2 : 1;

  return (
    <>
    <header className="sticky top-0 z-30 border-b border-[#204B51]/10 bg-white/85 shadow-[0_1px_12px_rgba(32,75,81,0.05)] backdrop-blur-md">
      {/* Main Header Row */}
      <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-3 px-4 py-2.5 sm:px-6">
        {/* Left: Brand & Project Title */}
        <div className="flex min-w-0 items-center gap-3">
          <Link to="/" className="shrink-0" title="Back to Home">
            <Logo />
          </Link>
          <div className="hidden h-6 w-px bg-slate-200 sm:block" />
          <div className="flex min-w-0 items-center gap-2">
            <h1 className="truncate text-sm font-bold text-[#183153] sm:text-[15px]">
              {project?.title || 'Project Workspace'}
            </h1>
            {project?.category && project.category !== 'To be confirmed' && (
              <span className="hidden shrink-0 rounded-full border border-[#0D9488]/20 bg-[#DDF5EF]/80 px-2.5 py-0.5 text-[11px] font-semibold text-[#204B51] md:inline-block">
                {project.category}
              </span>
            )}
          </div>
        </div>

        {/* Center: Clean Workspace Switcher */}
        {projectId && (
          <nav
            className="hidden items-center gap-1 rounded-full bg-slate-100 p-1 md:flex"
            aria-label="Workspace views"
          >
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const isActive = currentTab === tab.key;
              return (
                <Link
                  key={tab.key}
                  to={tab.to}
                  className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                    isActive
                      ? 'bg-white text-[#204B51] shadow-sm'
                      : 'text-slate-600 hover:text-[#204B51]'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  <span>{tab.label}</span>
                  {tab.badge && (
                    <span className="rounded-full bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800">
                      {tab.badge}
                    </span>
                  )}
                </Link>
              );
            })}
          </nav>
        )}

        {/* Right: AI Indicator + Projects */}
        <div className="flex shrink-0 items-center gap-2">
          <div
            title={
              aiMode === 'gemini'
                ? 'Powered by Google Gemini AI & LangGraph'
                : aiNotice || 'Guided engine active'
            }
            className={`hidden items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold lg:inline-flex ${
              aiMode === 'gemini'
                ? 'border-[#0D9488]/25 bg-[#DDF5EF]/70 text-[#204B51]'
                : 'border-slate-200 bg-slate-50 text-slate-600'
            }`}
          >
            {aiMode === 'gemini' ? (
              <Sparkles className="h-3 w-3 text-[#0D9488]" />
            ) : (
              <Info className="h-3 w-3 text-slate-500" />
            )}
            <span>{aiMode === 'gemini' ? 'Gemini AI Active' : 'Guided Engine'}</span>
          </div>
          <Link
            to="/"
            className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-600 transition hover:border-[#0D9488]/40 hover:text-[#204B51]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Projects</span>
          </Link>
        </div>
      </div>

      {/* Top Centered Workflow Timeline Bar */}
      {projectId && (
        <div className="border-t border-[#204B51]/8 bg-gradient-to-r from-[#DDF5EF]/55 via-white/80 to-[#E8F3FF]/55 px-4 py-2 sm:px-6">
          <div className="mx-auto flex max-w-2xl items-center justify-between gap-2">
            {timelineSteps.map((step, idx) => {
              const done = idx < activeIdx;
              const active = idx === activeIdx;
              const content = (
                <div className="flex items-center gap-2">
                  <span
                    className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[11px] font-bold transition ${
                      done
                        ? 'bg-[#0D9488] text-white'
                        : active
                        ? 'bg-[#204B51] text-white ring-4 ring-[#DDF5EF]'
                        : 'bg-slate-200/80 text-slate-500'
                    }`}
                  >
                    {done ? <Check className="h-3.5 w-3.5" /> : idx + 1}
                  </span>
                  <span
                    className={`whitespace-nowrap text-xs font-semibold ${
                      active
                        ? 'text-[#204B51]'
                        : done
                        ? 'text-[#0D9488]'
                        : 'text-slate-400'
                    }`}
                  >
                    {step.label}
                  </span>
                </div>
              );

              return (
                <React.Fragment key={step.key}>
                  {step.to ? (
                    <Link to={step.to} className="shrink-0 transition hover:opacity-85">
                      {content}
                    </Link>
                  ) : (
                    <div className="shrink-0">{content}</div>
                  )}
                  {idx < timelineSteps.length - 1 && (
                    <div
                      className={`h-0.5 flex-1 rounded-full transition-colors ${
                        idx < activeIdx ? 'bg-[#0D9488]' : 'bg-slate-200'
                      }`}
                    />
                  )}
                </React.Fragment>
              );
            })}
          </div>
        </div>
      )}
    </header>

    {/* Floating Right-Side Assistant Bot (outside header so backdrop-blur never traps fixed positioning) */}
    {projectId && (
      <AssistantBotDrawer
        projectId={projectId}
        projectTitle={project?.title}
        externalOpen={Boolean(assistantOpenRequest?.open)}
        externalMode={assistantOpenRequest?.mode || 'general'}
        externalSeed={assistantOpenRequest?.seed || ''}
        onExternalHandled={onAssistantOpenHandled}
        onProjectUpdated={onProjectUpdated}
      />
    )}
    </>
  );
}
