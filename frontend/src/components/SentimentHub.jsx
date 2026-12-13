import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";

function useCountUp(target, durationMs = 700) {
  const [display, setDisplay] = useState(target);

  useEffect(() => {
    const startVal = 0;
    const startTime = performance.now();
    let raf = 0;

    const tick = (now) => {
      const progress = Math.min(1, (now - startTime) / durationMs);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Math.round(startVal + (target - startVal) * eased));
      if (progress < 1) {
        raf = requestAnimationFrame(tick);
      }
    };

    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, durationMs]);

  return display;
}

export default function SentimentHub({
  bullishCount,
  bearishCount,
  markerValue,
  bullishTiles = [],
  bearishTiles = [],
  activeFilter,
  onFilterSide,
  hubRef,
}) {
  const animatedBull = useCountUp(bullishCount);
  const animatedBear = useCountUp(bearishCount);

  const bullBars = bullishTiles.length ? bullishTiles : [{ ticker: "B1", signal_strength: 0.7 }];
  const bearBars = bearishTiles.length ? bearishTiles : [{ ticker: "S1", signal_strength: 0.8 }];

  return (
    <div className="flex flex-col items-center justify-between h-full">
      {/* TOP OF HUB: Big Animated Counters */}
      <div className="mb-4 flex items-center justify-center gap-6 rounded-xl border border-slate-200/80 bg-white/80 px-5 py-2.5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid">
        <button
          type="button"
          onClick={() => onFilterSide(activeFilter === "bullish" ? "all" : "bullish")}
          className={`text-center transition-opacity ${
            activeFilter === "bearish" ? "opacity-45" : "opacity-100"
          }`}
        >
          <span className="block font-mono text-[10px] uppercase tracking-[0.22em] text-emerald-700 dark:text-bull/80">
            BULLISH
          </span>
          <span className="font-mono text-2xl sm:text-3xl font-bold text-emerald-600 dark:text-bull dark:glow-bull">
            {animatedBull}
          </span>
        </button>

        <div className="h-9 w-px bg-slate-200 dark:bg-indigo-500/30" />

        <button
          type="button"
          onClick={() => onFilterSide(activeFilter === "bearish" ? "all" : "bearish")}
          className={`text-center transition-opacity ${
            activeFilter === "bullish" ? "opacity-45" : "opacity-100"
          }`}
        >
          <span className="block font-mono text-[10px] uppercase tracking-[0.22em] text-rose-700 dark:text-bear/80">
            BEARISH
          </span>
          <span className="font-mono text-2xl sm:text-3xl font-bold text-rose-600 dark:text-bear dark:glow-bear">
            {animatedBear}
          </span>
        </button>
      </div>

      {/* CENTER VERTICAL HUB BAR */}
      <div
        ref={hubRef}
        className="relative flex w-36 sm:w-44 flex-1 min-h-[340px] flex-col overflow-hidden rounded-2xl border border-slate-300 bg-white/75 backdrop-blur-md dark:border-indigo-500/35 dark:bg-[#080d16]/90 dark:shadow-[0_0_32px_rgba(99,102,241,0.22)]"
      >
        {/* Top half: Bullish green zone */}
        <button
          type="button"
          onClick={() => onFilterSide(activeFilter === "bullish" ? "all" : "bullish")}
          title="Click to filter bullish tiles"
          className={`group relative flex flex-1 flex-col justify-between p-2.5 text-left transition-all ${
            activeFilter === "bullish"
              ? "bg-bull/15 ring-1 ring-inset ring-bull/50"
              : activeFilter === "bearish"
              ? "opacity-35"
              : "bg-bull/[0.06] hover:bg-bull/15"
          }`}
        >
          <span className="font-mono text-[9px] uppercase tracking-[0.2em] text-emerald-700 dark:text-bull">
            BULL FLOW
          </span>
          <div className="my-auto flex flex-col gap-1.5 py-2">
            {bullBars.concat(bullBars).slice(0, 12).map((item, idx) => (
              <motion.div
                key={`${item.ticker}-${idx}`}
                initial={{ scaleX: 0 }}
                animate={{ scaleX: 1 }}
                transition={{ duration: 0.45, delay: idx * 0.025 }}
                style={{ width: `${Math.round(28 + item.signal_strength * 70)}%` }}
                className="h-1.5 origin-left rounded-full bg-emerald-500 dark:bg-bull dark:shadow-[0_0_8px_#22ff88]"
              />
            ))}
          </div>
        </button>

        {/* Glowing White Horizontal Split Line with Marker */}
        <div className="relative z-10 flex items-center justify-center">
          <div className="h-[2px] w-full bg-white shadow-[0_0_12px_#ffffff,0_0_24px_rgba(255,255,255,0.8)]" />
          <span className="absolute rounded-full border border-white/70 bg-[#05080c] px-2 py-0.5 font-mono text-[10px] font-bold text-white shadow-[0_0_10px_rgba(255,255,255,0.6)]">
            {markerValue.toFixed(1)}%
          </span>
        </div>

        {/* Bottom half: Bearish red zone */}
        <button
          type="button"
          onClick={() => onFilterSide(activeFilter === "bearish" ? "all" : "bearish")}
          title="Click to filter bearish tiles"
          className={`group relative flex flex-1 flex-col justify-between p-2.5 text-left transition-all ${
            activeFilter === "bearish"
              ? "bg-bear/15 ring-1 ring-inset ring-bear/50"
              : activeFilter === "bullish"
              ? "opacity-35"
              : "bg-bear/[0.06] hover:bg-bear/15"
          }`}
        >
          <div className="my-auto flex flex-col gap-1.5 py-2">
            {bearBars.concat(bearBars).slice(0, 12).map((item, idx) => (
              <motion.div
                key={`${item.ticker}-${idx}`}
                initial={{ scaleX: 0 }}
                animate={{ scaleX: 1 }}
                transition={{ duration: 0.45, delay: idx * 0.025 }}
                style={{ width: `${Math.round(28 + item.signal_strength * 70)}%` }}
                className="h-1.5 origin-left rounded-full bg-rose-500 dark:bg-bear dark:shadow-[0_0_8px_#ff2d55]"
              />
            ))}
          </div>
          <span className="font-mono text-[9px] uppercase tracking-[0.2em] text-rose-700 dark:text-bear">
            BEAR FLOW
          </span>
        </button>
      </div>

      {activeFilter !== "all" && (
        <button
          type="button"
          onClick={() => onFilterSide("all")}
          className="mt-2 font-mono text-[10px] uppercase tracking-widest text-indigo-500 hover:underline dark:text-indigo-300"
        >
          Reset filter ({activeFilter})
        </button>
      )}
    </div>
  );
}
