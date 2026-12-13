import React from "react";

export default function LoadingSkeleton({ rows = 3 }) {
  return (
    <div className="space-y-4 animate-pulse" aria-busy="true" aria-label="Loading content">
      <div className="grid gap-4 sm:grid-cols-3">
        {Array.from({ length: rows }).map((_, idx) => (
          <div
            key={idx}
            className="h-24 rounded-xl border border-slate-200/70 bg-slate-200/50 dark:border-indigo-500/20 dark:bg-[#090f18]/80"
          />
        ))}
      </div>
      <div className="h-64 rounded-2xl border border-slate-200/70 bg-slate-200/50 dark:border-indigo-500/20 dark:bg-[#090f18]/80" />
    </div>
  );
}
