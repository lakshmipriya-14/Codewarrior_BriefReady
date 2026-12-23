import React, { useState } from 'react';
import {
  Check,
  Edit3,
  Layers,
  Loader2,
  RefreshCw,
  ShieldCheck,
  X,
} from 'lucide-react';
import StatusBadge from './StatusBadge.jsx';

export default function TechStackPanel({
  techStack,
  loading,
  regenerating,
  onRegenerate,
  onUpdateRecommendation,
}) {
  const [editingId, setEditingId] = useState(null);
  const [editName, setEditName] = useState('');
  const [editNote, setEditNote] = useState('');
  const [busyId, setBusyId] = useState(null);

  if (loading) {
    return (
      <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white p-8 shadow-card">
        <Loader2 className="h-5 w-5 animate-spin text-tealbrand" />
        <span className="ml-2.5 text-sm font-medium text-slate-600">
          Analyzing project requirements to recommend a right-sized stack...
        </span>
      </div>
    );
  }

  const recommendations = techStack?.recommendations || [];
  if (recommendations.length === 0) {
    return null;
  }

  // Group strictly by categories present in the recommendations
  const categories = [];
  recommendations.forEach((rec) => {
    if (!categories.includes(rec.category)) {
      categories.push(rec.category);
    }
  });

  async function act(recId, payload) {
    setBusyId(recId);
    try {
      await onUpdateRecommendation(recId, payload);
      if (editingId === recId) {
        setEditingId(null);
        setEditName('');
        setEditNote('');
      }
    } finally {
      setBusyId(null);
    }
  }

  function startEdit(rec) {
    setEditingId(rec.id);
    setEditName(rec.technology_name || '');
    setEditNote(rec.user_note || '');
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card sm:p-6">
      <div className="flex flex-col justify-between gap-3 border-b border-slate-100 pb-4 sm:flex-row sm:items-start">
        <div>
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-navy-50 text-navy">
              <Layers className="h-4 w-4" />
            </div>
            <div>
              <h3 className="text-base font-bold text-navy">
                Recommended Technology Stack for Your Project
              </h3>
              <p className="text-xs text-slate-500">
                Tailored to your project scope — separate from the tools powering BriefReady itself.
              </p>
            </div>
          </div>
          {techStack.summary && (
            <p className="mt-3 text-sm leading-relaxed text-slate-600">{techStack.summary}</p>
          )}
          <div className="mt-3 flex flex-wrap gap-2 text-[11px]">
            {techStack.project_complexity && (
              <span className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 font-semibold text-navy">
                Complexity: {techStack.project_complexity}
              </span>
            )}
            {techStack.expected_scale && (
              <span className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 font-medium text-slate-600">
                Scale: {techStack.expected_scale}
              </span>
            )}
          </div>
        </div>

        <button
          type="button"
          disabled={regenerating}
          onClick={onRegenerate}
          className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-navy transition hover:border-tealbrand/40 hover:bg-teal-50/40 disabled:opacity-60"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${regenerating ? 'animate-spin' : ''}`} />
          Refresh for Latest Scope
        </button>
      </div>

      {/* Advisory Disclaimer */}
      <div className="mt-4 flex items-start gap-2 rounded-xl border border-blue-200 bg-blue-50/60 px-3.5 py-2.5 text-xs text-slate-700">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
        <span>
          Every recommendation starts as <strong>Pending Confirmation</strong>. Accept, modify, or
          reject each item based on your team preferences and budget.
        </span>
      </div>

      {techStack.key_constraints?.length > 0 && (
        <div className="mt-4 flex flex-wrap items-center gap-1.5">
          <span className="text-[11px] font-semibold text-slate-500 mr-1">Key constraints:</span>
          {techStack.key_constraints.map((c, idx) => (
            <span
              key={idx}
              className="rounded-md bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-tealbrand-800"
            >
              {c}
            </span>
          ))}
        </div>
      )}

      {/* Categorized Recommendations */}
      <div className="mt-5 space-y-5">
        {categories.map((category) => {
          const items = recommendations.filter((r) => r.category === category);
          return (
            <div key={category}>
              <h4 className="mb-2.5 text-xs font-bold uppercase tracking-wider text-slate-500">
                {category}
              </h4>
              <div className="grid gap-3 md:grid-cols-2">
                {items.map((rec) => {
                  const isEditing = editingId === rec.id;
                  const isRejected = rec.status === 'REJECTED';
                  return (
                    <article
                      key={rec.id}
                      className={`flex flex-col justify-between rounded-xl border p-4 transition ${
                        isRejected
                          ? 'border-slate-200 bg-slate-50 opacity-75'
                          : rec.status === 'CONFIRMED' || rec.status === 'MODIFIED'
                          ? 'border-emerald-200 bg-emerald-50/20'
                          : 'border-slate-200 bg-white hover:border-tealbrand/40'
                      }`}
                    >
                      {isEditing ? (
                        <div className="space-y-2.5">
                          <label className="block text-[11px] font-bold text-slate-500">
                            Selected Technology
                          </label>
                          <input
                            type="text"
                            value={editName}
                            onChange={(e) => setEditName(e.target.value)}
                            className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-semibold text-navy focus:border-tealbrand focus:outline-none"
                          />
                          {rec.alternatives?.length > 0 && (
                            <div className="flex flex-wrap gap-1.5">
                              {rec.alternatives.map((alt, i) => (
                                <button
                                  key={i}
                                  type="button"
                                  onClick={() => setEditName(alt.name)}
                                  className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] font-medium text-navy hover:border-tealbrand hover:bg-teal-50"
                                >
                                  Use {alt.name}
                                </button>
                              ))}
                            </div>
                          )}
                          <input
                            type="text"
                            value={editNote}
                            onChange={(e) => setEditNote(e.target.value)}
                            placeholder="Optional note (e.g., preferred by team)"
                            className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs text-slate-700 focus:border-tealbrand focus:outline-none"
                          />
                          <div className="flex justify-end gap-2 pt-1">
                            <button
                              type="button"
                              onClick={() => setEditingId(null)}
                              className="rounded-lg px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100"
                            >
                              Cancel
                            </button>
                            <button
                              type="button"
                              disabled={busyId === rec.id || !editName.trim()}
                              onClick={() =>
                                act(rec.id, {
                                  technology_name: editName.trim(),
                                  user_note: editNote,
                                  status: 'MODIFIED',
                                })
                              }
                              className="rounded-lg bg-tealbrand px-3 py-1 text-xs font-semibold text-white hover:bg-tealbrand-700 disabled:opacity-50"
                            >
                              Save Choice
                            </button>
                          </div>
                        </div>
                      ) : (
                        <>
                          <div>
                            <div className="flex items-start justify-between gap-2">
                              <h5
                                className={`text-sm font-bold ${
                                  isRejected ? 'text-slate-500 line-through' : 'text-navy'
                                }`}
                              >
                                {rec.technology_name}
                              </h5>
                              <StatusBadge status={rec.status} small />
                            </div>
                            {rec.purpose && (
                              <p className="mt-1 text-xs font-medium text-tealbrand-800">
                                {rec.purpose}
                              </p>
                            )}
                            <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                              {rec.reason}
                            </p>
                            {rec.user_note && (
                              <p className="mt-1.5 rounded-lg bg-teal-50/70 px-2.5 py-1 text-[11px] font-medium text-tealbrand-800">
                                Note: {rec.user_note}
                              </p>
                            )}

                            {(rec.advantages?.length > 0 || rec.limitations?.length > 0) && (
                              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                                {rec.advantages?.length > 0 && (
                                  <div className="rounded-lg bg-slate-50 p-2">
                                    <div className="text-[10px] font-bold uppercase tracking-wide text-emerald-700">
                                      Advantages
                                    </div>
                                    <ul className="mt-1 space-y-0.5 text-[11px] text-slate-600">
                                      {rec.advantages.map((a, i) => (
                                        <li key={i}>• {a}</li>
                                      ))}
                                    </ul>
                                  </div>
                                )}
                                {rec.limitations?.length > 0 && (
                                  <div className="rounded-lg bg-slate-50 p-2">
                                    <div className="text-[10px] font-bold uppercase tracking-wide text-amber-700">
                                      Considerations
                                    </div>
                                    <ul className="mt-1 space-y-0.5 text-[11px] text-slate-600">
                                      {rec.limitations.map((l, i) => (
                                        <li key={i}>• {l}</li>
                                      ))}
                                    </ul>
                                  </div>
                                )}
                              </div>
                            )}

                            {rec.alternatives?.length > 0 && !isRejected && (
                              <div className="mt-2.5 text-[11px] text-slate-500">
                                <span className="font-semibold text-slate-700">Alternatives: </span>
                                {rec.alternatives.map((a) => `${a.name} (${a.note})`).join('; ')}
                              </div>
                            )}
                          </div>

                          <div className="mt-3.5 flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-3">
                            {rec.status !== 'CONFIRMED' && (
                              <button
                                type="button"
                                disabled={busyId === rec.id}
                                onClick={() => act(rec.id, { status: 'CONFIRMED' })}
                                className="inline-flex items-center gap-1 rounded-lg bg-tealbrand px-2.5 py-1 text-[11px] font-semibold text-white transition hover:bg-tealbrand-700 disabled:opacity-50"
                              >
                                <Check className="h-3 w-3" /> Accept
                              </button>
                            )}
                            <button
                              type="button"
                              disabled={busyId === rec.id}
                              onClick={() => startEdit(rec)}
                              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-navy transition hover:bg-slate-50"
                            >
                              <Edit3 className="h-3 w-3" /> Modify
                            </button>
                            {rec.status !== 'REJECTED' && (
                              <button
                                type="button"
                                disabled={busyId === rec.id}
                                onClick={() => act(rec.id, { status: 'REJECTED' })}
                                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-600 transition hover:border-rose-200 hover:bg-rose-50 hover:text-rose-700 disabled:opacity-50"
                              >
                                <X className="h-3 w-3" /> Reject
                              </button>
                            )}
                          </div>
                        </>
                      )}
                    </article>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
