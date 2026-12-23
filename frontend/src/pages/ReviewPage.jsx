import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  Check,
  Edit3,
  Loader2,
  Plus,
  Quote,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react';
import WorkspaceHeader from '../components/WorkspaceHeader.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import {
  createRequirement,
  deleteRequirement,
  extractErrorMessage,
  getConversation,
  getProject,
  getRequirements,
  updateRequirement,
} from '../api/client.js';

const SECTIONS = [
  {
    key: 'unclear',
    status: 'UNCLEAR',
    title: 'Unclear Requirements & Contradictions',
    subtitle: 'Items mentioned by you that need measurable targets or conflict resolution.',
  },
  {
    key: 'pending_confirmation',
    status: 'PENDING_CONFIRMATION',
    title: 'Pending-Confirmation Suggestions',
    subtitle: 'Helpful possibilities suggested automatically — confirm or reject each before finalizing.',
  },
  {
    key: 'confirmed',
    status: 'CONFIRMED',
    title: 'Confirmed Requirements',
    subtitle: 'Explicitly stated or approved by you, linked to exact source evidence.',
  },
  {
    key: 'missing',
    status: 'MISSING',
    title: 'Missing Information',
    subtitle: 'Relevant areas that have not yet been answered during discovery.',
  },
  {
    key: 'rejected',
    status: 'REJECTED',
    title: 'Rejected Suggestions',
    subtitle: 'Items intentionally excluded from the current project scope.',
  },
];

