/**
 * Format structured brief JSON into clean client-ready Markdown.
 * Strictly omits empty sections and "no issues found" filler text.
 */
export function formatBriefAsMarkdown(brief, isFinalized = false) {
  if (!brief) return '';
  const lines = [];
  const status = isFinalized ? 'Finalized' : 'Working Draft';
  let sectionNum = 0;

  const cleanList = (arr) =>
    (Array.isArray(arr) ? arr : [])
      .map((item) => (typeof item === 'string' ? item.trim() : item))
      .filter((item) => {
        if (!item) return false;
        if (typeof item === 'string') {
          const low = item.toLowerCase();
          return low !== 'to be confirmed' && low !== 'tbc' && low !== 'none';
        }
        return true;
      });

  const heading = (title) => {
    sectionNum += 1;
    lines.push(`## ${sectionNum}. ${title}`);
  };

  lines.push(`# ${brief.project_title || 'Project Requirements Brief'}`);
  lines.push(
    `Status: ${status} (v${brief.version || 1}) | Category: ${brief.category || 'To be confirmed'} | Domain: ${brief.domain || 'To be confirmed'}`
  );
  lines.push('');

  if (brief.project_overview && brief.project_overview.toLowerCase() !== 'to be confirmed') {
    heading('Project Overview');
    lines.push(brief.project_overview);
    lines.push('');
  }

  const objectives = cleanList(brief.project_objectives);
  if (objectives.length > 0) {
    heading('Objectives');
    objectives.forEach((o) => lines.push(`- ${o}`));
    lines.push('');
  }

  const users = cleanList(brief.target_users);
  if (users.length > 0) {
    heading('Target Users');
    users.forEach((u) => lines.push(`- ${u}`));
    lines.push('');
  }

  const confirmed = cleanList(brief.confirmed_requirements);
  if (confirmed.length > 0) {
    heading('Confirmed Functional Requirements');
    confirmed.forEach((r) => {
      const ev = r.source_evidence ? ` — Evidence: "${r.source_evidence}"` : '';
      lines.push(`- **${r.title}** (${r.area}): ${r.description}${ev}`);
    });
    lines.push('');
  }

  const nfr = cleanList(brief.non_functional_requirements);
  if (nfr.length > 0) {
    heading('Non-Functional Requirements');
    nfr.forEach((item) => lines.push(`- ${item}`));
    lines.push('');
  }

  const features = cleanList(brief.features_and_modules);
  if (features.length > 0) {
    heading('Features and Modules');
    features.forEach((f) => lines.push(`- ${f}`));
    lines.push('');
  }

  const pages = cleanList(brief.pages_and_screens);
  const roles = cleanList(brief.user_roles);
  if (pages.length > 0 || roles.length > 0) {
    heading('Pages and User Roles');
    if (pages.length > 0) {
      lines.push('**Pages & Screens:**');
      pages.forEach((p) => lines.push(`- ${p}`));
    }
    if (roles.length > 0) {
      lines.push('**User Roles:**');
      roles.forEach((r) => lines.push(`- ${r}`));
    }
    lines.push('');
  }

  const activeTech = (brief.recommended_tech_stack?.recommendations || []).filter(
    (t) => t && t.status !== 'REJECTED' && t.technology_name
  );
  if (activeTech.length > 0) {
    heading('Recommended Technology Stack');
    if (brief.recommended_tech_stack?.summary) {
      lines.push(brief.recommended_tech_stack.summary);
      lines.push('');
    }
    activeTech.forEach((t) => {
      const label = STATUS_META[t.status]?.label || 'Pending Confirmation';
      const alts = (t.alternatives || []).map((a) => a.name).filter(Boolean);
      lines.push(
        `- **${t.category} — ${t.technology_name}** (*${label}*): ${t.purpose}. ${t.reason}${
          alts.length ? ` Alternatives: ${alts.join(', ')}.` : ''
        }`
      );
    });
    lines.push('');
  }

  const deliverables = cleanList(brief.deliverables_checklist);
  if (deliverables.length > 0) {
    heading('Deliverables');
    deliverables.forEach((d) => lines.push(`- ${d}`));
    lines.push('');
  }

  const acceptance = cleanList(brief.acceptance_criteria);
  if (acceptance.length > 0) {
    heading('Acceptance Criteria');
    acceptance.forEach((a) => lines.push(`- ${a}`));
    lines.push('');
  }

  const unresolved = cleanList(brief.unresolved_decisions);
  const missing = cleanList(brief.missing_information);
  const pending = cleanList(brief.pending_confirmation_suggestions);
  if (unresolved.length > 0 || missing.length > 0 || pending.length > 0) {
    heading('Pending Decisions');
    unresolved.forEach((u) => lines.push(`- **Clarification Needed — ${u.title}:** ${u.detail}`));
    missing.forEach((m) => lines.push(`- **To Be Confirmed — ${m.title}:** ${m.detail}`));
    pending.forEach((p) =>
      lines.push(`- **Optional Suggestion — ${p.title}:** ${p.description}`)
    );
    lines.push('');
  }

  if (brief.final_notes && brief.final_notes.trim()) {
    heading('Additional Notes');
    lines.push(brief.final_notes.trim());
    lines.push('');
  }

  return lines.join('\n');
}

export const STATUS_META = {
  CONFIRMED: {
    label: 'Confirmed',
    bg: 'bg-emerald-50',
    text: 'text-emerald-800',
    border: 'border-emerald-200',
    dot: 'bg-emerald-500',
  },
  MODIFIED: {
    label: 'Modified',
    bg: 'bg-teal-50',
    text: 'text-tealbrand-800',
    border: 'border-teal-200',
    dot: 'bg-tealbrand',
  },
  UNCLEAR: {
    label: 'Needs Clarification',
    bg: 'bg-amber-50',
    text: 'text-amber-800',
    border: 'border-amber-200',
    dot: 'bg-amber-500',
  },
  MISSING: {
    label: 'To be confirmed',
    bg: 'bg-slate-100',
    text: 'text-slate-700',
    border: 'border-slate-200',
    dot: 'bg-slate-400',
  },
  PENDING_CONFIRMATION: {
    label: 'Pending Confirmation',
    bg: 'bg-blue-50',
    text: 'text-blue-800',
    border: 'border-blue-200',
    dot: 'bg-blue-500',
  },
  REJECTED: {
    label: 'Rejected',
    bg: 'bg-rose-50',
    text: 'text-rose-700',
    border: 'border-rose-200',
    dot: 'bg-rose-400',
  },
};
