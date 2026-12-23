import React from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  Check,
  Sparkles,
  X,
} from 'lucide-react';
import StatusBadge from './StatusBadge.jsx';
import {
  DiscoveryCoverageRing,
  RequirementCategoryCards,
  RequirementStatusDonut,
} from './RequirementCharts.jsx';

export default function LiveBriefPreview({
  projectId,
  project,
  metrics,
  requirementsItems = [],
  onQuickUpdateRequirement,
  updatingReqId,
}) {
  const confirmed = requirementsItems.filter((r) => r.status === 'CONFIRMED');
  const unclear = requirementsItems.filter((r) => r.status === 'UNCLEAR');
  const missing = requirementsItems.filter((r) => r.status === 'MISSING');
  const pending = requirementsItems.filter((r) => r.status === 'PENDING_CONFIRMATION');
  const areas = project?.requirement_areas || [];

  return (
    <div className="space-y-3.5">
      {/* Compact Dynamic Progress Ring */}
      <DiscoveryCoverageRing metrics={metrics} />

      {/* Clean Requirement Breakdown Donut (hidden when 0 items) */}
      <RequirementStatusDonut
        confirmed={confirmed.length}
        unclear={unclear.length}
        missing={missing.length}
        pending={pending.length}
      />

      {/* Compact Requirement Areas */}
      <RequirementCategoryCards areas={areas} requirementsItems={requirementsItems} />

      {/* Unclear / Contradiction Items (only when present) */}
      {unclear.length > 0 && (
        <section className="rounded-2xl border border-amber-200 bg-amber-50/50 p-3.5">
          <h4 className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-amber-800">
            <AlertTriangle className="h-3.5 w-3.5" />
            Needs Clarification ({unclear.length})
          </h4>
          <div className="mt-2 space-y-2">
            {unclear.map((req) => (
              <div key={req.id} className="rounded-xl border border-amber-200/80 bg-white p-2.5">
                <div className="text-xs font-semibold text-[#204B51]">{req.title}</div>
                <p className="mt-0.5 text-[11px] text-amber-900">
                  {req.contradiction_note || req.clarification_needed}
                </p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Pending Confirmation Suggestions (only when present) */}
      {pending.length > 0 && (
        <section className="rounded-2xl border border-[#3B82F6]/25 bg-[#E8F3FF]/45 p-3.5">
          <h4 className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-[#1D4ED8]">
            <Sparkles className="h-3.5 w-3.5" />
            Pending Confirmation ({pending.length})
          </h4>
          <div className="mt-2 space-y-2">
            {pending.map((req) => (
              <div key={req.id} className="rounded-xl border border-blue-200/80 bg-white p-2.5">
                <div className="text-xs font-semibold text-[#204B51]">{req.title}</div>
                <p className="mt-0.5 text-[11px] text-slate-600">{req.description}</p>
                {onQuickUpdateRequirement && (
                  <div className="mt-2 flex items-center gap-1.5">
                    <button
                      type="button"
                      disabled={updatingReqId === req.id}
                      onClick={() => onQuickUpdateRequirement(req.id, 'CONFIRMED')}
                      className="inline-flex items-center gap-1 rounded-lg bg-[#0D9488] px-2.5 py-1 text-[11px] font-semibold text-white transition hover:bg-[#204B51] disabled:opacity-50"
                    >
                      <Check className="h-3 w-3" /> Confirm
                    </button>
                    <button
                      type="button"
                      disabled={updatingReqId === req.id}
                      onClick={() => onQuickUpdateRequirement(req.id, 'REJECTED')}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-600 transition hover:bg-rose-50 hover:text-rose-700 disabled:opacity-50"
                    >
                      <X className="h-3 w-3" /> Reject
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Confirmed Requirements (only when at least 1 exists) */}
      {confirmed.length > 0 && (
        <section className="rounded-2xl border border-[#0D9488]/25 bg-white p-3.5 shadow-card">
          <h4 className="text-[11px] font-bold uppercase tracking-wide text-[#0D9488]">
            Confirmed ({confirmed.length})
          </h4>
          <div className="mt-2 space-y-2">
            {confirmed.map((req) => (
              <div
                key={req.id}
                className="flex items-start justify-between gap-2 rounded-xl bg-[#DDF5EF]/35 px-3 py-2"
              >
                <div className="min-w-0">
                  <div className="truncate text-xs font-semibold text-[#204B51]">{req.title}</div>
                  {req.source_evidence && (
                    <p className="mt-0.5 line-clamp-1 text-[10px] italic text-slate-500">
                      "{req.source_evidence}"
                    </p>
                  )}
                </div>
                <StatusBadge status="CONFIRMED" small />
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Clean Primary Action */}
      <Link
        to={`/projects/${projectId}/brief`}
        className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#204B51] px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition hover:bg-[#0D9488]"
      >
        Open Brief & Tech Stack
        <ArrowRight className="h-3.5 w-3.5" />
      </Link>
    </div>
  );
}