export default function ReviewPage() {
  const { projectId } = useParams();
  const [project, setProject] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [grouped, setGrouped] = useState({
    confirmed: [],
    unclear: [],
    missing: [],
    pending_confirmation: [],
    rejected: [],
    counts: {},
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [filter, setFilter] = useState('ALL');
  const [busyId, setBusyId] = useState(null);

  // Edit modal/inline state
  const [editingReq, setEditingReq] = useState(null);
  const [showAddForm, setShowAddForm] = useState(false);
  const [newReq, setNewReq] = useState({
    area: 'General',
    title: '',
    description: '',
    status: 'CONFIRMED',
    priority: 'medium',
  });

  async function refresh() {
    const [proj, conv, reqs] = await Promise.all([
      getProject(projectId),
      getConversation(projectId),
      getRequirements(projectId),
    ]);
    setProject(proj);
    setMetrics(conv.discovery_metrics || null);
    setGrouped(reqs);
  }

  useEffect(() => {
    let active = true;
    setLoading(true);
    refresh()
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

  async function handleStatusChange(reqId, status) {
    setBusyId(reqId);
    setError('');
    try {
      await updateRequirement(reqId, { status });
      await refresh();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  }

  async function handleSaveEdit(e) {
    e.preventDefault();
    if (!editingReq) return;
    setBusyId(editingReq.id);
    setError('');
    try {
      await updateRequirement(editingReq.id, {
        title: editingReq.title,
        description: editingReq.description,
        area: editingReq.area,
        status: editingReq.status,
        priority: editingReq.priority,
      });
      setEditingReq(null);
      await refresh();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  }

  async function handleAddRequirement(e) {
    e.preventDefault();
    if (!newReq.title.trim()) return;
    setError('');
    try {
      await createRequirement(projectId, newReq);
      setNewReq({ area: 'General', title: '', description: '', status: 'CONFIRMED', priority: 'medium' });
      setShowAddForm(false);
      await refresh();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  }

  async function handleDelete(reqId) {
    setBusyId(reqId);
    setError('');
    try {
      await deleteRequirement(reqId);
      await refresh();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  }

  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-surface">
        <Loader2 className="h-8 w-8 animate-spin text-tealbrand" />
        <p className="mt-3 text-sm font-semibold text-navy">Loading requirement review...</p>
      </div>
    );
  }

  const counts = grouped.counts || {};
  const visibleSections =
    filter === 'ALL' ? SECTIONS : SECTIONS.filter((s) => s.status === filter);

  return (
    <div className="bg-br-workspace min-h-screen">
      <WorkspaceHeader
        project={project}
        metrics={metrics}
        aiMode={project?.ai_mode}
        activeTab="review"
        onProjectUpdated={() => {
          refresh().catch(() => {});
        }}
      />

      <main className="mx-auto max-w-6xl px-4 py-7 sm:px-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <h2 className="text-2xl font-bold text-navy">Requirement Review Dashboard</h2>
            <p className="mt-1 text-sm text-slate-600">
              Verify every extracted requirement, resolve unclear items, and decide which
              suggestions belong in the final brief.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setShowAddForm((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-xs font-semibold text-navy hover:bg-slate-50"
            >
              <Plus className="h-4 w-4" /> Add Requirement
            </button>
            <Link
              to={`/projects/${projectId}/brief`}
              className="inline-flex items-center gap-1.5 rounded-xl bg-navy px-4 py-2.5 text-xs font-semibold text-white hover:bg-navy-600"
            >
              Proceed to Brief <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>

        {/* Summary Filter Cards */}
        <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-5">
          {[
            { key: 'ALL', label: 'All Items', count: Object.values(counts).reduce((a, b) => a + b, 0) },
            { key: 'CONFIRMED', label: 'Confirmed', count: counts.confirmed || 0 },
            { key: 'UNCLEAR', label: 'Unclear', count: counts.unclear || 0 },
            { key: 'MISSING', label: 'Missing', count: counts.missing || 0 },
            { key: 'PENDING_CONFIRMATION', label: 'Pending', count: counts.pending_confirmation || 0 },
          ].map((tile) => (
            <button
              key={tile.key}
              type="button"
              onClick={() => setFilter(tile.key)}
              className={`rounded-2xl border p-4 text-left transition ${
                filter === tile.key
                  ? 'border-navy bg-navy text-white shadow-sm'
                  : 'border-slate-200 bg-white text-navy hover:border-tealbrand/40'
              }`}
            >
              <div className="text-2xl font-bold leading-none">{tile.count}</div>
              <div
                className={`mt-1 text-xs font-medium ${
                  filter === tile.key ? 'text-teal-200' : 'text-slate-500'
                }`}
              >
                {tile.label}
              </div>
            </button>
          ))}
        </div>

        {error && (
          <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700">
            {error}
          </div>
        )}

        {/* Add Requirement Form */}
        {showAddForm && (
          <form
            onSubmit={handleAddRequirement}
            className="mt-6 rounded-2xl border border-teal-200 bg-white p-5 shadow-card"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-navy">Add Requirement Manually</h3>
              <button
                type="button"
                onClick={() => setShowAddForm(false)}
                className="text-slate-400 hover:text-navy"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <input
                type="text"
                required
                placeholder="Requirement title"
                value={newReq.title}
                onChange={(e) => setNewReq({ ...newReq, title: e.target.value })}
                className="rounded-xl border border-slate-300 px-3 py-2 text-sm text-navy focus:border-tealbrand focus:outline-none"
              />
              <input
                type="text"
                placeholder="Area (e.g., Payments, Security, Admin)"
                value={newReq.area}
                onChange={(e) => setNewReq({ ...newReq, area: e.target.value })}
                className="rounded-xl border border-slate-300 px-3 py-2 text-sm text-navy focus:border-tealbrand focus:outline-none"
              />
              <textarea
                rows={2}
                placeholder="Clear description or measurable acceptance expectation"
                value={newReq.description}
                onChange={(e) => setNewReq({ ...newReq, description: e.target.value })}
                className="rounded-xl border border-slate-300 px-3 py-2 text-sm text-navy focus:border-tealbrand focus:outline-none sm:col-span-2"
              />
            </div>
            <div className="mt-3 flex justify-end gap-2">
              <button
                type="submit"
                className="rounded-xl bg-tealbrand px-4 py-2 text-xs font-semibold text-white hover:bg-tealbrand-700"
              >
                Save Confirmed Requirement
              </button>
            </div>
          </form>
        )}

        {/* Grouped Sections (strict conditional display — omit empty sections) */}
        <div className="mt-7 space-y-6">
          {visibleSections.map((section) => {
            const items = grouped[section.key] || [];
            if (items.length === 0) {
              return null;
            }
            return (
              <section key={section.key}>
                <div className="mb-3 flex items-baseline justify-between gap-2">
                  <div>
                    <h3 className="text-base font-bold text-navy">
                      {section.title}{' '}
                      <span className="ml-1 text-sm font-normal text-slate-400">
                        ({items.length})
                      </span>
                    </h3>
                    <p className="text-xs text-slate-500">{section.subtitle}</p>
                  </div>
                </div>

                <div className="grid gap-3 md:grid-cols-2">
                    {items.map((req) => (
                      <article
                        key={req.id}
                        className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-4 shadow-card"
                      >
                        {editingReq?.id === req.id ? (
                          <form onSubmit={handleSaveEdit} className="space-y-2.5">
                            <input
                              type="text"
                              value={editingReq.title}
                              onChange={(e) =>
                                setEditingReq({ ...editingReq, title: e.target.value })
                              }
                              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-semibold text-navy"
                            />
                            <textarea
                              rows={2}
                              value={editingReq.description}
                              onChange={(e) =>
                                setEditingReq({ ...editingReq, description: e.target.value })
                              }
                              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs text-slate-700"
                            />
                            <div className="flex items-center justify-between gap-2">
                              <select
                                value={editingReq.status}
                                onChange={(e) =>
                                  setEditingReq({ ...editingReq, status: e.target.value })
                                }
                                className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs text-navy"
                              >
                                <option value="CONFIRMED">Confirmed</option>
                                <option value="UNCLEAR">Unclear</option>
                                <option value="MISSING">Missing</option>
                                <option value="PENDING_CONFIRMATION">Pending Confirmation</option>
                                <option value="REJECTED">Rejected</option>
                              </select>
                              <div className="flex gap-1.5">
                                <button
                                  type="button"
                                  onClick={() => setEditingReq(null)}
                                  className="rounded-lg px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100"
                                >
                                  Cancel
                                </button>
                                <button
                                  type="submit"
                                  disabled={busyId === req.id}
                                  className="rounded-lg bg-tealbrand px-3 py-1 text-xs font-semibold text-white"
                                >
                                  Save
                                </button>
                              </div>
                            </div>
                          </form>
                        ) : (
                          <>
                            <div>
                              <div className="flex flex-wrap items-start justify-between gap-2">
                                <div>
                                  <span className="text-[10px] font-bold uppercase tracking-wide text-slate-400">
                                    {req.area}
                                  </span>
                                  <h4 className="text-sm font-bold text-navy">{req.title}</h4>
                                </div>
                                <StatusBadge status={req.status} small />
                              </div>

                              {req.origin === 'ai_suggestion' && (
                                <span className="mt-1.5 inline-flex items-center gap-1 rounded-md bg-blue-50 px-2 py-0.5 text-[10px] font-semibold text-blue-700">
                                  <Sparkles className="h-3 w-3" />
                                  Suggested option — requires your approval
                                </span>
                              )}

                              <p className="mt-2 text-xs leading-relaxed text-slate-600">
                                {req.description}
                              </p>

                              {req.source_evidence && (
                                <div className="mt-2.5 flex items-start gap-1.5 rounded-lg bg-slate-50 px-2.5 py-2 text-[11px] text-slate-600">
                                  <Quote className="mt-0.5 h-3 w-3 shrink-0 text-tealbrand" />
                                  <span className="italic">Source: "{req.source_evidence}"</span>
                                </div>
                              )}

                              {req.vague_terms?.length > 0 && (
                                <div className="mt-2 flex flex-wrap gap-1">
                                  {req.vague_terms.map((term) => (
                                    <span
                                      key={term}
                                      className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800"
                                    >
                                      Vague term: "{term}"
                                    </span>
                                  ))}
                                </div>
                              )}

                              {(req.contradiction_note || req.clarification_needed) &&
                                req.status !== 'CONFIRMED' && (
                                  <div className="mt-2 flex items-start gap-1.5 rounded-lg border border-amber-200 bg-amber-50/70 px-2.5 py-2 text-[11px] text-amber-900">
                                    <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                                    <span>{req.contradiction_note || req.clarification_needed}</span>
                                  </div>
                                )}
                            </div>

                            <div className="mt-3.5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
                              <div className="flex flex-wrap gap-1.5">
                                {req.status !== 'CONFIRMED' && (
                                  <button
                                    type="button"
                                    disabled={busyId === req.id}
                                    onClick={() => handleStatusChange(req.id, 'CONFIRMED')}
                                    className="inline-flex items-center gap-1 rounded-lg bg-tealbrand px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-tealbrand-700"
                                  >
                                    <Check className="h-3 w-3" /> Confirm
                                  </button>
                                )}
                                {req.status === 'PENDING_CONFIRMATION' && (
                                  <button
                                    type="button"
                                    disabled={busyId === req.id}
                                    onClick={() => handleStatusChange(req.id, 'REJECTED')}
                                    className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-[11px] font-semibold text-rose-700 hover:bg-rose-100"
                                  >
                                    <X className="h-3 w-3" /> Reject
                                  </button>
                                )}
                              </div>
                              <div className="flex items-center gap-1">
                                <button
                                  type="button"
                                  onClick={() => setEditingReq({ ...req })}
                                  title="Edit requirement"
                                  className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-navy"
                                >
                                  <Edit3 className="h-3.5 w-3.5" />
                                </button>
                                <button
                                  type="button"
                                  disabled={busyId === req.id}
                                  onClick={() => handleDelete(req.id)}
                                  title="Delete requirement"
                                  className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                </button>
                              </div>
                            </div>
                          </>
                        )}
                      </article>
                    ))}
                  </div>
              </section>
            );
          })}
        </div>
      </main>
    </div>
  );
}
