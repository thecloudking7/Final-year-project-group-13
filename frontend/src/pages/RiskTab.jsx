import React, { useMemo, useState } from "react";
import { Plus, ShieldAlert, ShieldCheck, Trash2 } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ErrorBanner from "../components/ErrorBanner";
import ExportButtons from "../components/ExportButtons";
import LoadingSkeleton from "../components/LoadingSkeleton";
import { api } from "../services/api";

function CreditRiskGauge({ probability, band }) {
  const pct = Math.max(0, Math.min(100, (Number(probability) || 0) * 100));
  const radius = 72;
  const circumference = Math.PI * radius;
  const dashOffset = circumference * (1 - pct / 100);
  const stroke = band === "High" ? "#ff2d55" : band === "Medium" ? "#f59e0b" : "#22ff88";

  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-indigo-500/20 dark:bg-[#05080c]/70">
      <div className="flex w-full items-center justify-between">
        <span className="font-mono text-[10px] uppercase tracking-[0.2em] text-slate-500">
          Default Probability
        </span>
        <span
          className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-mono text-[10px] font-bold uppercase ${
            band === "High"
              ? "bg-bear/15 text-rose-700 dark:text-bear"
              : band === "Medium"
              ? "bg-amber-500/15 text-amber-700 dark:text-amber-300"
              : "bg-bull/15 text-emerald-700 dark:text-bull"
          }`}
        >
          {band === "High" ? <ShieldAlert className="h-3 w-3" /> : <ShieldCheck className="h-3 w-3" />}
          {band} Risk
        </span>
      </div>

      <svg width="184" height="108" viewBox="0 0 184 108" className="mt-2 overflow-visible">
        <path
          d="M 20 96 A 72 72 0 0 1 164 96"
          fill="none"
          stroke="rgba(99, 102, 241, 0.2)"
          strokeWidth="12"
          strokeLinecap="round"
        />
        <path
          d="M 20 96 A 72 72 0 0 1 164 96"
          fill="none"
          stroke={stroke}
          strokeWidth="12"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          className="transition-all duration-500"
        />
      </svg>

      <div className="-mt-11 text-center">
        <div className="font-mono text-2xl font-bold">{pct.toFixed(1)}%</div>
        <div className="font-mono text-[9px] uppercase tracking-widest text-slate-400">
          Credit Risk Band: {band}
        </div>
      </div>
    </div>
  );
}

export default function RiskTab() {
  // Credit scoring form state
  const [applicantId, setApplicantId] = useState("APP-2048");
  const [income, setIncome] = useState("48000");
  const [age, setAge] = useState("29");
  const [debtRatio, setDebtRatio] = useState("0.62");
  const [historyYears, setHistoryYears] = useState("3.5");
  const [latePayments, setLatePayments] = useState("3");
  const [creditResult, setCreditResult] = useState(null);
  const [creditError, setCreditError] = useState("");
  const [creditLoading, setCreditLoading] = useState(false);

  // Portfolio builder state
  const [portfolioValue, setPortfolioValue] = useState("100000");
  const [positions, setPositions] = useState([
    { symbol: "RELIANCE.NS", weight: "0.40" },
    { symbol: "TCS.NS", weight: "0.35" },
    { symbol: "INFY.NS", weight: "0.25" },
  ]);
  const [portfolioResult, setPortfolioResult] = useState(null);
  const [portfolioError, setPortfolioError] = useState("");
  const [portfolioLoading, setPortfolioLoading] = useState(false);

  async function runCreditScore(payload) {
    setCreditLoading(true);
    setCreditError("");
    try {
      const data = await api.scoreCreditRisk(payload);
      setCreditResult(data);
    } catch (err) {
      setCreditError(err.message);
    } finally {
      setCreditLoading(false);
    }
  }

  function handleCreditSubmit(e) {
    e.preventDefault();
    runCreditScore({
      applicant_id: applicantId.trim() || "APP-CUSTOM",
      income: Number(income),
      age: Number(age),
      debt_ratio: Number(debtRatio),
      credit_history_years: Number(historyYears),
      late_payments: Number(latePayments),
    });
  }

  function applyCreditPreset(kind) {
    const preset =
      kind === "low"
        ? {
            applicant_id: "APP-PRIME-01",
            income: 128000,
            age: 41,
            debt_ratio: 0.18,
            credit_history_years: 14.0,
            late_payments: 0,
          }
        : {
            applicant_id: "APP-SUB-99",
            income: 32000,
            age: 24,
            debt_ratio: 0.74,
            credit_history_years: 1.5,
            late_payments: 4,
          };
    setApplicantId(preset.applicant_id);
    setIncome(String(preset.income));
    setAge(String(preset.age));
    setDebtRatio(String(preset.debt_ratio));
    setHistoryYears(String(preset.credit_history_years));
    setLatePayments(String(preset.late_payments));
    runCreditScore(preset);
  }

  function addPositionRow() {
    setPositions((prev) => [...prev, { symbol: "HDFCBANK.NS", weight: "0.10" }]);
  }

  function removePositionRow(idx) {
    setPositions((prev) => (prev.length > 1 ? prev.filter((_, i) => i !== idx) : prev));
  }

  function updatePositionRow(idx, field, val) {
    setPositions((prev) =>
      prev.map((row, i) => (i === idx ? { ...row, [field]: val } : row))
    );
  }

  async function handlePortfolioSubmit(e) {
    e.preventDefault();
    setPortfolioLoading(true);
    setPortfolioError("");
    try {
      const cleaned = positions
        .filter((p) => p.symbol.trim() && Number(p.weight) > 0)
        .map((p) => ({ symbol: p.symbol.trim().toUpperCase(), weight: Number(p.weight) }));

      const data = await api.analyzePortfolioRisk({
        portfolio_name: "FinSight Custom Allocation",
        portfolio_value: Number(portfolioValue) || 100000,
        positions: cleaned,
      });
      setPortfolioResult(data);
    } catch (err) {
      setPortfolioError(err.message);
    } finally {
      setPortfolioLoading(false);
    }
  }

  const mcChartData = useMemo(() => {
    return (portfolioResult?.monte_carlo || []).map((pt) => ({
      day: `D${pt.day}`,
      p50: pt.p50,
      band: [pt.p5, pt.p95],
    }));
  }, [portfolioResult]);

  return (
    <div className="space-y-6">
      {/* SECTION 1: CREDIT RISK SCORER */}
      <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-indigo-500 dark:text-indigo-300">
              Credit Default Classifier · SHAP Reason Codes
            </span>
            <h2 className="mt-0.5 text-lg font-bold tracking-tight">
              Applicant Credit Risk Scorer
            </h2>
          </div>

          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => applyCreditPreset("low")}
              className="rounded-lg border border-bull/40 bg-bull/10 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-emerald-700 hover:bg-bull/20 dark:text-bull"
            >
              Low-Risk Preset
            </button>
            <button
              type="button"
              onClick={() => applyCreditPreset("high")}
              className="rounded-lg border border-bear/40 bg-bear/10 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-rose-700 hover:bg-bear/20 dark:text-bear"
            >
              High-Risk Preset
            </button>
          </div>
        </div>

        <form onSubmit={handleCreditSubmit} className="mt-4 grid gap-3 sm:grid-cols-6">
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Income ($)
            </label>
            <input
              type="number"
              min="1000"
              value={income}
              onChange={(e) => setIncome(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
            />
          </div>
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Age
            </label>
            <input
              type="number"
              min="18"
              max="100"
              value={age}
              onChange={(e) => setAge(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
            />
          </div>
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Debt Ratio
            </label>
            <input
              type="number"
              step="0.01"
              min="0"
              max="5"
              value={debtRatio}
              onChange={(e) => setDebtRatio(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
            />
          </div>
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              History (Yrs)
            </label>
            <input
              type="number"
              step="0.5"
              min="0"
              value={historyYears}
              onChange={(e) => setHistoryYears(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
            />
          </div>
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
              Late Pmts
            </label>
            <input
              type="number"
              min="0"
              value={latePayments}
              onChange={(e) => setLatePayments(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
            />
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              disabled={creditLoading}
              className="w-full rounded-lg border border-indigo-400/50 bg-indigo-600 px-4 py-2 font-mono text-xs font-semibold uppercase tracking-wider text-white hover:bg-indigo-500 disabled:opacity-60"
            >
              {creditLoading ? "Scoring..." : "Score Credit"}
            </button>
          </div>
        </form>
        {creditError && (
          <div className="mt-3">
            <ErrorBanner message={creditError} />
          </div>
        )}

        {creditLoading && <LoadingSkeleton rows={2} />}

        {creditResult && (
          <div className="mt-5 grid gap-5 lg:grid-cols-12">
            <div className="lg:col-span-4">
              <CreditRiskGauge
                probability={creditResult.default_probability}
                band={creditResult.risk_band}
              />
            </div>

            <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-indigo-500/20 dark:bg-[#05080c]/70 lg:col-span-8">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-indigo-400">
                  Top SHAP Reason Codes · {creditResult.model_used}
                </span>
                <span className="font-mono text-[10px] uppercase text-slate-400">
                  {creditResult.model_status}
                </span>
              </div>

              <div className="mt-2.5 flex flex-wrap gap-2">
                {creditResult.reason_codes.map((code) => (
                  <span
                    key={code}
                    className={`rounded-md border px-2.5 py-1 font-mono text-[10px] font-semibold tracking-wider ${
                      creditResult.risk_band === "High"
                        ? "border-bear/40 bg-bear/10 text-rose-700 dark:text-bear"
                        : "border-bull/40 bg-bull/10 text-emerald-700 dark:text-bull"
                    }`}
                  >
                    {code}
                  </span>
                ))}
              </div>

              <div className="mt-4 space-y-2">
                {creditResult.top_shap_reasons.map((item) => (
                  <div key={item.feature} className="flex items-center justify-between font-mono text-xs">
                    <span className="text-slate-600 dark:text-slate-300">
                      {item.feature} ({item.reason_code})
                    </span>
                    <span
                      className={`font-bold ${
                        item.shap_value >= 0 ? "text-rose-600 dark:text-bear" : "text-emerald-600 dark:text-bull"
                      }`}
                    >
                      {item.shap_value >= 0 ? "+" : ""}
                      {item.shap_value.toFixed(4)}
                    </span>
                  </div>
                ))}
              </div>
              <p className="mt-3 font-mono text-[10px] text-slate-400">
                {creditResult.disclaimer}
              </p>
            </div>
          </div>
        )}
      </div>

      {/* SECTION 2: PORTFOLIO BUILDER, MONTE CARLO, DRAWDOWN & STRESS TESTS */}
      <div className="rounded-2xl border border-slate-200/80 bg-white/85 p-5 backdrop-blur-md dark:border-indigo-500/25 dark:bg-[#090f18]/90 dark:shadow-neon-grid">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-bull">
              VaR / CVaR · 1,000-Path Monte Carlo · Stress Shocks
            </span>
            <h2 className="mt-0.5 text-lg font-bold tracking-tight">
              Portfolio Risk Builder &amp; Simulation
            </h2>
          </div>

          <button
            type="button"
            onClick={addPositionRow}
            className="flex items-center gap-1 rounded-lg border border-indigo-400/40 bg-indigo-500/10 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-indigo-600 hover:bg-indigo-500/20 dark:text-indigo-300"
          >
            <Plus className="h-3.5 w-3.5" /> Add Ticker
          </button>
        </div>

        <form onSubmit={handlePortfolioSubmit} className="mt-4 space-y-3">
          <div className="grid gap-3 sm:grid-cols-4">
            <div>
              <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
                Portfolio Capital ($)
              </label>
              <input
                type="number"
                min="1000"
                value={portfolioValue}
                onChange={(e) => setPortfolioValue(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono text-sm dark:border-indigo-500/30"
              />
            </div>

            <div className="sm:col-span-3 space-y-2">
              <label className="block font-mono text-[10px] uppercase tracking-widest text-slate-500">
                Allocations (Ticker &amp; Weight)
              </label>
              <div className="grid gap-2 sm:grid-cols-3">
                {positions.map((pos, idx) => (
                  <div
                    key={idx}
                    className="flex items-center gap-2 rounded-lg border border-slate-200 p-1.5 dark:border-indigo-500/25"
                  >
                    <input
                      value={pos.symbol}
                      onChange={(e) => updatePositionRow(idx, "symbol", e.target.value.toUpperCase())}
                      placeholder="RELIANCE.NS"
                      className="w-28 bg-transparent px-2 py-1 font-mono text-xs font-bold uppercase focus:outline-none"
                    />
                    <input
                      type="number"
                      step="0.01"
                      min="0.01"
                      value={pos.weight}
                      onChange={(e) => updatePositionRow(idx, "weight", e.target.value)}
                      className="w-16 rounded border border-slate-200 bg-transparent px-1.5 py-1 font-mono text-xs dark:border-indigo-500/30"
                    />
                    <button
                      type="button"
                      onClick={() => removePositionRow(idx)}
                      aria-label="Remove ticker"
                      className="ml-auto p-1 text-slate-400 hover:text-bear"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <button
              type="submit"
              disabled={portfolioLoading}
              className="rounded-lg border border-bull/50 bg-bull/15 px-5 py-2 font-mono text-xs font-semibold uppercase tracking-widest text-emerald-700 hover:bg-bull/25 dark:text-bull disabled:opacity-60"
            >
              {portfolioLoading ? "Simulating 1,000 Paths..." : "Run Portfolio Risk & Monte Carlo"}
            </button>

            {(portfolioResult || creditResult) && (
              <ExportButtons
                moduleName="Risk Assessment"
                title="FinSight AI Credit & Portfolio Risk Report"
                summaryMetrics={{
                  CreditRiskBand: creditResult?.risk_band ?? "Not Scored",
                  DefaultProb: creditResult?.default_probability ?? "N/A",
                  PortfolioVolPct: portfolioResult?.annual_volatility_pct ?? "N/A",
                  SharpeRatio: portfolioResult?.sharpe_ratio ?? "N/A",
                  VaR95: portfolioResult?.var_95 ?? "N/A",
                  CVaR95: portfolioResult?.cvar_95 ?? "N/A",
                }}
                chartPoints={(portfolioResult?.stress_tests || []).map((st) => ({
                  label: st.scenario,
                  value: st.portfolio_impact_pct,
                }))}
                notes={creditResult?.reason_codes || []}
              />
            )}
          </div>
        </form>
        {portfolioError && (
          <div className="mt-3">
            <ErrorBanner message={portfolioError} />
          </div>
        )}
        {portfolioLoading && <div className="mt-4"><LoadingSkeleton rows={3} /></div>}

        {portfolioResult && (
          <div className="mt-6 space-y-6">
            {/* Metric Cards */}
            <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
              <div className="rounded-xl border border-slate-200/80 p-3.5 dark:border-indigo-500/20 dark:bg-[#05080c]/70">
                <span className="font-mono text-[9px] uppercase tracking-widest text-slate-400">
                  Volatility (Ann.)
                </span>
                <p className="mt-1 font-mono text-lg font-bold">
                  {portfolioResult.annual_volatility_pct.toFixed(2)}%
                </p>
              </div>
              <div className="rounded-xl border border-slate-200/80 p-3.5 dark:border-indigo-500/20 dark:bg-[#05080c]/70">
                <span className="font-mono text-[9px] uppercase tracking-widest text-slate-400">
                  Sharpe Ratio
                </span>
                <p className="mt-1 font-mono text-lg font-bold text-emerald-600 dark:text-bull">
                  {portfolioResult.sharpe_ratio.toFixed(2)}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200/80 p-3.5 dark:border-indigo-500/20 dark:bg-[#05080c]/70">
                <span className="font-mono text-[9px] uppercase tracking-widest text-slate-400">
                  Max Drawdown
                </span>
                <p className="mt-1 font-mono text-lg font-bold text-rose-600 dark:text-bear">
                  -{portfolioResult.max_drawdown_pct.toFixed(2)}%
                </p>
              </div>
              <div className="rounded-xl border border-slate-200/80 p-3.5 dark:border-indigo-500/20 dark:bg-[#05080c]/70">
                <span className="font-mono text-[9px] uppercase tracking-widest text-slate-400">
                  95% VaR / CVaR
                </span>
                <p className="mt-1 font-mono text-sm font-bold text-amber-500">
                  ${portfolioResult.var_95.toLocaleString()} / ${portfolioResult.cvar_95.toLocaleString()}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200/80 p-3.5 dark:border-indigo-500/20 dark:bg-[#05080c]/70">
                <span className="font-mono text-[9px] uppercase tracking-widest text-slate-400">
                  99% VaR / CVaR
                </span>
                <p className="mt-1 font-mono text-sm font-bold text-rose-600 dark:text-bear">
                  ${portfolioResult.var_99.toLocaleString()} / ${portfolioResult.cvar_99.toLocaleString()}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200/80 p-3.5 dark:border-indigo-500/20 dark:bg-[#05080c]/70">
                <span className="font-mono text-[9px] uppercase tracking-widest text-slate-400">
                  Data Source
                </span>
                <p className="mt-1 font-mono text-sm font-bold text-indigo-400">
                  {portfolioResult.data_source}
                </p>
              </div>
            </div>

            {/* Monte Carlo Fan Chart */}
            <div className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-4 dark:border-indigo-500/20 dark:bg-[#05080c]/70">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="font-mono text-xs font-semibold uppercase tracking-[0.2em] text-indigo-500 dark:text-indigo-300">
                  Monte Carlo 30-Day Fan Chart (1,000 Paths · p5 / p50 / p95)
                </h3>
                <span className="font-mono text-[10px] text-slate-400">
                  {portfolioResult.disclaimer}
                </span>
              </div>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={mcChartData}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.14} />
                    <XAxis dataKey="day" tick={{ fontSize: 10 }} minTickGap={4} />
                    <YAxis domain={["auto", "auto"]} tick={{ fontSize: 10 }} width={68} />
                    <Tooltip />
                    <Legend />
                    <Area
                      type="monotone"
                      dataKey="band"
                      name="p5–p95 Confidence Fan"
                      stroke="none"
                      fill="#6366f1"
                      fillOpacity={0.24}
                    />
                    <Line
                      type="monotone"
                      dataKey="p50"
                      name="Median (p50)"
                      stroke="#22ff88"
                      strokeWidth={2.2}
                      dot={false}
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Drawdown Curve & Stress Tests */}
            <div className="grid gap-6 lg:grid-cols-2">
              <div className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-4 dark:border-indigo-500/20 dark:bg-[#05080c]/70">
                <h3 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.2em] text-rose-600 dark:text-bear">
                  Historical Drawdown Profile (%)
                </h3>
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={portfolioResult.drawdown_series}>
                      <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.14} />
                      <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={20} />
                      <YAxis tick={{ fontSize: 10 }} width={44} />
                      <Tooltip />
                      <Area
                        type="monotone"
                        dataKey="drawdown_pct"
                        name="Drawdown %"
                        stroke="#ff2d55"
                        fill="#ff2d55"
                        fillOpacity={0.22}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-4 dark:border-indigo-500/20 dark:bg-[#05080c]/70">
                <h3 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.2em] text-amber-500">
                  Stress-Test Scenarios (Estimated Impact %)
                </h3>
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={portfolioResult.stress_tests}>
                      <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.14} />
                      <XAxis dataKey="scenario" tick={{ fontSize: 10 }} />
                      <YAxis tick={{ fontSize: 10 }} width={44} />
                      <Tooltip />
                      <Bar dataKey="portfolio_impact_pct" name="Impact %" radius={[6, 6, 0, 0]}>
                        {portfolioResult.stress_tests.map((item) => (
                          <Cell
                            key={item.scenario}
                            fill={item.portfolio_impact_pct <= -20 ? "#ff2d55" : "#f59e0b"}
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
      </div>
    </div>
  );
}
