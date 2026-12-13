import React from "react";
import { AlertCircle } from "lucide-react";

export default function ErrorBanner({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-bear/40 bg-bear/10 px-4 py-3 font-mono text-xs text-rose-700 dark:text-rose-200">
      <div className="flex items-center gap-2">
        <AlertCircle className="h-4 w-4 shrink-0 text-bear" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="rounded-lg border border-bear/40 px-2.5 py-1 text-[10px] uppercase tracking-wider hover:bg-bear/20"
        >
          Retry
        </button>
      )}
    </div>
  );
}
