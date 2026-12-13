import React from "react";
import { ShieldCheck } from "lucide-react";

export default function OverallHealthGauge({ healthScore }) {
  const score = healthScore?.overall_score ?? 68.4;
  const band = healthScore?.status_band ?? "Moderate";
  const breakdown = healthScore?.breakdown ?? [
    { module: "Business KPIs", score: 82.0, weight: 0.3, signal_summary: "Baseline KPI profile" },
    { module: "Fraud Safety", score: 96.0, weight: 0.25, signal_summary: "0 flagged transactions" },
    { module: "Portfolio Risk", score: 71.0, weight: 0.25, signal_summary: "Stable volatility" },
    { module: "Market Sentiment", score: 42.5, weight: 0.2, signal_summary: "48 bullish vs 172 bearish" },
  ];

  const radius = 56;
  const circumference = Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, Number(score)));
  const dashOffset = circumference * (1 - clamped / 100);
  const strokeColor = clamped >= 75 ? "#22ff88" : clamped >= 50 ? "#818cf8" : "#ff2d55";

  return (
    <div className="flex flex-col justify-between rounded-xl border border-slate-200/80 bg-white/85 p-3.5 backdrop-blur-md dark:border-indigo-500/30 dark:bg-[#090f18]/90 dark:shadow-[0_0_24px_rgba(34,255,136,0.12)]">
      <div className="flex items-center justify-between gap-2">
        <span className="font-mono text-[9px] font-semibold uppercase tracking-[0.2em] text-indigo-500 dark:text-indigo-300">
          Overall Health
        </span>
        <span className="inline-flex items-center gap-1 rounded-full bg-bull/15 px-2 py-0.5 font-mono text-[9px] font-bold uppercase text-emerald-700 dark:text-bull">
          <ShieldCheck className="h-3 w-3" /> {band}
        </span>
      </div>

      <div className="my-2 flex flex-col items-center">
        <svg width="144" height="84" viewBox="0 0 144 84" className="overflow-visible">
          <defs>
            <filter id="overall-health-glow">
              <feGaussianBlur stdDeviation="2.5" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>
          <path
            d="M 16 74 A 56 56 0 0 1 128 74"
            fill="none"
            stroke="rgba(99, 102, 241, 0.2)"
            strokeWidth="10"
            strokeLinecap="round"
          />
          <path
            d="M 16 74 A 56 56 0 0 1 128 74"
            fill="none"
            stroke={strokeColor}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            filter="url(#overall-health-glow)"
            className="transition-all duration-500"
          />
        </svg>
        <div className="-mt-9 text-center">
          <span className="font-mono text-2xl font-bold text-slate-900 dark:text-white">
            {clamped.toFixed(1)}
          </span>
          <span className="block font-mono text-[9px] uppercase tracking-widest text-slate-400">
            / 100 Composite
          </span>
        </div>
      </div>

      <div className="space-y-1.5 border-t border-slate-200/70 pt-2.5 dark:border-indigo-500/20">
        {breakdown.map((item) => (
          <div key={item.module} className="space-y-0.5">
            <div className="flex items-center justify-between font-mono text-[9px]">
              <span className="text-slate-600 dark:text-slate-300">{item.module}</span>
              <span className="font-bold text-slate-900 dark:text-white">{item.score.toFixed(0)}</span>
            </div>
            <div className="h-1 w-full overflow-hidden rounded-full bg-slate-200/80 dark:bg-slate-800">
              <div
                style={{ width: `${Math.min(100, item.score)}%` }}
                className={`h-full rounded-full ${
                  item.score >= 70 ? "bg-bull" : item.score >= 45 ? "bg-indigo-400" : "bg-bear"
                }`}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
