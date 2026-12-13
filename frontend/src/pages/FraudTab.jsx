import React, { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowUpDown, ShieldAlert, ShieldCheck, Sparkles } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ErrorBanner from "../components/ErrorBanner";
import ExportButtons from "../components/ExportButtons";
import LoadingSkeleton from "../components/LoadingSkeleton";
import { api } from "../services/api";

function RiskGauge({ score, flagged }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const radius = 78;
  const circumference = Math.PI * radius;
  const strokeDashoffset = circumference * (1 - clamped / 100);
  const strokeColor = clamped > 65 ? "#ff2d55" : clamped > 35 ? "#f59e0b" : "#22ff88";

  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid">
      <div className="flex w-full items-center justify-between">
        <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-slate-500 dark:text-indigo-300/80">
          Ensemble Risk Gauge
        </span>
        <span
          className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-mono text-[10px] font-bold uppercase tracking-wider ${
            flagged
              ? "border border-bear/40 bg-bear/15 text-rose-700 dark:text-bear"
              : "border border-bull/40 bg-bull/15 text-emerald-700 dark:text-bull"
          }`}
        >
          {flagged ? <ShieldAlert className="h-3 w-3" /> : <ShieldCheck className="h-3 w-3" />}
          {flagged ? "FLAGGED (>65)" : "CLEARED"}
        </span>
      </div>

      <div className="relative mt-3 flex flex-col items-center">
        <svg width="200" height="115" viewBox="0 0 200 115" className="overflow-visible">
          <defs>
            <filter id="gauge-glow">
              <feGaussianBlur stdDeviation="3" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>
          {/* Background arc */}
          <path
            d="M 22 100 A 78 78 0 0 1 178 100"
            fill="none"
            stroke="rgba(99, 102, 241, 0.2)"
            strokeWidth="14"
            strokeLinecap="round"
          />
          {/* Active score arc */}
          <path
            d="M 22 100 A 78 78 0 0 1 178 100"
            fill="none"
            stroke={strokeColor}
            strokeWidth="14"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            filter="url(#gauge-glow)"
            className="transition-all duration-500"
          />
        </svg>

        <div className="-mt-12 text-center">
          <div
            className={`font-mono text-3xl font-bold ${
              flagged ? "text-rose-600 dark:text-bear dark:glow-bear" : "text-emerald-600 dark:text-bull dark:glow-bull"
            }`}
          >
            {clamped.toFixed(1)}
          </div>
          <div className="font-mono text-[10px] uppercase tracking-widest text-slate-400">
            / 100 · Threshold 65
          </div>
        </div>
      </div>
    </div>
  );
}

export default function FraudTab() {
  const [transactionId, setTransactionId] = useState("TXN-9042");
  const [amount, setAmount] = useState("2450");
  const [hour, setHour] = useState("2");
  const [distanceKm, setDistanceKm] = useState("420");
  const [txns24h, setTxns24h] = useState("11");

  const [result, setResult] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [sortField, setSortField] = useState("created_at");
  const [sortDir, setSortDir] = useState("desc");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const loadAlerts = useCallback(async () => {
    try {
      const data = await api.getFraudAlerts(50);
      setAlerts(data.alerts || []);
    } catch {
      // Keep existing alerts if fetch fails
    }
  }, []);

  useEffect(() => {
    loadAlerts();
  }, [loadAlerts]);

  async function runScore(payload) {
    setLoading(true);
    setError("");
    try {
      const data = await api.scoreFraud(payload);
      setResult(data);
      if (data.flag) {
        await loadAlerts();
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    runScore({
      transaction_id: transactionId.trim() || "TXN-CUSTOM",
      amount: Number(amount),
      hour: Number(hour),
      distance_km: Number(distanceKm),
      txns_24h: Number(txns24h),
    });
  }

  function applyPreset(type) {
    if (type === "safe") {
      const p = {
        transaction_id: `TXN-${Math.floor(1000 + Math.random() * 9000)}`,
        amount: 48.5,
        hour: 14,
        distance_km: 4.2,
        txns_24h: 2,
      };
      setTransactionId(p.transaction_id);
      setAmount(String(p.amount));
      setHour(String(p.hour));
      setDistanceKm(String(p.distance_km));
      setTxns24h(String(p.txns_24h));
      runScore(p);
    } else {
      const p = {
        transaction_id: `TXN-${Math.floor(1000 + Math.random() * 9000)}`,
        amount: 2890.0,
        hour: 2,
        distance_km: 540.0,
        txns_24h: 13,
      };
      setTransactionId(p.transaction_id);
      setAmount(String(p.amount));
      setHour(String(p.hour));
      setDistanceKm(String(p.distance_km));
      setTxns24h(String(p.txns_24h));
      runScore(p);
    }
  }

  function toggleSort(field) {
    if (sortField === field) {
      setSortDir((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortField(field);
      setSortDir("desc");
    }
  }

  const sortedAlerts = useMemo(() => {
    const copy = [...alerts];
    copy.sort((a, b) => {
      const valA = a[sortField];
      const valB = b[sortField];
      if (typeof valA === "number" && typeof valB === "number") {
        return sortDir === "asc" ? valA - valB : valB - valA;
      }
      return sortDir === "asc"
        ? String(valA).localeCompare(String(valB))
        : String(valB).localeCompare(String(valA));
    });
    return copy;
  }, [alerts, sortField, sortDir]);

  return (
    <div className="space-y-6">
      {/* Transaction Simulator Form */}
      <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-indigo-500 dark:text-indigo-300">
              Isolation Forest · XGBoost · PyTorch Autoencoder
            </span>
            <h2 className="mt-0.5 text-lg font-bold tracking-tight">
              Real-Time Transaction Fraud Scorer
            </h2>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => applyPreset("safe")}
              className="rounded-lg border border-bull/40 bg-bull/10 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-emerald-700 hover:bg-bull/20 dark:text-bull"
            >
              Test Normal Txn
            </button>
            <button
              type="button"
              onClick={() => applyPreset("fraud")}
              className="rounded-lg border border-bear/40 bg-bear/10 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-rose-700 hover:bg-bear/20 dark:text-bear"
            >
              Test High-Risk Txn
            </button>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 grid gap-3 sm:grid-cols-6">
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Transaction ID
            </label>
            <input
              value={transactionId}
              onChange={(e) => setTransactionId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
            />
          </div>
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Amount ($)
            </label>
            <input
              type="number"
              min="0"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
            />
          </div>
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Hour (0–23)
            </label>
            <input
              type="number"
              min="0"
              max="23"
              value={hour}
              onChange={(e) => setHour(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
            />
          </div>
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Distance (km)
            </label>
            <input
              type="number"
              min="0"
              step="0.1"
              value={distanceKm}
              onChange={(e) => setDistanceKm(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
            />
          </div>
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Txns (24h)
            </label>
            <input
              type="number"
              min="0"
              value={txns24h}
              onChange={(e) => setTxns24h(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
            />
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-1.5 rounded-lg border border-indigo-400/50 bg-indigo-600 px-4 py-2 font-mono text-xs font-semibold uppercase tracking-wider text-white hover:bg-indigo-500 disabled:opacity-60"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {loading ? "Scoring..." : "Score Txn"}
            </button>
          </div>
        </form>

        {error && (
          <div className="mt-3">
            <ErrorBanner message={error} />
          </div>
        )}
      </div>

      {loading && <LoadingSkeleton rows={3} />}

      {/* Results: Risk Gauge + Reason Codes + SHAP Bar Chart */}
      {result && !loading && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <ExportButtons
              moduleName="Fraud Detection"
              title={`Fraud Analysis - ${result.transaction_id}`}
              summaryMetrics={{
                Transaction: result.transaction_id,
                RiskScore: result.risk_score,
                Flagged: result.flag,
                ModelStatus: result.model_status,
              }}
              chartPoints={(result.top_shap_features || []).map((f) => ({
                label: f.feature,
                value: f.shap_value,
              }))}
              notes={result.reason_codes}
            />
          </div>
          <div className="grid gap-6 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-5">
            <RiskGauge score={result.risk_score} flagged={result.flag} />

            {/* Model Sub-Scores & Reason Codes */}
            <div className="rounded-xl border border-slate-200/80 bg-white/85 p-4 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90">
              <div className="flex items-center justify-between">
                <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-slate-500 dark:text-indigo-300">
                  Reason Codes
                </span>
                <span className="font-mono text-[10px] uppercase text-slate-400">
                  {result.model_status}
                </span>
              </div>
              <div className="mt-2.5 flex flex-wrap gap-2">
                {result.reason_codes.map((code) => (
                  <span
                    key={code}
                    className={`rounded-md border px-2.5 py-1 font-mono text-[10px] font-semibold tracking-wider ${
                      result.flag
                        ? "border-bear/40 bg-bear/10 text-rose-700 dark:text-bear"
                        : "border-bull/40 bg-bull/10 text-emerald-700 dark:text-bull"
                    }`}
                  >
                    {code}
                  </span>
                ))}
              </div>

              <div className="mt-4 grid grid-cols-3 gap-2 border-t border-slate-200/70 pt-3 dark:border-indigo-500/20">
                {Object.entries(result.model_breakdown || {}).map(([name, val]) => (
                  <div key={name} className="rounded-lg bg-slate-100/70 p-2 dark:bg-[#05080c]/70">
                    <span className="block truncate font-mono text-[9px] uppercase text-slate-500">
                      {name.replace("_", " ")}
                    </span>
                    <span className="font-mono text-sm font-bold">{val.toFixed(1)}</span>
                  </div>
                ))}
              </div>

              <p className="mt-3 font-mono text-[10px] text-slate-500 dark:text-slate-400">
                {result.disclaimer}
              </p>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 lg:col-span-7">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="font-mono text-xs font-semibold uppercase tracking-[0.2em] text-indigo-500 dark:text-indigo-300">
                SHAP Feature Attribution ({result.transaction_id})
              </h3>
              <span className="font-mono text-[10px] text-slate-400">
                (+) Fraud Push / (-) Safe Push
              </span>
            </div>
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={result.top_shap_features} layout="vertical" margin={{ left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} />
                  <XAxis type="number" tick={{ fontSize: 11 }} />
                  <YAxis dataKey="feature" type="category" width={95} tick={{ fontSize: 11 }} />
                  <ReferenceLine x={0} stroke="rgba(148,163,184,0.5)" />
                  <Tooltip />
                  <Bar dataKey="shap_value" radius={[4, 4, 4, 4]}>
                    {result.top_shap_features.map((entry) => (
                      <Cell
                        key={entry.feature}
                        fill={entry.shap_value >= 0 ? "#ff2d55" : "#22ff88"}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
          </div>
        </div>
      )}

      {/* Sortable Flagged Alerts Table */}
      <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-rose-600 dark:text-bear">
              GET /api/fraud/alerts
            </span>
            <h3 className="text-base font-bold">Flagged Transactions Queue ({sortedAlerts.length})</h3>
          </div>
          <button
            type="button"
            onClick={loadAlerts}
            className="rounded-lg border border-slate-300 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider hover:border-indigo-400 dark:border-indigo-500/30"
          >
            Refresh Alerts
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-[10px] uppercase tracking-wider text-slate-500 dark:border-indigo-500/20 dark:text-slate-400">
                <th className="py-2.5 pr-4">Txn ID</th>
                <th className="py-2.5 pr-4">
                  <button
                    type="button"
                    onClick={() => toggleSort("risk_score")}
                    className="inline-flex items-center gap-1 hover:text-white"
                  >
                    Risk Score <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-2.5 pr-4">
                  <button
                    type="button"
                    onClick={() => toggleSort("amount")}
                    className="inline-flex items-center gap-1 hover:text-white"
                  >
                    Amount <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-2.5 pr-4">Hour / Dist</th>
                <th className="py-2.5 pr-4">
                  <button
                    type="button"
                    onClick={() => toggleSort("txns_24h")}
                    className="inline-flex items-center gap-1 hover:text-white"
                  >
                    Txns 24h <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-2.5 pr-4">Reason Codes</th>
                <th className="py-2.5">
                  <button
                    type="button"
                    onClick={() => toggleSort("created_at")}
                    className="inline-flex items-center gap-1 hover:text-white"
                  >
                    Timestamp <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/70 dark:divide-indigo-500/15">
              {sortedAlerts.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-6 text-center text-slate-400">
                    No flagged transactions yet. Score a high-risk transaction above to populate alerts.
                  </td>
                </tr>
              ) : (
                sortedAlerts.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-100/60 dark:hover:bg-indigo-500/5">
                    <td className="py-2.5 pr-4 font-bold text-slate-900 dark:text-white">
                      {item.transaction_id}
                    </td>
                    <td className="py-2.5 pr-4">
                      <span className="rounded bg-bear/15 px-2 py-0.5 font-bold text-rose-700 dark:text-bear">
                        {item.risk_score.toFixed(1)}
                      </span>
                    </td>
                    <td className="py-2.5 pr-4">${item.amount.toLocaleString()}</td>
                    <td className="py-2.5 pr-4 text-slate-500 dark:text-slate-300">
                      {item.hour}h · {item.distance_km}km
                    </td>
                    <td className="py-2.5 pr-4">{item.txns_24h}</td>
                    <td className="py-2.5 pr-4">
                      <div className="flex flex-wrap gap-1">
                        {(item.reason_codes || []).map((rc) => (
                          <span
                            key={rc}
                            className="rounded border border-bear/30 bg-bear/10 px-1.5 py-0.5 text-[9px] text-rose-700 dark:text-rose-300"
                          >
                            {rc}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="py-2.5 text-[11px] text-slate-400">
                      {new Date(item.created_at).toLocaleTimeString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
