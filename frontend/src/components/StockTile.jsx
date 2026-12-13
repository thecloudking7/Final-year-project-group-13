import React from "react";
import { motion } from "framer-motion";

export default function StockTile({
  tile,
  isHovered,
  onHover,
  onLeave,
  onSelect,
  tileRef,
  tooltipPlacement = "top",
}) {
  const isBull = tile.side === "bullish";

  return (
    <motion.div
      ref={tileRef}
      layout
      initial={{ opacity: 0, scale: 0.96 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.28 }}
      onMouseEnter={() => onHover(tile.ticker)}
      onMouseLeave={onLeave}
      onClick={() => onSelect(tile)}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") onSelect(tile);
      }}
      className={`group relative cursor-pointer rounded-xl border p-3 backdrop-blur-md transition-all duration-200 ${
        isHovered ? "z-40" : "z-10"
      } ${
        isBull
          ? "border-emerald-300/70 bg-white/85 dark:border-bull/30 dark:bg-[#091214]/90"
          : "border-rose-300/70 bg-white/85 dark:border-bear/30 dark:bg-[#130a10]/90"
      } ${
        isHovered
          ? isBull
            ? "ring-1 ring-bull shadow-neon-bull -translate-y-0.5"
            : "ring-1 ring-bear shadow-neon-bear -translate-y-0.5"
          : "hover:border-indigo-400/50"
      }`}
    >
      {/* Header Row: Ticker + Count Badge + % Change */}
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <span className="truncate font-mono text-xs font-bold tracking-wider text-slate-900 dark:text-white">
              {tile.ticker}
            </span>
            <span
              className={`rounded px-1.5 py-0.5 font-mono text-[9px] font-semibold ${
                isBull
                  ? "bg-emerald-500/15 text-emerald-700 dark:bg-bull/15 dark:text-bull"
                  : "bg-rose-500/15 text-rose-700 dark:bg-bear/15 dark:text-bear"
              }`}
            >
              {tile.count_badge}
            </span>
          </div>
          <p className="truncate font-mono text-[9px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
            {tile.name}
          </p>
        </div>

        <span
          className={`shrink-0 font-mono text-xs font-bold ${
            isBull
              ? "text-emerald-600 dark:text-bull dark:glow-bull"
              : "text-rose-600 dark:text-bear dark:glow-bear"
          }`}
        >
          {tile.change_pct >= 0 ? "+" : ""}
          {tile.change_pct.toFixed(2)}%
        </span>
      </div>

      {/* Mini Horizontal-Bar Histogram (Order-Flow / Volume Profile) */}
      <div className="mt-2.5 space-y-1">
        {(tile.histogram || []).slice(0, 6).map((barVal, idx) => (
          <div key={idx} className="flex items-center gap-1.5">
            <div className="h-1 flex-1 overflow-hidden rounded-full bg-slate-200/70 dark:bg-slate-800/80">
              <div
                style={{ width: `${Math.round(barVal * 100)}%` }}
                className={`h-full rounded-full transition-all duration-300 ${
                  isBull
                    ? "bg-emerald-500 dark:bg-bull dark:shadow-[0_0_6px_#22ff88]"
                    : "bg-rose-500 dark:bg-bear dark:shadow-[0_0_6px_#ff2d55]"
                }`}
              />
            </div>
          </div>
        ))}
      </div>

      {/* Hover Tooltip */}
      {isHovered && (
        <div
          className={`pointer-events-none absolute left-1/2 z-30 w-48 -translate-x-1/2 rounded-lg border border-indigo-500/40 bg-[#05080c]/95 p-2.5 text-left shadow-xl backdrop-blur-md ${
            tooltipPlacement === "bottom"
              ? "-bottom-2 translate-y-full"
              : "-top-2 -translate-y-full"
          }`}
        >
          <div className="flex items-center justify-between font-mono text-[10px] text-indigo-300">
            <span>{tile.ticker}</span>
            <span>VOL {tile.volume_label}</span>
          </div>
          <div className="mt-1 font-mono text-xs font-bold text-white">
            Price: {tile.price < 1 ? tile.price.toFixed(6) : tile.price.toLocaleString()}
          </div>
          <div
            className={`mt-1 font-mono text-[10px] uppercase tracking-wider ${
              isBull ? "text-bull" : "text-bear"
            }`}
          >
            AI Signal: {tile.ai_signal}
          </div>
        </div>
      )}
    </motion.div>
  );
}
