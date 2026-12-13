import React from "react";
import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, ShieldCheck, TrendingDown, TrendingUp, X } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export default function StockDetailDrawer({ tile, onClose }) {
  const isBull = tile?.side === "bullish";
  const chartData = (tile?.price_history || []).map((val, idx) => ({
    step: `T-${12 - idx}`,
    price: val,
  }));
  if (tile) {
    chartData.push({ step: "AI Target", price: tile.ai_predicted_target });
  }

  return (
    <AnimatePresence>
      {tile && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-sm">
          <motion.aside
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", damping: 28, stiffness: 280 }}
            className="flex h-full w-full max-w-md flex-col justify-between overflow-y-auto border-l border-indigo-500/30 bg-white p-6 shadow-2xl dark:bg-[#070c14]"
          >
            <div className="space-y-5">
              <div className="flex items-start justify-between">
                <div>
                  <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-indigo-500 dark:text-indigo-300">
                    FinSight AI Deep Inspection
                  </span>
                  <h2 className="mt-1 flex items-center gap-2 font-mono text-2xl font-bold">
                    {tile.ticker}
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs ${
                        isBull
                          ? "bg-emerald-500/15 text-emerald-700 dark:bg-bull/15 dark:text-bull"
                          : "bg-rose-500/15 text-rose-700 dark:bg-bear/15 dark:text-bear"
                      }`}
                    >
                      {tile.change_pct >= 0 ? "+" : ""}
                      {tile.change_pct.toFixed(2)}%
                    </span>
                  </h2>
                  <p className="text-xs text-slate-500 dark:text-slate-400">{tile.name}</p>
                </div>

                <button
                  type="button"
                  onClick={onClose}
                  aria-label="Close stock detail drawer"
                  className="rounded-lg border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-100 dark:border-indigo-500/25 dark:text-slate-300 dark:hover:bg-slate-900"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              {/* Price + AI Forecast Chart */}
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-indigo-500/20 dark:bg-[#0b111c]">
                <div className="mb-2 flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  <span>Price Trajectory &amp; AI Target</span>
                  <span>VOL {tile.volume_label}</span>
                </div>
                <div className="h-48 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} />
                      <XAxis dataKey="step" tick={{ fontSize: 10 }} />
                      <YAxis domain={["auto", "auto"]} tick={{ fontSize: 10 }} width={56} />
                      <Tooltip />
                      <Area
                        type="monotone"
                        dataKey="price"
                        stroke={isBull ? "#22ff88" : "#ff2d55"}
                        fill={isBull ? "#22ff88" : "#ff2d55"}
                        fillOpacity={0.18}
                        strokeWidth={2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* AI Prediction & Risk Score Cards */}
              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-xl border border-slate-200 p-3.5 dark:border-indigo-500/20 dark:bg-[#0b111c]">
                  <span className="font-mono text-[10px] uppercase tracking-wider text-slate-500">
                    AI Prediction Target
                  </span>
                  <div className="mt-1 flex items-center gap-1.5 font-mono text-lg font-bold">
                    {isBull ? (
                      <TrendingUp className="h-4 w-4 text-bull" />
                    ) : (
                      <TrendingDown className="h-4 w-4 text-bear" />
                    )}
                    <span>
                      {tile.ai_predicted_target < 1
                        ? tile.ai_predicted_target.toFixed(6)
                        : tile.ai_predicted_target.toLocaleString()}
                    </span>
                  </div>
                  <p className="mt-1 font-mono text-[10px] text-indigo-400">{tile.ai_signal}</p>
                </div>

                <div className="rounded-xl border border-slate-200 p-3.5 dark:border-indigo-500/20 dark:bg-[#0b111c]">
                  <span className="font-mono text-[10px] uppercase tracking-wider text-slate-500">
                    Composite Risk Score
                  </span>
                  <div className="mt-1 font-mono text-lg font-bold">
                    {tile.risk_score.toFixed(1)} / 100
                  </div>
                  <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                    <div
                      style={{ width: `${Math.min(100, tile.risk_score)}%` }}
                      className={`h-full rounded-full ${
                        tile.risk_score >= 65
                          ? "bg-bear"
                          : tile.risk_score >= 40
                          ? "bg-amber-400"
                          : "bg-bull"
                      }`}
                    />
                  </div>
                </div>
              </div>

              {/* Fraud / Anomaly Flag */}
              <div
                className={`flex items-start gap-3 rounded-xl border p-3.5 ${
                  tile.anomaly_flag
                    ? "border-bear/40 bg-bear/10 text-rose-800 dark:text-rose-200"
                    : "border-bull/30 bg-bull/10 text-emerald-800 dark:text-emerald-200"
                }`}
              >
                {tile.anomaly_flag ? (
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-bear" />
                ) : (
                  <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-bull" />
                )}
                <div className="font-mono text-xs">
                  <div className="font-bold uppercase tracking-wider">
                    {tile.anomaly_flag ? "Fraud / Anomaly Flag Triggered" : "Order Flow Normal"}
                  </div>
                  <p className="mt-0.5 text-[11px] opacity-85">
                    {tile.anomaly_flag
                      ? "Unusual volume-to-volatility divergence detected by anomaly monitor."
                      : "No unusual volume or order-flow anomalies detected."}
                  </p>
                </div>
              </div>
            </div>

            <p className="mt-6 border-t border-slate-200 pt-3 font-mono text-[10px] text-slate-500 dark:border-indigo-500/20 dark:text-slate-400">
              Predictions are informational, not financial advice.
            </p>
          </motion.aside>
        </div>
      )}
    </AnimatePresence>
  );
}
