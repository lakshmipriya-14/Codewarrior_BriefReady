import React from 'react';
import { STATUS_META } from '../utils/briefFormat.js';

export default function StatusBadge({ status, small = false }) {
  const meta = STATUS_META[status] || STATUS_META.MISSING;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-medium ${meta.bg} ${meta.text} ${meta.border} ${
        small ? 'px-2 py-0.5 text-[11px]' : 'px-2.5 py-1 text-xs'
      }`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${meta.dot}`} aria-hidden="true" />
      {meta.label}
    </span>
  );
}
