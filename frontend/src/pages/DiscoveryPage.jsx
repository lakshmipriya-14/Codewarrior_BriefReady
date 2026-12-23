import React, { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Bot,
  Check,
  CheckCircle2,
  Edit3,
  FileText,
  HelpCircle,
  Info,
  Layers,
  Loader2,
  Send,
  Sparkles,
  X,
} from 'lucide-react';
import WorkspaceHeader from '../components/WorkspaceHeader.jsx';
import ExplanationModal from '../components/ExplanationModal.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import {
  askAssistant,
  extractErrorMessage,
  getBrief,
  getConversation,
  getProject,
  getRequirements,
  getTechStack,
  requestExplanation,
  reviseAnswer,
  sendAnswer,
} from '../api/client.js';

export default function DiscoveryPage() {
  const { projectId } = useParams();
  const location = useLocation();
  const bootstrap = location.state?.bootstrap;

  const [project, setProject] = useState(bootstrap?.project || null);
  const [messages, setMessages] = useState(bootstrap?.messages || []);
  const [currentQuestion, setCurrentQuestion] = useState(bootstrap?.current_question || null);
  const [metrics, setMetrics] = useState(bootstrap?.discovery_metrics || null);
  const [aiMode, setAiMode] = useState(bootstrap?.ai_mode || 'fallback');
  const [aiNotice, setAiNotice] = useState(bootstrap?.ai_notice || null);
  const [isComplete, setIsComplete] = useState(false);

  const [loading, setLoading] = useState(!bootstrap);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const [alerts, setAlerts] = useState([]);

  const [freeText, setFreeText] = useState('');
  const [showInlineWhy, setShowInlineWhy] = useState(false);

  // Explanation Popup state
  const [modalOpen, setModalOpen] = useState(false);
  const [activeExplanation, setActiveExplanation] = useState(null);
  const [explaining, setExplaining] = useState(false);
  const [askingFollowUp, setAskingFollowUp] = useState(false);
  const [followUpHistory, setFollowUpHistory] = useState([]);

  // Answer editing state
  const [editingMsgId, setEditingMsgId] = useState(null);
  const [editingText, setEditingText] = useState('');

  // In-chat Tech Stack Card & Right-side Bot control
  const [techStack, setTechStack] = useState(null);
  const [showTechCard, setShowTechCard] = useState(false);
  const [loadingTech, setLoadingTech] = useState(false);
  const [assistantOpenRequest, setAssistantOpenRequest] = useState(null);

  const bottomRef = useRef(null);

  useEffect(() => {
    if (bootstrap && bootstrap.project?.id === projectId) {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    setError('');
    Promise.all([
      getProject(projectId),
      getConversation(projectId),
      getRequirements(projectId),
      getBrief(projectId),
    ])
      .then(([proj, conv]) => {
        if (!active) return;
        setProject(proj);
        setMessages(conv.messages || []);
        setCurrentQuestion(conv.current_question || null);
        setMetrics(conv.discovery_metrics || null);
        setIsComplete(Boolean(conv.is_complete));
        setAiMode(conv.ai_mode || proj.ai_mode || 'fallback');
        setAiNotice(conv.ai_notice || null);
      })
      .catch((err) => {
        if (active) setError(extractErrorMessage(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  // Reset follow-up Q&A inside the modal when the active question changes
  useEffect(() => {
    setFollowUpHistory([]);
  }, [currentQuestion?.question_id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [messages.length, sending, currentQuestion?.question_id, showTechCard]);

  // Automatically surface the Tech Stack review card in chat once discovery completes
  useEffect(() => {
    if (isComplete && !techStack && projectId) {
      handleOpenTechInChat();
    }
  }, [isComplete, projectId]);

  async function handleOpenTechInChat() {
    setShowTechCard(true);
    if (techStack) return;
    setLoadingTech(true);
    try {
      const data = await getTechStack(projectId);
      setTechStack(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoadingTech(false);
    }
  }

  async function handleAcceptAllTechInChat() {
    setSending(true);
    try {
      const res = await askAssistant(projectId, 'Accept all recommended tech', 'tech_stack');
      if (res.tech_stack) setTechStack(res.tech_stack);
      if (res.discovery_metrics) setMetrics(res.discovery_metrics);
      if (res.project) setProject(res.project);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSending(false);
    }
  }

  function handleAssistantUpdate(res) {
    if (res.project) setProject(res.project);
    if (res.discovery_metrics) setMetrics(res.discovery_metrics);
    if (res.tech_stack) setTechStack(res.tech_stack);
  }

  function applyTurnResponse(data, { openPopup = false } = {}) {
    if (data.project) setProject(data.project);
    if (data.messages) setMessages(data.messages);
    setCurrentQuestion(data.current_question || null);
    setMetrics(data.discovery_metrics || null);
    setIsComplete(Boolean(data.is_complete));
    if (data.ai_mode) setAiMode(data.ai_mode);
    setAiNotice(data.ai_notice || null);
    setAlerts(data.alerts || []);
    if (data.explanation) {
      setActiveExplanation(data.explanation);
      if (openPopup) {
        setModalOpen(true);
      }
    }
  }

  async function handleSubmitAnswer({ text, optionId = null, optionLabel = null, isHelp = false }) {
    const clean = (text || '').trim();
    if (!clean || sending) return;
    setError('');
    setShowInlineWhy(false);

    if (isHelp) {
      await handleOpenExplanation('standard', 'both');
      return;
    }

    setModalOpen(false);
    setSending(true);
    try {
      const data = await sendAnswer(projectId, {
        answer_text: clean,
        selected_option_id: optionId,
        selected_option_label: optionLabel,
        request_explanation: false,
        question_id: currentQuestion?.question_id || null,
      });
      applyTurnResponse(data);
      setFreeText('');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSending(false);
    }
  }

  async function handleOpenExplanation(depth = 'standard', focus = 'both') {
    if (!currentQuestion) return;
    setError('');
    setModalOpen(true);
    setExplaining(true);
    try {
      const data = await requestExplanation(projectId, {
        question_id: currentQuestion.question_id,
        depth,
        focus,
      });
      applyTurnResponse(data, { openPopup: true });
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setExplaining(false);
    }
  }

  async function handleAskFollowUpInModal(questionText) {
    if (!currentQuestion) return;
    setAskingFollowUp(true);
    try {
      const data = await requestExplanation(projectId, {
        question_id: currentQuestion.question_id,
        depth: 'detailed',
        focus: 'both',
        specific_term: questionText,
      });
      if (data.messages) setMessages(data.messages);
      if (data.explanation) {
        setFollowUpHistory((prev) => [
          ...prev,
          { question: questionText, answer: data.explanation },
        ]);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setAskingFollowUp(false);
    }
  }

  async function handleSaveRevision(msg) {
    const clean = editingText.trim();
    if (!clean) return;
    setError('');
    setSending(true);
    try {
      const data = await reviseAnswer(projectId, msg.id, { new_answer_text: clean });
      applyTurnResponse(data);
      setEditingMsgId(null);
      setEditingText('');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSending(false);
    }
  }

  if (loading) {
    return (
      <div className="flex h-screen flex-col items-center justify-center bg-surface">
        <Loader2 className="h-8 w-8 animate-spin text-[#0D9488]" />
        <p className="mt-3 text-sm font-semibold text-[#204B51]">
          Loading your discovery workspace...
        </p>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="flex h-screen flex-col items-center justify-center bg-surface p-6 text-center">
        <AlertTriangle className="h-10 w-10 text-amber-500" />
        <h2 className="mt-3 text-lg font-bold text-[#183153]">Project not found</h2>
        <p className="mt-1 text-sm text-slate-500">
          {error || 'This project may have been removed.'}
        </p>
        <Link
          to="/"
          className="mt-5 rounded-xl bg-[#204B51] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#0D9488]"
        >
          Start a New Project
        </Link>
      </div>
    );
  }

  // Render the active question card cleanly ONCE (skip trailing duplicate question message)
  const historyMessages = messages.filter((msg, idx) => {
    const isLast = idx === messages.length - 1;
    if (
      isLast &&
      !isComplete &&
      currentQuestion &&
      msg.role === 'ai' &&
      msg.message_type === 'question'
    ) {
      return false;
    }
    return true;
  });

  const activeOptions = (currentQuestion?.options || []).filter((o) => !o.is_help_option);
  const helpOption = (currentQuestion?.options || []).find((o) => o.is_help_option);
  const pct = Math.max(4, Math.min(100, Number(metrics?.coverage_percent || 0)));

  return (
    /* Locked to viewport height so ONLY the chat scrolls, never the entire page */
    <div className="bg-br-workspace relative flex h-screen flex-col overflow-hidden">
      {/* Subtle architectural grid & soft side accents filling wide screens gracefully */}
      <div
        aria-hidden="true"
        className="bg-br-workspace-grid pointer-events-none absolute inset-0 opacity-70"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -left-24 top-1/3 h-72 w-72 rounded-full bg-[#0D9488]/10 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-24 bottom-1/4 h-80 w-80 rounded-full bg-[#3B82F6]/12 blur-3xl"
      />

      <div className="relative z-20 shrink-0">
        <WorkspaceHeader
          project={project}
          metrics={metrics}
          aiMode={aiMode}
          aiNotice={aiNotice}
          activeTab="discover"
          onProjectUpdated={handleAssistantUpdate}
          assistantOpenRequest={assistantOpenRequest}
          onAssistantOpenHandled={() => setAssistantOpenRequest(null)}
        />
        {aiNotice && (
          <div className="border-b border-[#0D9488]/15 bg-[#DDF5EF]/60 px-4 py-1 text-center text-[11px] text-[#204B51] backdrop-blur-sm">
            <span className="inline-flex items-center gap-1.5">
              <Info className="h-3 w-3 text-[#0D9488]" />
              {aiNotice}
            </span>
          </div>
        )}
      </div>

      {/* Centered, Spacious Single-Column Chat Studio framed over Mint Blue backdrop */}
      <main className="relative z-10 mx-auto flex min-h-0 w-full max-w-5xl flex-1 flex-col px-3 py-3 sm:px-6 sm:py-4">
        <div className="flex min-h-0 flex-1 flex-col rounded-[26px] bg-gradient-to-br from-[#0D9488]/30 via-white/70 to-[#3B82F6]/30 p-[1.5px] shadow-mintcard">
          <section className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-[24.5px] bg-white/95 backdrop-blur-sm">
            {/* Subtle Mint-Blue Progress Strip inside Chat Card */}
            <div className="shrink-0 border-b border-[#204B51]/10 bg-gradient-to-r from-[#DDF5EF]/50 via-white to-[#E8F3FF]/50 px-4 py-2.5 sm:px-6">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2 text-xs">
                  <span className="inline-flex h-2 w-2 rounded-full bg-[#0D9488] animate-br-glow" />
                  <span className="font-bold text-[#204B51]">
                    {metrics?.stage || 'Discovery'}
                  </span>
                  {metrics && (
                    <span className="text-slate-500">
                      • {metrics.areas_explored} of {metrics.relevant_areas_count} areas clarified
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleOpenTechInChat}
                    className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-1 text-[11px] font-semibold text-[#204B51] shadow-sm ring-1 ring-slate-200 transition hover:border-[#0D9488] hover:bg-[#DDF5EF]/60"
                  >
                    <Layers className="h-3 w-3 text-[#0D9488]" />
                    Tech Stack
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      setAssistantOpenRequest({ open: true, mode: 'prompt', seed: '' })
                    }
                    className="hidden items-center gap-1 rounded-full bg-white px-2.5 py-1 text-[11px] font-semibold text-[#2563EB] shadow-sm ring-1 ring-slate-200 transition hover:bg-[#E8F3FF] sm:inline-flex"
                  >
                    <Bot className="h-3 w-3" />
                    Edit Prompt
                  </button>
                  <Link
                    to={`/projects/${projectId}/brief`}
                    className="rounded-full bg-[#204B51]/5 px-3 py-1 text-[11px] font-bold text-[#0D9488] transition hover:bg-[#DDF5EF]"
                  >
                    Brief →
                  </Link>
                </div>
              </div>
              <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/90 ring-1 ring-slate-200/60">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-[#204B51] via-[#0D9488] to-[#3B82F6] transition-all duration-500"
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>

          {/* ONLY THIS AREA SCROLLS */}
          <div className="workspace-scroll min-h-0 flex-1 space-y-5 overflow-y-auto px-4 py-5 sm:px-6">
            {historyMessages.map((msg) => {
              const isUser = msg.role === 'user';
              const meta = msg.metadata_json || {};

              if (isUser) {
                const isEditing = editingMsgId === msg.id;
                const canEdit = msg.message_type === 'answer';
                return (
                  <div key={msg.id} className="flex justify-end">
                    <div className="max-w-[85%] sm:max-w-[70%]">
                      {isEditing ? (
                        <div className="rounded-2xl border border-[#0D9488]/40 bg-white p-3 shadow-sm">
                          <textarea
                            rows={2}
                            value={editingText}
                            onChange={(e) => setEditingText(e.target.value)}
                            className="w-full resize-none rounded-lg border border-slate-300 px-3 py-2 text-sm text-[#183153] focus:border-[#0D9488] focus:outline-none"
                          />
                          <div className="mt-2 flex justify-end gap-2">
                            <button
                              type="button"
                              onClick={() => {
                                setEditingMsgId(null);
                                setEditingText('');
                              }}
                              className="rounded-lg px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100"
                            >
                              Cancel
                            </button>
                            <button
                              type="button"
                              disabled={sending}
                              onClick={() => handleSaveRevision(msg)}
                              className="rounded-lg bg-[#0D9488] px-3 py-1 text-xs font-semibold text-white hover:bg-[#204B51]"
                            >
                              Update
                            </button>
                          </div>
                        </div>
                      ) : (
                        <div className="flex flex-col items-end">
                          <div className="rounded-2xl rounded-br-sm bg-[#204B51] px-4 py-2.5 text-sm text-white shadow-sm">
                            <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                            {meta.revised_from && (
                              <p className="mt-1 border-t border-white/15 pt-1 text-[10px] text-[#DDF5EF]">
                                Edited from: "{meta.revised_from}"
                              </p>
                            )}
                          </div>
                          {canEdit && (
                            <button
                              type="button"
                              onClick={() => {
                                setEditingMsgId(msg.id);
                                setEditingText(msg.content);
                              }}
                              className="mt-1 inline-flex items-center gap-1 px-1 text-[11px] font-medium text-slate-400 transition hover:text-[#0D9488]"
                            >
                              <Edit3 className="h-3 w-3" /> Edit
                            </button>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                );
              }

              // Compact Project Understanding Bubble
              if (msg.message_type === 'understanding') {
                const users = meta.potential_users || project.potential_users || [];
                return (
                  <div key={msg.id} className="flex items-start gap-3">
                    <div
                      className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#204B51] text-white shadow-sm"
                      aria-hidden="true"
                    >
                      <Sparkles className="h-4 w-4 text-[#DDF5EF]" />
                    </div>
                    <div className="max-w-[90%] rounded-2xl rounded-tl-sm border border-[#0D9488]/20 bg-gradient-to-br from-[#DDF5EF]/45 to-[#E8F3FF]/35 px-4 py-3.5 sm:max-w-[82%]">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-[11px] font-bold uppercase tracking-wide text-[#0D9488]">
                          Project Understanding
                        </span>
                        <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold text-[#204B51] shadow-sm">
                          {meta.category || project.category} • {meta.domain || project.domain}
                        </span>
                      </div>
                      <p className="mt-2 text-sm leading-relaxed text-slate-700">
                        {msg.content.replace(/\*\*/g, '')}
                      </p>
                      {users.length > 0 && (
                        <div className="mt-2 text-[11px] text-slate-600">
                          <span className="font-semibold text-[#204B51]">Potential users: </span>
                          {users.join(', ')}
                        </div>
                      )}
                    </div>
                  </div>
                );
              }

              // Compact Explanation Chip inside chat (full guide opens in pop-up!)
              if (msg.message_type === 'explanation') {
                const exp = meta.explanation;
                return (
                  <div key={msg.id} className="flex items-start gap-3">
                    <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#0D9488] text-white shadow-sm">
                      <BookOpen className="h-4 w-4" />
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        if (exp) {
                          setActiveExplanation(exp);
                          setModalOpen(true);
                        }
                      }}
                      className="flex max-w-[88%] items-center gap-3 rounded-2xl rounded-tl-sm border border-[#0D9488]/25 bg-[#DDF5EF]/35 px-4 py-2.5 text-left transition hover:border-[#0D9488] hover:bg-[#DDF5EF]/60"
                    >
                      <div className="min-w-0">
                        <div className="text-[11px] font-bold uppercase tracking-wide text-[#0D9488]">
                          Explanation guide shared
                        </div>
                        <p className="mt-0.5 line-clamp-1 text-xs text-slate-700">{msg.content}</p>
                      </div>
                      <span className="shrink-0 rounded-full bg-white px-2.5 py-1 text-[11px] font-semibold text-[#204B51] shadow-sm">
                        Open
                      </span>
                    </button>
                  </div>
                );
              }

              // Past AI Question / Summary Bubble
              return (
                <div key={msg.id} className="flex items-start gap-3">
                  <div
                    className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl text-white shadow-sm ${
                      msg.message_type === 'summary' ? 'bg-[#0D9488]' : 'bg-[#204B51]'
                    }`}
                  >
                    {msg.message_type === 'summary' ? (
                      <CheckCircle2 className="h-4 w-4" />
                    ) : (
                      <Sparkles className="h-4 w-4 text-[#DDF5EF]" />
                    )}
                  </div>
                  <div
                    className={`max-w-[88%] rounded-2xl rounded-tl-sm border px-4 py-3 sm:max-w-[78%] ${
                      msg.message_type === 'summary'
                        ? 'border-[#0D9488]/30 bg-[#DDF5EF]/45'
                        : 'border-slate-200 bg-[#F8FAFC]'
                    }`}
                  >
                    <p className="text-sm leading-relaxed text-[#183153]">{msg.content}</p>
                  </div>
                </div>
              );
            })}

            {/* Detection Alerts */}
            {alerts.map((alert, idx) => (
              <div
                key={idx}
                className={`ml-11 flex items-start justify-between gap-3 rounded-xl border px-3.5 py-2.5 text-xs ${
                  alert.type === 'contradiction'
                    ? 'border-rose-200 bg-rose-50 text-rose-800'
                    : 'border-amber-200 bg-amber-50 text-amber-900'
                }`}
              >
                <div className="flex items-start gap-2">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <div>
                    <span className="font-bold">{alert.title}: </span>
                    {alert.message}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setAlerts((prev) => prev.filter((_, i) => i !== idx))}
                  className="text-current/60 hover:text-current"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}

            {/* ACTIVE Question Card — Natural part of the chat thread */}
            {currentQuestion && !isComplete && !sending && (
              <div
                key={currentQuestion.question_id}
                className="animate-br-fade-up flex items-start gap-3"
              >
                <div
                  className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#204B51] text-white shadow-sm"
                  aria-hidden="true"
                >
                  <Sparkles className="h-4 w-4 text-[#DDF5EF]" />
                </div>

                <div className="w-full max-w-[92%] rounded-2xl rounded-tl-sm border border-[#0D9488]/25 bg-white p-4 shadow-elevated sm:max-w-[88%] sm:p-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="rounded-full bg-[#DDF5EF] px-2.5 py-0.5 text-[11px] font-bold text-[#204B51]">
                        {currentQuestion.area}
                      </span>
                      {currentQuestion.is_clarification && (
                        <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-bold text-amber-800">
                          Clarification
                        </span>
                      )}
                      {currentQuestion.suggested_by_ai && (
                        <span className="rounded-full bg-[#E8F3FF] px-2.5 py-0.5 text-[11px] font-bold text-[#2563EB]">
                          Optional Suggestion
                        </span>
                      )}
                    </div>

                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => setShowInlineWhy((v) => !v)}
                        className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-semibold text-[#2563EB] transition hover:bg-[#E8F3FF]"
                      >
                        <HelpCircle className="h-3.5 w-3.5" />
                        Why?
                      </button>
                      <button
                        type="button"
                        disabled={explaining}
                        onClick={() => handleOpenExplanation('standard', 'both')}
                        className="inline-flex items-center gap-1 rounded-full border border-[#0D9488]/30 bg-[#DDF5EF]/60 px-2.5 py-1 text-[11px] font-semibold text-[#204B51] transition hover:bg-[#DDF5EF] disabled:opacity-50"
                      >
                        <BookOpen className="h-3.5 w-3.5 text-[#0D9488]" />
                        Not sure? Explain this
                      </button>
                    </div>
                  </div>

                  <h3 className="mt-2.5 text-[15px] font-bold leading-snug text-[#183153]">
                    {currentQuestion.question_text}
                  </h3>

                  {showInlineWhy && currentQuestion.why_it_matters && (
                    <div className="mt-2.5 rounded-xl border border-[#3B82F6]/20 bg-[#E8F3FF]/60 px-3.5 py-2.5 text-xs leading-relaxed text-slate-700">
                      <span className="font-bold text-[#1D4ED8]">Why does this matter? </span>
                      {currentQuestion.why_it_matters}
                    </div>
                  )}

                  {activeOptions.length > 0 && (
                    <div className="mt-3.5 grid gap-2 sm:grid-cols-2">
                      {activeOptions.map((opt) => (
                        <button
                          key={opt.id}
                          type="button"
                          disabled={sending || explaining}
                          onClick={() =>
                            handleSubmitAnswer({
                              text: opt.label,
                              optionId: opt.id,
                              optionLabel: opt.label,
                              isHelp: false,
                            })
                          }
                          className="group rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-left transition hover:-translate-y-0.5 hover:border-[#0D9488] hover:bg-[#DDF5EF]/35 hover:shadow-sm disabled:opacity-60"
                        >
                          <div className="text-[13px] font-bold text-[#183153] group-hover:text-[#204B51]">
                            {opt.label}
                          </div>
                          {opt.short_description && (
                            <div className="mt-0.5 text-[11px] leading-snug text-slate-500">
                              {opt.short_description}
                            </div>
                          )}
                        </button>
                      ))}
                    </div>
                  )}

                  {helpOption && (
                    <div className="mt-2.5 flex justify-end">
                      <button
                        type="button"
                        disabled={explaining}
                        onClick={() => handleOpenExplanation('standard', 'both')}
                        className="text-[11px] font-semibold text-[#0D9488] hover:underline disabled:opacity-50"
                      >
                        Not sure which fits? Open interactive guide →
                      </button>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Completion CTA */}
            {isComplete && !sending && (
              <div className="ml-11 flex flex-col items-start justify-between gap-3 rounded-2xl border border-[#0D9488]/30 bg-[#DDF5EF]/45 p-4 sm:flex-row sm:items-center">
                <div>
                  <div className="inline-flex items-center gap-1.5 text-sm font-bold text-[#204B51]">
                    <CheckCircle2 className="h-4 w-4 text-[#0D9488]" />
                    Core discovery areas are covered
                  </div>
                  <p className="mt-0.5 text-xs text-slate-600">
                    Review requirements, confirm your tech stack, and export a client-ready PDF.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Link
                    to={`/projects/${projectId}/review`}
                    className="rounded-full border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-[#204B51] hover:bg-slate-50"
                  >
                    Review
                  </Link>
                  <Link
                    to={`/projects/${projectId}/brief`}
                    className="inline-flex items-center gap-1.5 rounded-full bg-[#204B51] px-4 py-2 text-xs font-semibold text-white hover:bg-[#0D9488]"
                  >
                    <FileText className="h-3.5 w-3.5" />
                    Open Brief
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </div>
            )}

            {/* In-Chat Interactive Tech Stack Discussion Card */}
            {showTechCard && (
              <div className="animate-br-fade-up flex items-start gap-3">
                <div
                  className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#2563EB] to-[#0D9488] text-white shadow-sm"
                  aria-hidden="true"
                >
                  <Layers className="h-4 w-4" />
                </div>
                <div className="w-full max-w-[92%] rounded-2xl rounded-tl-sm border border-[#3B82F6]/25 bg-gradient-to-br from-[#E8F3FF]/55 via-white to-[#DDF5EF]/45 p-4 shadow-card sm:max-w-[88%]">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <span className="text-[11px] font-bold uppercase tracking-wide text-[#2563EB]">
                        Recommended Tech Stack for Your Project
                      </span>
                      <p className="text-[11px] text-slate-500">
                        Suggestions remain Pending Confirmation until you approve or swap them.
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setShowTechCard(false)}
                      className="rounded-lg p-1 text-slate-400 hover:bg-white hover:text-[#204B51]"
                      aria-label="Hide tech stack card"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>

                  {loadingTech ? (
                    <div className="mt-3 flex items-center gap-2 text-xs text-slate-600">
                      <Loader2 className="h-4 w-4 animate-spin text-[#0D9488]" />
                      Preparing right-sized recommendations...
                    </div>
                  ) : techStack?.recommendations?.length > 0 ? (
                    <>
                      <div className="mt-3 grid gap-2 sm:grid-cols-2">
                        {techStack.recommendations
                          .filter((r) => r.status !== 'REJECTED')
                          .map((rec) => (
                            <div
                              key={rec.id}
                              className="rounded-xl border border-white bg-white/95 p-3 shadow-sm"
                            >
                              <div className="flex items-start justify-between gap-2">
                                <div>
                                  <div className="text-[10px] font-bold uppercase tracking-wide text-slate-400">
                                    {rec.category}
                                  </div>
                                  <div className="text-xs font-bold text-[#183153]">
                                    {rec.technology_name}
                                  </div>
                                </div>
                                <StatusBadge status={rec.status} small />
                              </div>
                              <p className="mt-1 text-[11px] text-slate-600">{rec.purpose}</p>
                            </div>
                          ))}
                      </div>

                      <div className="mt-3 flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          disabled={sending}
                          onClick={handleAcceptAllTechInChat}
                          className="inline-flex items-center gap-1 rounded-full bg-[#0D9488] px-3.5 py-1.5 text-[11px] font-bold text-white transition hover:bg-[#204B51] disabled:opacity-50"
                        >
                          <Check className="h-3 w-3" /> Accept Recommended Stack
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            setAssistantOpenRequest({
                              open: true,
                              mode: 'tech_stack',
                              seed: '',
                            })
                          }
                          className="inline-flex items-center gap-1 rounded-full border border-[#3B82F6]/30 bg-white px-3.5 py-1.5 text-[11px] font-semibold text-[#2563EB] transition hover:bg-[#E8F3FF]"
                        >
                          <Bot className="h-3 w-3" /> Ask Brie / Swap Tech
                        </button>
                        <Link
                          to={`/projects/${projectId}/brief`}
                          className="text-[11px] font-semibold text-[#204B51] hover:underline"
                        >
                          Review individually in Brief →
                        </Link>
                      </div>
                    </>
                  ) : null}
                </div>
              </div>
            )}

            {/* Thinking Bubble */}
            {sending && (
              <div className="flex items-center gap-3">
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#204B51] text-white">
                  <Loader2 className="h-4 w-4 animate-spin text-[#DDF5EF]" />
                </div>
                <div className="rounded-2xl rounded-tl-sm border border-[#0D9488]/20 bg-[#DDF5EF]/35 px-4 py-2.5 text-xs font-semibold text-[#204B51]">
                  Updating your brief and preparing the next question...
                </div>
              </div>
            )}

            {error && (
              <div className="ml-11 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
                {error}
              </div>
            )}

            <div ref={bottomRef} />
          </div>

          {/* Fixed Bottom Composer Dock */}
          {!isComplete && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSubmitAnswer({ text: freeText });
              }}
              className="shrink-0 border-t border-[#204B51]/10 bg-gradient-to-r from-[#F8FAFC] via-white to-[#F4F9FF] px-4 py-3 sm:px-6"
            >
              <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-white p-1.5 pl-4 shadow-sm focus-within:border-[#0D9488] focus-within:ring-4 focus-within:ring-[#DDF5EF]">
                <input
                  type="text"
                  value={freeText}
                  onChange={(e) => setFreeText(e.target.value)}
                  disabled={sending}
                  placeholder="Or type your answer in your own words..."
                  className="flex-1 bg-transparent text-sm text-[#183153] placeholder:text-slate-400 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={sending || !freeText.trim()}
                  className="inline-flex h-9 items-center justify-center gap-1.5 rounded-full bg-[#204B51] px-4 text-xs font-bold text-white shadow-sm transition hover:bg-[#0D9488] disabled:cursor-not-allowed disabled:opacity-45"
                >
                  <Send className="h-3.5 w-3.5" />
                  Send
                </button>
              </div>
            </form>
          )}
          </section>
        </div>
      </main>

      {/* Interactive Explanation Pop-Up Modal */}
      <ExplanationModal
        isOpen={modalOpen}
        explanation={activeExplanation}
        activeQuestion={currentQuestion}
        loading={explaining}
        askingFollowUp={askingFollowUp}
        followUpHistory={followUpHistory}
        onClose={() => setModalOpen(false)}
        onChangeDepth={(depth) => handleOpenExplanation(depth, 'both')}
        onAskFollowUp={handleAskFollowUpInModal}
        onSelectAnswer={(opt) =>
          handleSubmitAnswer({
            text: opt.label,
            optionId: opt.id,
            optionLabel: opt.label,
            isHelp: false,
          })
        }
      />
    </div>
  );
}
