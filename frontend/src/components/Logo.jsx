import React from 'react';

export default function Logo({ compact = false, light = false }) {
  return (
    <div className="group inline-flex items-center gap-2.5 select-none">
      {/* Custom Layered Brand Mark: Brief Sheet + Clarity Check + Spark Node */}
      <div
        className={`relative flex h-10 w-10 items-center justify-center rounded-xl transition-transform duration-200 group-hover:scale-[1.04] ${
          light
            ? 'bg-white/15 ring-1 ring-white/30'
            : 'bg-gradient-to-br from-[#204B51] via-[#1B3C4E] to-[#183153] shadow-md shadow-[#204B51]/25 ring-1 ring-[#0D9488]/30'
        }`}
      >
        <svg
          width="24"
          height="24"
          viewBox="0 0 28 28"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="brCheckGrad" x1="9" y1="12" x2="20" y2="21" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#99F6E4" />
              <stop offset="100%" stopColor="#38BDF8" />
            </linearGradient>
          </defs>
          {/* Back sheet silhouette for layered depth */}
          <path
            d="M9 5.5C9 4.67 9.67 4 10.5 4H18.5L23 8.5V20.5"
            stroke="#5EEAD4"
            strokeOpacity="0.45"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          {/* Primary rounded brief card */}
          <path
            d="M6.5 8.5C6.5 7.395 7.395 6.5 8.5 6.5H15.5L20 11V22.5C20 23.605 19.105 24.5 18 24.5H8.5C7.395 24.5 6.5 23.605 6.5 22.5V8.5Z"
            fill="rgba(255,255,255,0.12)"
            stroke="#F8FAFC"
            strokeWidth="1.75"
            strokeLinejoin="round"
          />
          {/* Folded corner */}
          <path
            d="M15 6.5V11.5H20"
            stroke="#DDF5EF"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          {/* Signature clarity check */}
          <path
            d="M9.8 17.1L12.1 19.4L16.8 14.5"
            stroke="url(#brCheckGrad)"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          {/* Accent discovery spark dot */}
          <circle cx="22.8" cy="5.8" r="2.2" fill="#5EEAD4" />
        </svg>
      </div>

      {!compact && (
        <div className="flex flex-col leading-none">
          <span
            className={`text-[19px] font-extrabold tracking-[-0.03em] ${
              light ? 'text-white' : 'text-[#183153]'
            }`}
          >
            Brief
            <span
              className={
                light
                  ? 'text-teal-300'
                  : 'bg-gradient-to-r from-[#0D9488] to-[#2563EB] bg-clip-text text-transparent'
              }
            >
              Ready
            </span>
          </span>
          <span
            className={`mt-0.5 text-[9.5px] font-semibold uppercase tracking-[0.16em] ${
              light ? 'text-white/65' : 'text-slate-400'
            }`}
          >
            Clarity Studio
          </span>
        </div>
      )}
    </div>
  );
}
