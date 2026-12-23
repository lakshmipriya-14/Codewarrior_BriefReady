import React from 'react';
import { BookOpen, CornerDownLeft, Lightbulb, Loader2, Sparkles } from 'lucide-react';

export default function ExplanationPanel({
  explanation,
  loading,
  onChangeDepth,
  onReturnToQuestion,
  activeQuestion,
}) {
  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-200 bg-white p-8 text-center">
        <Loader2 className="h-6 w-6 animate-spin text-tealbrand" />
        <p className="mt-3 text-sm font-medium text-navy">Preparing a clear explanation...</p>
        <p className="mt-1 text-xs text-slate-500">Breaking down each choice in plain language.</p>
      </div>
    );
  }

  if (!explanation) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50/70 p-6 text-center">
        <div className="mx-auto flex h-10 w-10 items-center justify-center rounded-xl bg-teal-50 text-tealbrand">
          <BookOpen className="h-5 w-5" />
        </div>
        <h3 className="mt-3 text-sm font-semibold text-navy">Contextual Explanation</h3>
        <p className="mt-1.5 text-xs leading-relaxed text-slate-500">
          Unsure about a question or option? Click{' '}
          <span className="font-semibold text-navy">"Not sure? Explain this"</span> or{' '}
          <span className="font-semibold text-navy">"Why does this matter?"</span> during discovery
          to see a plain-language breakdown right here.
        </p>
      </div>
    );
  }

  const depths = [
    { key: 'brief', label: 'Brief' },
    { key: 'standard', label: 'Standard' },
    { key: 'detailed', label: 'Detailed + Examples' },
  ];

  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-teal-200 bg-gradient-to-b from-teal-50/60 to-white p-5 shadow-card">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-tealbrand text-white">
              <Lightbulb className="h-4 w-4" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-navy">Plain-Language Guide</h3>
              <p className="text-[11px] text-slate-500">
                Explanation depth adapts to your preference
              </p>
            </div>
          </div>
        </div>

        {/* Adaptive Depth Switcher */}
        {onChangeDepth && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {depths.map((d) => {
              const active = (explanation.depth || 'standard') === d.key;
              return (
                <button
                  key={d.key}
                  type="button"
                  onClick={() => onChangeDepth(d.key)}
                  className={`rounded-full px-2.5 py-1 text-[11px] font-semibold transition ${
                    active
                      ? 'bg-tealbrand text-white'
                      : 'border border-slate-200 bg-white text-slate-600 hover:border-tealbrand/40 hover:text-navy'
                  }`}
                >
                  {d.label}
                </button>
              );
            })}
          </div>
        )}

        <p className="mt-4 text-sm leading-relaxed text-slate-700">{explanation.summary}</p>

        {/* Option Breakdown */}
        {explanation.option_explanations?.length > 0 && (
          <div className="mt-4 space-y-2.5">
            <h4 className="text-xs font-bold uppercase tracking-wide text-slate-500">
              What Each Option Means
            </h4>
            {explanation.option_explanations.map((opt, idx) => (
              <div
                key={`${opt.label}-${idx}`}
                className="rounded-xl border border-slate-200 bg-white p-3"
              >
                <div className="text-xs font-bold text-navy">{opt.label}</div>
                <p className="mt-1 text-xs leading-relaxed text-slate-600">{opt.explanation}</p>
              </div>
            ))}
          </div>
        )}

        {/* Why does this matter? */}
        {explanation.why_it_matters && (
          <div className="mt-4 rounded-xl border border-blue-200 bg-blue-50/70 p-3.5">
            <div className="flex items-center gap-1.5 text-xs font-bold text-accent-700">
              <Sparkles className="h-3.5 w-3.5" />
              Why does this matter?
            </div>
            <p className="mt-1 text-xs leading-relaxed text-slate-700">
              {explanation.why_it_matters}
            </p>
          </div>
        )}

        {/* Examples */}
        {explanation.real_world_examples?.length > 0 && (
          <div className="mt-4">
            <h4 className="text-xs font-bold uppercase tracking-wide text-slate-500">
              Practical Examples
            </h4>
            <ul className="mt-2 space-y-1.5">
              {explanation.real_world_examples.map((ex, i) => (
                <li
                  key={i}
                  className="flex items-start gap-2 rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600"
                >
                  <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-tealbrand" />
                  <span>{ex}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Return to question */}
        {activeQuestion && onReturnToQuestion && (
          <button
            type="button"
            onClick={onReturnToQuestion}
            className="mt-5 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-navy px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-navy-600"
          >
            <CornerDownLeft className="h-3.5 w-3.5" />
            Return to the unanswered question
          </button>
        )}
      </div>
    </div>
  );
}
