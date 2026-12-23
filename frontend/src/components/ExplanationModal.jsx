import React, { useEffect, useState } from 'react';
import {
  BookOpen,
  Check,
  Loader2,
  MessageCircleQuestion,
  Send,
  Sparkles,
  X,
} from 'lucide-react';

export default function ExplanationModal({
  isOpen,
  explanation,
  activeQuestion,
  loading,
  askingFollowUp,
  followUpHistory = [],
  onClose,
  onChangeDepth,
  onAskFollowUp,
  onSelectAnswer,
}) {
  const [followUpText, setFollowUpText] = useState('');

  useEffect(() => {
    if (!isOpen) return undefined;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose?.();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const depths = [
    { key: 'brief', label: 'Brief' },
    { key: 'standard', label: 'Standard' },
    { key: 'detailed', label: 'Detailed + Examples' },
  ];

  const selectableOptions = (activeQuestion?.options || []).filter((o) => !o.is_help_option);
  const currentDepth = explanation?.depth || 'standard';

  function handleFollowUpSubmit(e) {
    e.preventDefault();
    const clean = followUpText.trim();
    if (!clean || askingFollowUp) return;
    onAskFollowUp?.(clean);
    setFollowUpText('');
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#183153]/40 p-3 backdrop-blur-sm sm:p-5"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-labelledby="explanation-modal-title"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="animate-br-fade-up flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-3xl border border-[#0D9488]/20 bg-white shadow-mintcard"
      >
        {/* Modal Header */}
        <div className="flex shrink-0 items-start justify-between gap-3 border-b border-slate-100 bg-gradient-to-r from-[#DDF5EF]/75 via-white to-[#E8F3FF]/75 px-5 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-[#204B51] text-white shadow-sm">
              <BookOpen className="h-5 w-5 text-[#DDF5EF]" />
            </div>
            <div>
              <h2
                id="explanation-modal-title"
                className="text-base font-extrabold text-[#183153]"
              >
                Plain-Language Guide
              </h2>
              <p className="text-xs text-slate-600">
                Understand the options, ask a follow-up question, or pick your answer below.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close explanation"
            className="rounded-xl p-1.5 text-slate-400 transition hover:bg-white hover:text-[#204B51]"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Scrollable Modal Body */}
        <div className="workspace-scroll flex-1 space-y-4 overflow-y-auto px-5 py-5 sm:px-6">
          {/* Active Question Reference */}
          {activeQuestion?.question_text && (
            <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] px-4 py-3">
              <div className="text-[10px] font-bold uppercase tracking-wider text-[#0D9488]">
                Current Question • {activeQuestion.area}
              </div>
              <p className="mt-1 text-sm font-bold text-[#183153]">
                {activeQuestion.question_text}
              </p>
            </div>
          )}

          {/* Depth Switcher */}
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="mr-1 text-[11px] font-semibold text-slate-400">Depth:</span>
            {depths.map((d) => (
              <button
                key={d.key}
                type="button"
                disabled={loading}
                onClick={() => onChangeDepth?.(d.key)}
                className={`rounded-full px-3 py-1 text-[11px] font-semibold transition ${
                  currentDepth === d.key
                    ? 'bg-[#0D9488] text-white shadow-sm'
                    : 'border border-slate-200 bg-white text-slate-600 hover:border-[#0D9488]/40 hover:text-[#204B51]'
                }`}
              >
                {d.label}
              </button>
            ))}
          </div>

          {loading ? (
            <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#0D9488]/30 bg-[#DDF5EF]/25 py-10">
              <Loader2 className="h-6 w-6 animate-spin text-[#0D9488]" />
              <p className="mt-2.5 text-xs font-semibold text-[#204B51]">
                Preparing a clear explanation...
              </p>
            </div>
          ) : (
            explanation && (
              <>
                <p className="text-sm leading-relaxed text-slate-700">{explanation.summary}</p>

                {/* Option Cards (clickable to choose right away!) */}
                {explanation.option_explanations?.length > 0 && (
                  <div className="space-y-2.5">
                    <h3 className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                      What each option means — click any to answer
                    </h3>
                    {explanation.option_explanations.map((opt, idx) => {
                      const matchedOpt = selectableOptions.find(
                        (s) =>
                          s.label.toLowerCase().trim() === (opt.label || '').toLowerCase().trim()
                      );
                      return (
                        <div
                          key={`${opt.label}-${idx}`}
                          className="group rounded-2xl border border-slate-200 bg-white p-3.5 transition hover:border-[#0D9488] hover:bg-[#DDF5EF]/25"
                        >
                          <div className="flex items-start justify-between gap-3">
                            <div className="min-w-0">
                              <div className="text-sm font-bold text-[#183153]">{opt.label}</div>
                              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                                {opt.explanation}
                              </p>
                            </div>
                            {matchedOpt && onSelectAnswer && (
                              <button
                                type="button"
                                onClick={() => onSelectAnswer(matchedOpt)}
                                className="inline-flex shrink-0 items-center gap-1 rounded-full bg-[#204B51] px-3 py-1.5 text-[11px] font-semibold text-white transition hover:bg-[#0D9488]"
                              >
                                <Check className="h-3 w-3" />
                                Choose
                              </button>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}

                {/* Why does this matter? */}
                {explanation.why_it_matters && (
                  <div className="rounded-2xl border border-[#3B82F6]/20 bg-[#E8F3FF]/65 p-4">
                    <div className="flex items-center gap-1.5 text-xs font-bold text-[#1D4ED8]">
                      <Sparkles className="h-3.5 w-3.5" />
                      Why does this matter?
                    </div>
                    <p className="mt-1 text-xs leading-relaxed text-slate-700">
                      {explanation.why_it_matters}
                    </p>
                  </div>
                )}

                {/* Practical Examples */}
                {explanation.real_world_examples?.length > 0 && (
                  <div>
                    <h3 className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                      Practical Examples
                    </h3>
                    <ul className="mt-2 space-y-1.5">
                      {explanation.real_world_examples.map((ex, i) => (
                        <li
                          key={i}
                          className="flex items-start gap-2 rounded-xl bg-slate-50 px-3.5 py-2 text-xs text-slate-700"
                        >
                          <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#0D9488]" />
                          <span>{ex}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </>
            )
          )}

          {/* Follow-up Q&A inside the Popup */}
          {(followUpHistory.length > 0 || askingFollowUp) && (
            <div className="space-y-2.5 border-t border-slate-100 pt-4">
              <h3 className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#0D9488]">
                <MessageCircleQuestion className="h-3.5 w-3.5" />
                Your Follow-Up Questions
              </h3>
              {followUpHistory.map((item, idx) => (
                <div key={idx} className="space-y-2">
                  <div className="flex justify-end">
                    <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-[#204B51] px-3.5 py-2 text-xs font-medium text-white">
                      {item.question}
                    </div>
                  </div>
                  <div className="rounded-2xl rounded-tl-sm border border-[#0D9488]/25 bg-[#DDF5EF]/35 px-3.5 py-2.5 text-xs leading-relaxed text-slate-700">
                    <p className="font-medium text-[#183153]">{item.answer.summary}</p>
                    {item.answer.why_it_matters && (
                      <p className="mt-1 text-slate-600">{item.answer.why_it_matters}</p>
                    )}
                  </div>
                </div>
              ))}
              {askingFollowUp && (
                <div className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs text-slate-600">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-[#0D9488]" />
                  Answering your question...
                </div>
              )}
            </div>
          )}
        </div>

        {/* Modal Footer: Ask a Question + Quick Answer / Close */}
        <div className="shrink-0 space-y-2.5 border-t border-slate-200/80 bg-[#F8FAFC] px-5 py-3.5 sm:px-6">
          <form onSubmit={handleFollowUpSubmit} className="flex items-center gap-2">
            <div className="flex flex-1 items-center gap-2 rounded-full border border-slate-200 bg-white p-1 pl-4 shadow-sm focus-within:border-[#0D9488] focus-within:ring-4 focus-within:ring-[#DDF5EF]">
              <input
                type="text"
                value={followUpText}
                onChange={(e) => setFollowUpText(e.target.value)}
                disabled={askingFollowUp}
                placeholder="Ask a question about these options..."
                className="flex-1 bg-transparent text-xs text-[#183153] placeholder:text-slate-400 focus:outline-none sm:text-sm"
              />
              <button
                type="submit"
                disabled={askingFollowUp || !followUpText.trim()}
                className="inline-flex h-8 items-center gap-1 rounded-full bg-[#0D9488] px-3.5 text-xs font-bold text-white transition hover:bg-[#204B51] disabled:opacity-45"
              >
                <Send className="h-3 w-3" />
                Ask
              </button>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="shrink-0 rounded-full border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-[#204B51] hover:bg-slate-100"
            >
              Back to Chat
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
