import React from "react";
import { motion } from "framer-motion";

function Sparkline({ points, positive }) {
  if (!points || points.length < 2) return null;
  const min = Math.min(...points);
  const max = Math.max(...points);
  const span = max - min || 1;
  const width = 84;
  const height = 26;

  const pathD = points
    .map((val, idx) => {
      const x = (idx / (points.length - 1)) * width;
      const y = height - ((val - min) / span) * (height - 4) - 2;
      return `${idx === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  const stroke = positive ? "#22ff88" : "#ff2d55";

  return (
    <svg width={width} height={height} className="overflow-visible">
      <defs>
        <filter id={`spark-glow-${positive ? "up" : "dn"}`}>
          <feGaussianBlur stdDeviation="1.8" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>
      <path
        d={pathD}
        fill="none"
        stroke={stroke}
        strokeWidth="1.75"
        strokeLinecap="round"
        filter={`url(#spark-glow-${positive ? "up" : "dn"})`}
      />
    </svg>
  );
}

export default function LiveIndexTicker({ indices = [] }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="flex flex-wrap items-center gap-3"
    >
      {indices.map((idx) => {
        const positive = idx.change_pct >= 0;
        return (
          <div
            key={idx.symbol}
            className="flex items-center gap-3 rounded-xl border border-slate-200/80 bg-white/80 px-3.5 py-2 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/85 dark:shadow-neon-grid"
          >
            <div>
              <div className="flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-bull animate-pulse" />
                <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500 dark:text-indigo-200/80">
                  {idx.symbol}
                </span>
              </div>
              <div className="mt-0.5 flex items-baseline gap-2">
                <span className="font-mono text-sm font-bold text-slate-900 dark:text-white">
                  {idx.value.toLocaleString(undefined, { maximumFractionDigits: 2 })}
                </span>
                <span
                  className={`font-mono text-[11px] font-semibold ${
                    positive
                      ? "text-emerald-600 dark:text-bull dark:glow-bull"
                      : "text-rose-600 dark:text-bear dark:glow-bear"
                  }`}
                >
                  {positive ? "+" : ""}
                  {idx.change_pct.toFixed(2)}%
                </span>
              </div>
            </div>
            <Sparkline points={idx.sparkline} positive={positive} />
          </div>
        );
      })}
    </motion.div>
  );
}
