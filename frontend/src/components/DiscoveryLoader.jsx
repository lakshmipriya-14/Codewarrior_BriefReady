import React from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  RotateCcw,
  X,
} from 'lucide-react';

const STAGES = [
  { key: 'understanding', label: 'Understanding your project idea...' },
  { key: 'areas', label: 'Identifying relevant requirement areas...' },
  { key: 'questions', label: 'Preparing contextual questions...' },
  { key: 'session', label: 'Organizing your discovery session...' },
];

export default function DiscoveryLoader({
  stageState,
  preview,
  idea,
  error,
  slowNotice,
  onRetry,
  onCancel,
}) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 backdrop-blur-sm"
      style={{
        background:
          'radial-gradient(circle at 25% 20%, rgba(221,245,239,0.92), rgba(232,243,255,0.94) 55%, rgba(248,250,252,0.96))',
      }}
      role="dialog"
      aria-modal="true"
      aria-labelledby="discovery-loader-title"
    >
      <div className="animate-br-fade-up relative w-full max-w-lg overflow-hidden rounded-3xl border border-[#0D9488]/15 bg-white p-6 shadow-mintcard sm:p-8">
        {/* Cancel / Close */}
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            aria-label="Cancel discovery initialization"
            className="absolute right-4 top-4 rounded-lg p-1.5 text-slate-400 transition hover:bg-[#E8F3FF] hover:text-[#204B51]"
          >
            <X className="h-4 w-4" />
          </button>
        )}

        {/* Mint Blue Connected-Nodes Animated Illustration */}
        <div
          className="mx-auto flex h-40 w-full max-w-xs items-center justify-center rounded-2xl"
          style={{
            background: 'linear-gradient(135deg, #DDF5EF 0%, #E8F3FF 100%)',
          }}
        >
          <svg
            viewBox="0 0 280 150"
            className="h-full w-full"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            aria-hidden="true"
          >
            {/* Subtle connecting lines */}
            <line
              x1="60"
              y1="42"
              x2="140"
              y2="75"
              stroke="#0D9488"
              strokeOpacity="0.55"
              strokeWidth="1.6"
              className={error ? '' : 'animate-br-dash'}
            />
            <line
              x1="220"
              y1="40"
              x2="140"
              y2="75"
              stroke="#3B82F6"
              strokeOpacity="0.55"
              strokeWidth="1.6"
              className={error ? '' : 'animate-br-dash'}
            />
            <line
              x1="58"
              y1="112"
              x2="140"
              y2="75"
              stroke="#3B82F6"
              strokeOpacity="0.45"
              strokeWidth="1.5"
              className={error ? '' : 'animate-br-dash'}
            />
            <line
              x1="222"
              y1="110"
              x2="140"
              y2="75"
              stroke="#0D9488"
              strokeOpacity="0.5"
              strokeWidth="1.5"
              className={error ? '' : 'animate-br-dash'}
            />
            <line
              x1="60"
              y1="42"
              x2="58"
              y2="112"
              stroke="#204B51"
              strokeOpacity="0.16"
              strokeWidth="1"
            />
            <line
              x1="220"
              y1="40"
              x2="222"
              y2="110"
              stroke="#204B51"
              strokeOpacity="0.16"
              strokeWidth="1"
            />

            {/* Pulse wave ring around central document icon */}
            {!error && (
              <circle
                cx="140"
                cy="75"
                r="30"
                stroke="#0D9488"
                strokeWidth="1.8"
                className="animate-br-pulse-ring"
              />
            )}

            {/* Floating node 1 (top left) */}
            <g className={error ? '' : 'animate-br-float'}>
              <circle cx="60" cy="42" r="11" fill="#FFFFFF" stroke="#0D9488" strokeWidth="1.6" />
              <circle cx="60" cy="42" r="3.8" fill="#0D9488" className={error ? '' : 'animate-br-glow'} />
            </g>

            {/* Floating node 2 (top right) */}
            <g className={error ? '' : 'animate-br-float-alt'}>
              <circle cx="220" cy="40" r="11" fill="#FFFFFF" stroke="#3B82F6" strokeWidth="1.6" />
              <circle cx="220" cy="40" r="3.8" fill="#3B82F6" className={error ? '' : 'animate-br-glow'} />
            </g>

            {/* Floating node 3 (bottom left) */}
            <g className={error ? '' : 'animate-br-float-alt'}>
              <circle cx="58" cy="112" r="9.5" fill="#FFFFFF" stroke="#3B82F6" strokeWidth="1.5" />
              <circle cx="58" cy="112" r="3.2" fill="#3B82F6" opacity="0.85" />
            </g>

            {/* Floating node 4 (bottom right) */}
            <g className={error ? '' : 'animate-br-float'}>
              <circle cx="222" cy="110" r="9.5" fill="#FFFFFF" stroke="#0D9488" strokeWidth="1.5" />
              <circle cx="222" cy="110" r="3.2" fill="#0D9488" opacity="0.9" />
            </g>

            {/* Small glowing accent dots */}
            <circle cx="102" cy="56" r="2.6" fill="#0D9488" className={error ? '' : 'animate-br-glow'} />
            <circle cx="182" cy="58" r="2.6" fill="#3B82F6" className={error ? '' : 'animate-br-glow'} />
            <circle cx="104" cy="96" r="2.2" fill="#3B82F6" opacity="0.7" />
            <circle cx="180" cy="95" r="2.2" fill="#0D9488" opacity="0.7" />

            {/* Central project / document icon */}
            <rect
              x="114"
              y="47"
              width="52"
              height="56"
              rx="12"
              fill="#204B51"
            />
            <path
              d="M129 63H145L151 69V87C151 88.6569 149.657 90 148 90H129C127.343 90 126 88.6569 126 87V66C126 64.3431 127.343 63 129 63Z"
              stroke="#FFFFFF"
              strokeWidth="1.9"
              strokeLinejoin="round"
            />
            <path d="M144 63V70H151" stroke="#DDF5EF" strokeWidth="1.7" strokeLinejoin="round" />
            <path d="M131 76H145" stroke="#DDF5EF" strokeWidth="1.8" strokeLinecap="round" />
            <path d="M131 82H141" stroke="#93C5FD" strokeWidth="1.8" strokeLinecap="round" />
          </svg>
        </div>

        {/* Heading & Supporting Text */}
        <div className="mt-5 text-center">
          <h2
            id="discovery-loader-title"
            className="text-xl font-extrabold tracking-tight text-[#204B51]"
          >
            {error ? 'Unable to Start Discovery' : 'Understanding Your Project'}
          </h2>
          <p className="mx-auto mt-1.5 max-w-sm text-xs leading-relaxed text-slate-600 sm:text-sm">
            {error
              ? error
              : "We're exploring your idea and preparing relevant questions to help define your project clearly."}
          </p>
        </div>

        {/* Live Project Idea Snippet */}
        {idea && (
          <div className="mt-4 rounded-xl border border-[#204B51]/10 bg-[#F8FAFC] px-3.5 py-2 text-center text-xs text-slate-600">
            <span className="font-semibold text-[#204B51]">Idea: </span>
            <span className="line-clamp-2 italic">"{idea}"</span>
          </div>
        )}

        {/* Detected Preview Pill once backend actually returns Stage 1 */}
        {preview?.category && !error && (
          <div className="animate-br-fade-up mt-3 flex flex-wrap items-center justify-center gap-1.5">
            <span className="rounded-full bg-[#DDF5EF] px-3 py-1 text-[11px] font-bold text-[#204B51]">
              {preview.category}
            </span>
            {preview.domain && (
              <span className="rounded-full bg-[#E8F3FF] px-3 py-1 text-[11px] font-semibold text-[#2563EB]">
                {preview.domain}
              </span>
            )}
          </div>
        )}

        {/* Truthful Stage Checklist (no fake percentages!) */}
        {!error ? (
          <div className="mt-5 space-y-2 rounded-2xl border border-slate-100 bg-[#F8FAFC] p-4">
            {STAGES.map((stage) => {
              const st = stageState?.[stage.key] || { status: 'pending', message: stage.label };
              const isDone = st.status === 'done';
              const isActive = st.status === 'active';
              return (
                <div
                  key={stage.key}
                  className={`flex items-center gap-2.5 text-xs transition ${
                    isDone
                      ? 'font-semibold text-[#204B51]'
                      : isActive
                      ? 'font-semibold text-[#0D9488]'
                      : 'text-slate-400'
                  }`}
                >
                  {isDone ? (
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-[#0D9488]" />
                  ) : isActive ? (
                    <Loader2 className="h-4 w-4 shrink-0 animate-spin text-[#3B82F6]" />
                  ) : (
                    <span className="ml-0.5 mr-0.5 h-3 w-3 shrink-0 rounded-full border-2 border-slate-200 bg-white" />
                  )}
                  <span>{st.message || stage.label}</span>
                </div>
              );
            })}
            {slowNotice && (
              <p className="mt-2 border-t border-slate-200/70 pt-2 text-[11px] text-slate-500">
                Still working on a thoughtful analysis — your request is active and will appear as
                soon as it completes.
              </p>
            )}
          </div>
        ) : (
          <div className="mt-5 rounded-2xl border border-rose-200 bg-rose-50/70 p-4 text-center">
            <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-rose-700">
              <AlertCircle className="h-4 w-4" />
              Your project idea has been preserved below so nothing is lost.
            </div>
            <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
              {onRetry && (
                <button
                  type="button"
                  onClick={onRetry}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#204B51] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#0D9488]"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Try Again
                </button>
              )}
              {onCancel && (
                <button
                  type="button"
                  onClick={onCancel}
                  className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Edit Idea
                </button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
