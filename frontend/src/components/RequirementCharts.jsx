import React from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  CircleDashed,
  Clock3,
  Layers,
  Sparkles,
} from 'lucide-react';

/**
 * Compact Mint Blue SVG Progress Ring reflecting actual discovered coverage.
 * Returns null if there are no relevant areas yet.
 */
export function DiscoveryCoverageRing({ metrics }) {
  if (!metrics || !metrics.relevant_areas_count) return null;

  const pct = Math.max(0, Math.min(100, Number(metrics.coverage_percent || 0)));
  const size = 76;
  const stroke = 7;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (pct / 100) * circumference;

  return (
    <div className="flex items-center gap-3.5 rounded-2xl border border-[#0D9488]/20 bg-gradient-to-br from-[#DDF5EF]/75 to-[#E8F3FF]/70 p-3.5">
      <div className="relative shrink-0" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90" aria-hidden="true">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={stroke}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="#0D9488"
            strokeWidth={stroke}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className="transition-all duration-500"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-sm font-extrabold text-[#204B51]">{metrics.areas_explored}</span>
          <span className="text-[9px] font-semibold uppercase tracking-wide text-slate-500">
            of {metrics.relevant_areas_count}
          </span>
        </div>
      </div>
      <div className="min-w-0">
        <div className="text-[11px] font-bold uppercase tracking-wide text-[#0D9488]">
          {metrics.stage || 'Discovery Active'}
        </div>
        <div className="mt-0.5 text-xs font-bold text-[#204B51]">
          {metrics.areas_explored === 0
            ? 'Ready to capture your first decision'
            : `${metrics.areas_explored} area${metrics.areas_explored === 1 ? '' : 's'} clarified`}
        </div>
        <p className="mt-0.5 text-[11px] text-slate-600">
          {metrics.areas_remaining > 0
            ? `${metrics.areas_remaining} remaining to explore`
            : 'All core areas explored'}
          {metrics.skipped_areas_count > 0
            ? ` • ${metrics.skipped_areas_count} skipped`
            : ''}
        </p>
      </div>
    </div>
  );
}

/**
 * Clean SVG Donut Chart displaying live requirement status distribution.
 * Hidden completely when there are zero requirement items.
 */
export function RequirementStatusDonut({ confirmed, unclear, missing, pending }) {
  const segments = [
    { key: 'confirmed', label: 'Confirmed', value: confirmed, color: '#0D9488' },
    { key: 'unclear', label: 'Unclear', value: unclear, color: '#D97706' },
    { key: 'pending', label: 'Pending', value: pending, color: '#3B82F6' },
    { key: 'missing', label: 'To Explore', value: missing, color: '#CBD5E1' },
  ].filter((s) => s.value > 0);

  const total = segments.reduce((sum, s) => sum + s.value, 0);
  if (total === 0) return null;

  const size = 104;
  const stroke = 14;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;

  let cumulative = 0;

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card">
      <h4 className="text-xs font-bold uppercase tracking-wide text-[#204B51]">
        Requirement Breakdown
      </h4>
      <div className="mt-3 flex items-center gap-4">
        <div className="relative shrink-0" style={{ width: size, height: size }}>
          <svg width={size} height={size} className="-rotate-90" aria-label="Requirement status chart">
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              stroke="#F1F5F9"
              strokeWidth={stroke}
            />
            {segments.map((seg) => {
              const frac = seg.value / total;
              const dash = frac * circumference;
              const dashOffset = -cumulative * circumference;
              cumulative += frac;
              return (
                <circle
                  key={seg.key}
                  cx={size / 2}
                  cy={size / 2}
                  r={radius}
                  fill="none"
                  stroke={seg.color}
                  strokeWidth={stroke}
                  strokeDasharray={`${dash} ${circumference}`}
                  strokeDashoffset={dashOffset}
                  className="transition-all duration-500"
                />
              );
            })}
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-base font-extrabold text-[#204B51]">{total}</span>
            <span className="text-[9px] font-semibold uppercase tracking-wide text-slate-400">
              Items
            </span>
          </div>
        </div>

        <ul className="flex-1 space-y-1.5 text-xs">
          {segments.map((seg) => (
            <li key={seg.key} className="flex items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 text-slate-600">
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ backgroundColor: seg.color }}
                />
                {seg.label}
              </span>
              <span className="font-bold text-[#204B51]">{seg.value}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

/**
 * Compact visual step indicator showing where the project sits in the BriefReady flow.
 */
export function WorkflowStepVisual({ currentStage = 'discover' }) {
  const steps = [
    { key: 'idea', label: 'Idea' },
    { key: 'discover', label: 'Discover' },
    { key: 'review', label: 'Review' },
    { key: 'brief', label: 'Brief' },
  ];
  const activeIdx = Math.max(
    steps.findIndex((s) => s.key === currentStage),
    0
  );

  return (
    <div className="flex items-center gap-1 rounded-xl border border-slate-200 bg-white px-2.5 py-2 shadow-card">
      {steps.map((step, idx) => {
        const done = idx < activeIdx;
        const active = idx === activeIdx;
        return (
          <React.Fragment key={step.key}>
            <div className="flex items-center gap-1.5">
              <span
                className={`flex h-5 w-5 items-center justify-center rounded-full text-[10px] font-bold ${
                  done
                    ? 'bg-[#DDF5EF] text-[#0D9488]'
                    : active
                    ? 'bg-[#204B51] text-white'
                    : 'bg-slate-100 text-slate-400'
                }`}
              >
                {done ? '✓' : idx + 1}
              </span>
              <span
                className={`text-[11px] font-semibold ${
                  active ? 'text-[#204B51]' : done ? 'text-[#0D9488]' : 'text-slate-400'
                }`}
              >
                {step.label}
              </span>
            </div>
            {idx < steps.length - 1 && (
              <div
                className={`h-0.5 flex-1 rounded-full ${
                  idx < activeIdx ? 'bg-[#0D9488]' : 'bg-slate-200'
                }`}
              />
            )}
          </React.Fragment>
        );
      })}
    </div>
  );
}

/**
 * Compact category cards displaying requirement areas with visual status indicators.
 */
export function RequirementCategoryCards({ areas = [], requirementsItems = [] }) {
  if (!areas || areas.length === 0) return null;

  const statusForArea = (area) => {
    const matches = requirementsItems.filter(
      (r) =>
        r.req_key === `area_${area.key}` ||
        (r.area || '').toLowerCase() === (area.name || '').toLowerCase()
    );
    if (matches.some((r) => r.status === 'UNCLEAR')) return 'UNCLEAR';
    if (matches.some((r) => r.status === 'CONFIRMED')) return 'CONFIRMED';
    if (matches.some((r) => r.status === 'PENDING_CONFIRMATION')) return 'PENDING_CONFIRMATION';
    return 'MISSING';
  };

  const iconMap = {
    CONFIRMED: <CheckCircle2 className="h-3.5 w-3.5 text-[#0D9488]" />,
    UNCLEAR: <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />,
    PENDING_CONFIRMATION: <Sparkles className="h-3.5 w-3.5 text-[#3B82F6]" />,
    MISSING: <CircleDashed className="h-3.5 w-3.5 text-slate-400" />,
  };

  const styleMap = {
    CONFIRMED: 'border-[#0D9488]/30 bg-[#DDF5EF]/45 text-[#204B51]',
    UNCLEAR: 'border-amber-200 bg-amber-50/70 text-amber-900',
    PENDING_CONFIRMATION: 'border-[#3B82F6]/30 bg-[#E8F3FF]/60 text-[#1E3A8A]',
    MISSING: 'border-slate-200 bg-slate-50/80 text-slate-600',
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-3.5 shadow-card">
      <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-[#204B51]">
        <Layers className="h-3.5 w-3.5 text-[#0D9488]" />
        Requirement Areas
      </div>
      <div className="mt-2.5 flex flex-wrap gap-1.5">
        {areas.map((area) => {
          const st = statusForArea(area);
          return (
            <div
              key={area.key || area.name}
              title={area.description}
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold transition ${styleMap[st]}`}
            >
              <span className="shrink-0">{iconMap[st]}</span>
              <span>{area.name}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/**
 * Compact technology summary chip card shown only when recommendations exist.
 */
export function TechSummaryCard({ techStack }) {
  const recs = (techStack?.recommendations || []).filter((r) => r.status !== 'REJECTED');
  if (recs.length === 0) return null;

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card">
      <div className="flex items-center justify-between gap-2">
        <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-[#204B51]">
          <Clock3 className="h-3.5 w-3.5 text-[#3B82F6]" />
          Tech Stack Suggestions
        </span>
        <span className="rounded-full bg-[#E8F3FF] px-2 py-0.5 text-[10px] font-bold text-[#2563EB]">
          {recs.length} items
        </span>
      </div>
      <div className="mt-2.5 flex flex-wrap gap-1.5">
        {recs.slice(0, 6).map((rec) => (
          <span
            key={rec.id}
            className="rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-medium text-[#204B51]"
          >
            {rec.category}: {rec.technology_name}
          </span>
        ))}
      </div>
    </div>
  );
}
