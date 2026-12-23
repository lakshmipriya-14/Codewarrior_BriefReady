import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  Check,
  CheckCircle2,
  ClipboardCheck,
  Copy,
  Download,
  Edit3,
  Eye,
  Loader2,
  Save,
  Sparkles,
  X,
} from 'lucide-react';
import WorkspaceHeader from '../components/WorkspaceHeader.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import TechStackPanel from '../components/TechStackPanel.jsx';
import {
  downloadBriefPdf,
  extractErrorMessage,
  finalizeBrief,
  getBrief,
  getConversation,
  getProject,
  getRequirements,
  getTechStack,
  regenerateTechStack,
  updateBrief,
  updateRequirement,
  updateTechRecommendation,
} from '../api/client.js';
import { formatBriefAsMarkdown } from '../utils/briefFormat.js';

function cleanNonEmpty(list) {
  return (Array.isArray(list) ? list : []).filter((item) => {
    if (typeof item !== 'string') return Boolean(item);
    const low = item.trim().toLowerCase();
    return Boolean(low) && low !== 'to be confirmed' && low !== 'tbc' && low !== 'none';
  });
}

function EditableListSection({ number, title, items, onChange, helper = 'One item per line' }) {
  const value = (items || []).join('\n');
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
      <h3 className="text-sm font-bold text-navy">
        {number}. {title}
      </h3>
      <p className="mt-0.5 text-[11px] text-slate-400">{helper}</p>
      <textarea
        rows={Math.max(3, Math.min((items || []).length + 1, 8))}
        value={value}
        onChange={(e) =>
          onChange(
            e.target.value
              .split('\n')
              .map((line) => line.replace(/^[-•]\s*/, ''))
          )
        }
        className="mt-2.5 w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-sm leading-relaxed text-slate-700 focus:border-tealbrand focus:bg-white focus:outline-none"
      />
    </section>
  );
}

function DocumentPreview({ draft, isFinalized, version }) {
  const confirmed = draft.confirmed_requirements || [];
  const objectives = cleanNonEmpty(draft.project_objectives);
  const targetUsers = cleanNonEmpty(draft.target_users);
  const nfr = cleanNonEmpty(draft.non_functional_requirements);
  const features = cleanNonEmpty(draft.features_and_modules);
  const pages = cleanNonEmpty(draft.pages_and_screens);
  const roles = cleanNonEmpty(draft.user_roles);
  const deliverables = cleanNonEmpty(draft.deliverables_checklist);
  const acceptance = cleanNonEmpty(draft.acceptance_criteria);
  const unresolved = draft.unresolved_decisions || [];
  const missing = draft.missing_information || [];
  const pendingSuggestions = draft.pending_confirmation_suggestions || [];
  const activeTech = (draft.recommended_tech_stack?.recommendations || []).filter(
    (t) => t && t.status !== 'REJECTED' && t.technology_name
  );
  const hasPending = unresolved.length > 0 || missing.length > 0 || pendingSuggestions.length > 0;

  let sec = 0;
  const heading = (title) => {
    sec += 1;
    return `${sec}. ${title}`;
  };

  return (
    <article className="mx-auto max-w-4xl rounded-2xl border border-slate-200 bg-white p-7 shadow-elevated sm:p-10">
      <header className="border-b-2 border-tealbrand pb-5">
        <div className="text-[11px] font-bold uppercase tracking-widest text-tealbrand">
          Project Requirements Brief
        </div>
        <h1 className="mt-1.5 text-2xl font-extrabold text-navy sm:text-3xl">
          {draft.project_title || 'Untitled Project'}
        </h1>
        <div className="mt-4 grid gap-3 rounded-xl border border-slate-200 bg-surface p-3.5 text-xs sm:grid-cols-4">
          <div>
            <div className="font-bold text-navy">Status</div>
            <div className="mt-0.5 text-slate-600">
              {isFinalized ? 'Finalized' : 'Draft'} (v{version || 1})
            </div>
          </div>
          <div>
            <div className="font-bold text-navy">Category</div>
            <div className="mt-0.5 text-slate-600">{draft.category || 'To be confirmed'}</div>
          </div>
          <div>
            <div className="font-bold text-navy">Domain</div>
            <div className="mt-0.5 text-slate-600">{draft.domain || 'To be confirmed'}</div>
          </div>
          <div>
            <div className="font-bold text-navy">Date</div>
            <div className="mt-0.5 text-slate-600">
              {new Date().toLocaleDateString(undefined, {
                year: 'numeric',
                month: 'long',
                day: 'numeric',
              })}
            </div>
          </div>
        </div>
      </header>

      <div className="mt-7 space-y-7 text-sm text-slate-700">
        {draft.project_overview && draft.project_overview.toLowerCase() !== 'to be confirmed' && (
          <section>
            <h2 className="text-base font-bold text-navy">{heading('Project Overview')}</h2>
            <p className="mt-2 leading-relaxed">{draft.project_overview}</p>
          </section>
        )}

        {objectives.length > 0 && (
          <section>
            <h2 className="text-base font-bold text-navy">{heading('Objectives')}</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5">
              {objectives.map((o, i) => (
                <li key={i}>{o}</li>
              ))}
            </ul>
          </section>
        )}

        {targetUsers.length > 0 && (
          <section>
            <h2 className="text-base font-bold text-navy">{heading('Target Users')}</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5">
              {targetUsers.map((u, i) => (
                <li key={i}>{u}</li>
              ))}
            </ul>
          </section>
        )}

        {confirmed.length > 0 && (
          <section>
            <h2 className="text-base font-bold text-navy">
              {heading('Confirmed Functional Requirements')}
            </h2>
            <div className="mt-3 overflow-x-auto rounded-xl border border-slate-200">
              <table className="w-full text-left text-xs">
                <thead className="bg-navy text-white">
                  <tr>
                    <th className="px-3.5 py-2.5 font-semibold">Area</th>
                    <th className="px-3.5 py-2.5 font-semibold">Requirement</th>
                    <th className="px-3.5 py-2.5 font-semibold">Source Evidence</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {confirmed.map((r, i) => (
                    <tr key={r.req_key || i} className={i % 2 === 1 ? 'bg-slate-50/70' : 'bg-white'}>
                      <td className="px-3.5 py-2.5 font-semibold text-navy align-top">{r.area}</td>
                      <td className="px-3.5 py-2.5 align-top">
                        <div className="font-semibold text-navy">{r.title}</div>
                        <div className="mt-0.5 text-slate-600">{r.description}</div>
                      </td>
                      <td className="px-3.5 py-2.5 italic text-slate-500 align-top">
                        {r.source_evidence ? `"${r.source_evidence}"` : 'Confirmed during review'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {nfr.length > 0 && (
          <section>
            <h2 className="text-base font-bold text-navy">
              {heading('Non-Functional Requirements')}
            </h2>
            <ul className="mt-2 list-disc space-y-1 pl-5">
              {nfr.map((item, i) => (
                <li key={i}>{item}</li>
              ))}
            </ul>
          </section>
        )}

        {features.length > 0 && (
          <section>
            <h2 className="text-base font-bold text-navy">{heading('Features and Modules')}</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5">
              {features.map((f, i) => (
                <li key={i}>{f}</li>
              ))}
            </ul>
          </section>
        )}

        {(pages.length > 0 || roles.length > 0) && (
          <section>
            <h2 className="text-base font-bold text-navy">{heading('Pages and User Roles')}</h2>
            <div className="mt-2 grid gap-4 sm:grid-cols-2">
              {pages.length > 0 && (
                <div>
                  <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">
                    Pages & Screens
                  </h3>
                  <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs">
                    {pages.map((p, i) => (
                      <li key={i}>{p}</li>
                    ))}
                  </ul>
                </div>
              )}
              {roles.length > 0 && (
                <div>
                  <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">
                    User Roles
                  </h3>
                  <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs">
                    {roles.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </section>
        )}

        {activeTech.length > 0 && (
          <section>
            <h2 className="text-base font-bold text-navy">
              {heading('Recommended Technology Stack')}
            </h2>
            {draft.recommended_tech_stack?.summary && (
              <p className="mt-1.5 text-xs text-slate-600">
                {draft.recommended_tech_stack.summary}
              </p>
            )}
            <div className="mt-3 overflow-x-auto rounded-xl border border-slate-200">
              <table className="w-full text-left text-xs">
                <thead className="bg-navy text-white">
                  <tr>
                    <th className="px-3.5 py-2.5 font-semibold">Category</th>
                    <th className="px-3.5 py-2.5 font-semibold">Technology & Purpose</th>
                    <th className="px-3.5 py-2.5 font-semibold">Reason & Alternatives</th>
                    <th className="px-3.5 py-2.5 font-semibold">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {activeTech.map((t, i) => (
                    <tr key={t.id || i} className={i % 2 === 1 ? 'bg-slate-50/70' : 'bg-white'}>
                      <td className="px-3.5 py-2.5 font-semibold text-navy align-top">
                        {t.category}
                      </td>
                      <td className="px-3.5 py-2.5 align-top">
                        <div className="font-semibold text-navy">{t.technology_name}</div>
                        <div className="mt-0.5 text-slate-600">{t.purpose}</div>
                      </td>
                      <td className="px-3.5 py-2.5 align-top text-slate-600">
                        <div>{t.reason}</div>
                        {t.alternatives?.length > 0 && (
                          <div className="mt-1 italic text-slate-500">
                            Alternatives: {t.alternatives.map((a) => a.name).join(', ')}
                          </div>
                        )}
                      </td>
                      <td className="px-3.5 py-2.5 align-top">
                        <StatusBadge status={t.status} small />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {deliverables.length > 0 && (
          <section>
            <h2 className="text-base font-bold text-navy">{heading('Deliverables')}</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5">
              {deliverables.map((d, i) => (
                <li key={i}>{d}</li>
              ))}
            </ul>
          </section>
        )}

        {acceptance.length > 0 && (
          <section>
            <h2 className="text-base font-bold text-navy">{heading('Acceptance Criteria')}</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5">
              {acceptance.map((a, i) => (
                <li key={i}>{a}</li>
              ))}
            </ul>
          </section>
        )}

        {hasPending && (
          <section>
            <h2 className="text-base font-bold text-navy">{heading('Pending Decisions')}</h2>
            <div className="mt-3 overflow-x-auto rounded-xl border border-amber-200 bg-amber-50/40">
              <table className="w-full text-left text-xs">
                <thead className="bg-navy text-white">
                  <tr>
                    <th className="px-3.5 py-2 font-semibold">Type</th>
                    <th className="px-3.5 py-2 font-semibold">Item</th>
                    <th className="px-3.5 py-2 font-semibold">Action Needed</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-amber-200/70">
                  {unresolved.map((u, i) => (
                    <tr key={`u-${i}`}>
                      <td className="px-3.5 py-2.5 font-semibold text-amber-900 align-top">
                        Needs Clarification
                      </td>
                      <td className="px-3.5 py-2.5 font-semibold text-navy align-top">{u.title}</td>
                      <td className="px-3.5 py-2.5 text-slate-700 align-top">{u.detail}</td>
                    </tr>
                  ))}
                  {missing.map((m, i) => (
                    <tr key={`m-${i}`}>
                      <td className="px-3.5 py-2.5 font-semibold text-slate-700 align-top">
                        To be confirmed
                      </td>
                      <td className="px-3.5 py-2.5 font-semibold text-navy align-top">{m.title}</td>
                      <td className="px-3.5 py-2.5 text-slate-700 align-top">{m.detail}</td>
                    </tr>
                  ))}
                  {pendingSuggestions.map((p, i) => (
                    <tr key={`p-${i}`}>
                      <td className="px-3.5 py-2.5 font-semibold text-blue-800 align-top">
                        Optional Suggestion
                      </td>
                      <td className="px-3.5 py-2.5 font-semibold text-navy align-top">{p.title}</td>
                      <td className="px-3.5 py-2.5 text-slate-700 align-top">{p.description}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {draft.final_notes && draft.final_notes.trim() && (
          <section>
            <h2 className="text-base font-bold text-navy">{heading('Additional Notes')}</h2>
            <p className="mt-2 whitespace-pre-wrap leading-relaxed">{draft.final_notes}</p>
          </section>
        )}
      </div>
    </article>
  );
}

export default function BriefPage() {
  const { projectId } = useParams();
  const [project, setProject] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [briefRecord, setBriefRecord] = useState(null);
  const [draft, setDraft] = useState(null);
  const [techStack, setTechStack] = useState(null);
  const [editedFields, setEditedFields] = useState(new Set());
  const [reqLookup, setReqLookup] = useState({});
  const [viewMode, setViewMode] = useState('edit'); // 'edit' | 'preview'

  const [loading, setLoading] = useState(true);
  const [loadingStack, setLoadingStack] = useState(true);
  const [regeneratingStack, setRegeneratingStack] = useState(false);
  const [saving, setSaving] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [finalizing, setFinalizing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [toast, setToast] = useState('');
  const [error, setError] = useState('');

  async function loadAll() {
    const [proj, conv, br, reqs] = await Promise.all([
      getProject(projectId),
      getConversation(projectId),
      getBrief(projectId),
      getRequirements(projectId),
    ]);
    setProject(proj);
    setMetrics(conv.discovery_metrics || null);
    setBriefRecord(br);
    setDraft(br.content_json || {});
    const map = {};
    [
      ...(reqs.confirmed || []),
      ...(reqs.unclear || []),
      ...(reqs.missing || []),
      ...(reqs.pending_confirmation || []),
    ].forEach((r) => {
      map[r.req_key] = r;
    });
    setReqLookup(map);
  }

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadingStack(true);
    loadAll()
      .then(() => getTechStack(projectId))
      .then((stack) => {
        if (!active) return;
        setTechStack(stack);
        setDraft((prev) => (prev ? { ...prev, recommended_tech_stack: stack } : prev));
      })
      .catch((err) => {
        if (active) setError(extractErrorMessage(err));
      })
      .finally(() => {
        if (active) {
          setLoading(false);
          setLoadingStack(false);
        }
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  function showToast(message) {
    setToast(message);
    window.setTimeout(() => setToast(''), 3000);
  }

  function updateField(field, value) {
    setDraft((prev) => ({ ...prev, [field]: value }));
    setEditedFields((prev) => new Set([...prev, field]));
  }

  async function handleSave() {
    setSaving(true);
    setError('');
    try {
      const cleaned = { ...draft };
      [
        'project_objectives',
        'target_users',
        'non_functional_requirements',
        'features_and_modules',
        'pages_and_screens',
        'user_roles',
        'deliverables_checklist',
        'acceptance_criteria',
      ].forEach((k) => {
        if (Array.isArray(cleaned[k])) {
          cleaned[k] = cleaned[k].map((s) => s.trim()).filter(Boolean);
        }
      });
      const updated = await updateBrief(projectId, cleaned, Array.from(editedFields));
      setBriefRecord(updated);
      setDraft(updated.content_json);
      setEditedFields(new Set());
      showToast('Project brief saved.');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function handleRegenerateStack() {
    setRegeneratingStack(true);
    setError('');
    try {
      const updated = await regenerateTechStack(projectId);
      setTechStack(updated);
      setDraft((prev) => ({ ...prev, recommended_tech_stack: updated }));
      showToast('Technology recommendations updated.');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setRegeneratingStack(false);
    }
  }

  async function handleUpdateTechRec(recId, payload) {
    setError('');
    try {
      const updated = await updateTechRecommendation(projectId, recId, payload);
      setTechStack(updated);
      setDraft((prev) => ({ ...prev, recommended_tech_stack: updated }));
      showToast(
        payload.status === 'CONFIRMED'
          ? 'Technology accepted.'
          : payload.status === 'REJECTED'
          ? 'Technology removed from brief.'
          : 'Technology choice saved.'
      );
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  }

  async function handleCopy() {
    try {
      const md = formatBriefAsMarkdown(draft, briefRecord?.is_finalized);
      await navigator.clipboard.writeText(md);
      setCopied(true);
      showToast('Brief copied to clipboard.');
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setError('Could not access clipboard. Please copy manually.');
    }
  }

  async function handleExportPdf() {
    setExporting(true);
    setError('');
    try {
      if (editedFields.size > 0) {
        await handleSave();
      }
      await downloadBriefPdf(projectId, draft?.project_title || 'briefready-brief');
      showToast('PDF brief exported.');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setExporting(false);
    }
  }

  async function handleFinalize() {
    setFinalizing(true);
    setError('');
    try {
      if (editedFields.size > 0) {
        await handleSave();
      }
      const updated = await finalizeBrief(projectId, draft?.final_notes || '');
      setBriefRecord(updated);
      setDraft(updated.content_json);
      showToast('Project brief finalized.');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setFinalizing(false);
    }
  }

  async function handleSuggestionDecision(reqKey, status) {
    const req = reqLookup[reqKey];
    if (!req) return;
    setError('');
    try {
      await updateRequirement(req.id, { status });
      await loadAll();
      showToast(status === 'CONFIRMED' ? 'Suggestion confirmed.' : 'Suggestion rejected.');
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  }

  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-surface">
        <Loader2 className="h-8 w-8 animate-spin text-tealbrand" />
        <p className="mt-3 text-sm font-semibold text-navy">Loading your project brief...</p>
      </div>
    );
  }

  if (!draft) {
    return (
      <div className="p-8 text-center text-sm text-slate-600">
        {error || 'Brief could not be loaded.'}
      </div>
    );
  }

  const confirmedReqs = draft.confirmed_requirements || [];
  const unresolved = draft.unresolved_decisions || [];
  const missingInfo = draft.missing_information || [];
  const pendingSuggestions = draft.pending_confirmation_suggestions || [];
  const hasOpenDecisions =
    unresolved.length > 0 || missingInfo.length > 0 || pendingSuggestions.length > 0;

  return (
    <div className="bg-br-workspace min-h-screen pb-16">
      <WorkspaceHeader
        project={project}
        metrics={metrics}
        aiMode={project?.ai_mode}
        activeTab="brief"
        onProjectUpdated={(res) => {
          if (res.project) setProject(res.project);
          if (res.discovery_metrics) setMetrics(res.discovery_metrics);
          if (res.tech_stack) setTechStack(res.tech_stack);
          if (res.brief) setDraft(res.brief);
        }}
      />

      <main className="mx-auto max-w-5xl px-4 py-7 sm:px-6">
        {/* Top Action Bar */}
        <div className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-card lg:flex-row lg:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                  briefRecord?.is_finalized
                    ? 'bg-emerald-100 text-emerald-800'
                    : 'bg-navy-50 text-navy'
                }`}
              >
                {briefRecord?.is_finalized ? 'Finalized Brief' : 'Working Draft'}
              </span>
              <span className="text-xs text-slate-500">Version {briefRecord?.version || 1}</span>
              {editedFields.size > 0 && (
                <span className="text-xs font-semibold text-amber-600">• Unsaved changes</span>
              )}
            </div>
            <h2 className="mt-1.5 text-xl font-bold text-navy">Project Brief Workspace</h2>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Edit / Document Preview Switcher */}
            <div className="mr-1 inline-flex rounded-xl bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => setViewMode('edit')}
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                  viewMode === 'edit' ? 'bg-white text-navy shadow-sm' : 'text-slate-600'
                }`}
              >
                <Edit3 className="h-3.5 w-3.5" /> Edit
              </button>
              <button
                type="button"
                onClick={() => setViewMode('preview')}
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                  viewMode === 'preview' ? 'bg-white text-navy shadow-sm' : 'text-slate-600'
                }`}
              >
                <Eye className="h-3.5 w-3.5" /> Preview
              </button>
            </div>

            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-navy hover:bg-slate-50"
            >
              {copied ? (
                <ClipboardCheck className="h-3.5 w-3.5 text-tealbrand" />
              ) : (
                <Copy className="h-3.5 w-3.5" />
              )}
              {copied ? 'Copied' : 'Copy'}
            </button>
            {viewMode === 'edit' && (
              <button
                type="button"
                disabled={saving}
                onClick={handleSave}
                className="inline-flex items-center gap-1.5 rounded-xl border border-navy bg-white px-3.5 py-2 text-xs font-semibold text-navy hover:bg-navy-50 disabled:opacity-50"
              >
                {saving ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Save className="h-3.5 w-3.5" />
                )}
                Save
              </button>
            )}
            <button
              type="button"
              disabled={exporting}
              onClick={handleExportPdf}
              className="inline-flex items-center gap-1.5 rounded-xl bg-tealbrand px-3.5 py-2 text-xs font-semibold text-white hover:bg-tealbrand-700 disabled:opacity-50"
            >
              {exporting ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Download className="h-3.5 w-3.5" />
              )}
              Export PDF
            </button>
            {!briefRecord?.is_finalized && (
              <button
                type="button"
                disabled={finalizing}
                onClick={handleFinalize}
                className="inline-flex items-center gap-1.5 rounded-xl bg-navy px-3.5 py-2 text-xs font-semibold text-white hover:bg-navy-600 disabled:opacity-50"
              >
                <CheckCircle2 className="h-3.5 w-3.5" />
                Finalize
              </button>
            )}
          </div>
        </div>

        {toast && (
          <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-800">
            {toast}
          </div>
        )}
        {error && (
          <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-semibold text-rose-700">
            {error}
          </div>
        )}

        {viewMode === 'preview' ? (
          <div className="mt-6">
            <DocumentPreview
              draft={draft}
              isFinalized={briefRecord?.is_finalized}
              version={briefRecord?.version}
            />
          </div>
        ) : (
          <div className="mt-6 space-y-5">
            {/* Title & Overview */}
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
              <label className="text-xs font-bold uppercase tracking-wide text-slate-400">
                1. Project Title
              </label>
              <input
                type="text"
                value={draft.project_title || ''}
                onChange={(e) => updateField('project_title', e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-base font-bold text-navy focus:border-tealbrand focus:bg-white focus:outline-none"
              />
              <div className="mt-4 grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="text-xs font-bold uppercase tracking-wide text-slate-400">
                    Category
                  </label>
                  <input
                    type="text"
                    value={draft.category || ''}
                    onChange={(e) => updateField('category', e.target.value)}
                    className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2 text-sm text-navy focus:border-tealbrand focus:bg-white focus:outline-none"
                  />
                </div>
                <div>
                  <label className="text-xs font-bold uppercase tracking-wide text-slate-400">
                    Domain
                  </label>
                  <input
                    type="text"
                    value={draft.domain || ''}
                    onChange={(e) => updateField('domain', e.target.value)}
                    className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2 text-sm text-navy focus:border-tealbrand focus:bg-white focus:outline-none"
                  />
                </div>
              </div>
              <label className="mt-4 block text-xs font-bold uppercase tracking-wide text-slate-400">
                2. Project Overview
              </label>
              <textarea
                rows={3}
                value={draft.project_overview || ''}
                onChange={(e) => updateField('project_overview', e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-sm leading-relaxed text-slate-700 focus:border-tealbrand focus:bg-white focus:outline-none"
              />
            </section>

            <div className="grid gap-5 md:grid-cols-2">
              <EditableListSection
                number={3}
                title="Objectives"
                items={draft.project_objectives}
                onChange={(val) => updateField('project_objectives', val)}
              />
              <EditableListSection
                number={4}
                title="Target Users"
                items={draft.target_users}
                onChange={(val) => updateField('target_users', val)}
              />
            </div>

            {/* Confirmed Functional Requirements */}
            {confirmedReqs.length > 0 && (
              <section className="rounded-2xl border border-emerald-200 bg-white p-5 shadow-card">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold text-navy">
                    5. Confirmed Functional Requirements ({confirmedReqs.length})
                  </h3>
                  <Link
                    to={`/projects/${projectId}/review`}
                    className="text-xs font-semibold text-tealbrand hover:underline"
                  >
                    Manage in Review →
                  </Link>
                </div>
                <div className="mt-3 divide-y divide-slate-100">
                  {confirmedReqs.map((r, i) => (
                    <div key={r.req_key || i} className="py-3 first:pt-0 last:pb-0">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <span className="text-[10px] font-bold uppercase tracking-wide text-emerald-700">
                            {r.area}
                          </span>
                          <div className="text-sm font-semibold text-navy">{r.title}</div>
                        </div>
                        <StatusBadge status="CONFIRMED" small />
                      </div>
                      <p className="mt-1 text-xs text-slate-600">{r.description}</p>
                      {r.source_evidence && (
                        <p className="mt-1 text-[11px] italic text-slate-500">
                          Evidence: "{r.source_evidence}"
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Dynamic Technology Stack Recommendation Advisor */}
            <TechStackPanel
              techStack={techStack}
              loading={loadingStack}
              regenerating={regeneratingStack}
              onRegenerate={handleRegenerateStack}
              onUpdateRecommendation={handleUpdateTechRec}
            />

            <div className="grid gap-5 md:grid-cols-2">
              <EditableListSection
                number={6}
                title="Non-Functional Requirements"
                items={draft.non_functional_requirements}
                onChange={(val) => updateField('non_functional_requirements', val)}
                helper="Performance, security, responsiveness, scale (one per line)"
              />
              <EditableListSection
                number={7}
                title="Features and Modules"
                items={draft.features_and_modules}
                onChange={(val) => updateField('features_and_modules', val)}
              />
              <EditableListSection
                number={8}
                title="Pages and Screens"
                items={draft.pages_and_screens}
                onChange={(val) => updateField('pages_and_screens', val)}
              />
              <EditableListSection
                number={9}
                title="User Roles"
                items={draft.user_roles}
                onChange={(val) => updateField('user_roles', val)}
              />
              <EditableListSection
                number={10}
                title="Deliverables"
                items={draft.deliverables_checklist}
                onChange={(val) => updateField('deliverables_checklist', val)}
              />
              <EditableListSection
                number={11}
                title="Acceptance Criteria"
                items={draft.acceptance_criteria}
                onChange={(val) => updateField('acceptance_criteria', val)}
              />
            </div>

            {/* Pending Decisions — strictly conditional! */}
            {hasOpenDecisions && (
              <section className="rounded-2xl border border-amber-200 bg-amber-50/40 p-5">
                <h3 className="text-sm font-bold text-navy">Pending Decisions</h3>
                <p className="mt-1 text-xs text-slate-600">
                  Items below remain open and will be highlighted as pending in the exported PDF
                  until resolved or removed.
                </p>

                <div className="mt-3 space-y-2">
                  {unresolved.map((u, idx) => (
                    <div
                      key={`u-${idx}`}
                      className="rounded-xl border border-amber-200 bg-white p-3 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-navy">{u.title}</span>
                        <StatusBadge status="UNCLEAR" small />
                      </div>
                      <p className="mt-1 text-slate-600">{u.detail}</p>
                    </div>
                  ))}
                  {missingInfo.map((m, idx) => (
                    <div
                      key={`m-${idx}`}
                      className="rounded-xl border border-slate-200 bg-white p-3 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-navy">{m.title}</span>
                        <StatusBadge status="MISSING" small />
                      </div>
                      <p className="mt-1 text-slate-600">{m.detail}</p>
                    </div>
                  ))}
                  {pendingSuggestions.map((p, idx) => (
                    <div
                      key={p.req_key || idx}
                      className="flex flex-col justify-between gap-3 rounded-xl border border-blue-200 bg-white p-3.5 sm:flex-row sm:items-center"
                    >
                      <div>
                        <div className="flex items-center gap-1.5 text-xs font-bold text-navy">
                          <Sparkles className="h-3.5 w-3.5 text-accent" />
                          {p.title}
                        </div>
                        <p className="mt-0.5 text-xs text-slate-600">{p.description}</p>
                      </div>
                      <div className="flex shrink-0 gap-2">
                        <button
                          type="button"
                          onClick={() => handleSuggestionDecision(p.req_key, 'CONFIRMED')}
                          className="inline-flex items-center gap-1 rounded-lg bg-tealbrand px-2.5 py-1.5 text-[11px] font-semibold text-white hover:bg-tealbrand-700"
                        >
                          <Check className="h-3 w-3" /> Confirm
                        </button>
                        <button
                          type="button"
                          onClick={() => handleSuggestionDecision(p.req_key, 'REJECTED')}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-[11px] font-semibold text-slate-600 hover:bg-rose-50 hover:text-rose-700"
                        >
                          <X className="h-3 w-3" /> Reject
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Additional Notes */}
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
              <h3 className="text-sm font-bold text-navy">Additional Notes</h3>
              <textarea
                rows={3}
                value={draft.final_notes || ''}
                onChange={(e) => updateField('final_notes', e.target.value)}
                placeholder="Optional timeline notes, stakeholder contacts, or sign-off conditions..."
                className="mt-2.5 w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-sm text-slate-700 focus:border-tealbrand focus:bg-white focus:outline-none"
              />
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
