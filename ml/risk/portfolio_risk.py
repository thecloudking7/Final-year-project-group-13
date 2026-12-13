"""Portfolio Risk Analytics, Monte Carlo Simulation, and Stress Testing.

Computes portfolio volatility, Sharpe ratio, max drawdown curve, historical VaR
and CVaR (95% and 99%), 1,000-path 30-day Monte Carlo percentiles (p5/p50/p95),
and deterministic stress scenarios (-10%, -20%, -30% equity shocks + rate shock).

Disclaimer: Predictions are informational, not financial advice.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from ml.stocks.train_stocks import fetch_ohlcv_5y


def compute_portfolio_risk_metrics(
    positions: List[Tuple[str, float]],
    portfolio_value: float = 100000.0,
    risk_free_rate: float = 0.06,
    n_paths: int = 1000,
    horizon_days: int = 30,
) -> Dict[str, object]:
    """Compute historical risk metrics, Monte Carlo percentiles, and stress tests."""
    if not positions:
        raise ValueError("Portfolio must contain at least one position.")

    total_w = sum(max(w, 0.0) for _, w in positions) or 1.0
    norm_positions = [(sym.upper().strip(), max(w, 0.0) / total_w) for sym, w in positions]

    # Fetch 5-year OHLCV per ticker (yfinance with synthetic fallback) and align dates
    series_map: Dict[str, pd.Series] = {}
    sources: set[str] = set()
    for sym, _weight in norm_positions:
        df, src = fetch_ohlcv_5y(sym, period="2y")
        sources.add(src)
        s = df.set_index("Date")["Close"].astype(float).pct_change().dropna()
        series_map[sym] = s

    aligned_returns = pd.DataFrame(series_map).dropna()
    if aligned_returns.empty:
        # Ensure at least synthetic alignment if dates differed across sources
        min_len = min(len(s) for s in series_map.values())
        aligned_returns = pd.DataFrame(
            {sym: s.tail(min_len).values for sym, s in series_map.items()}
        )

    weights_vec = np.array([w for _, w in norm_positions], dtype=float)
    port_returns = (aligned_returns.values @ weights_vec).astype(float)
    recent_returns = port_returns[-252:] if len(port_returns) >= 252 else port_returns

    # Annualized volatility & Sharpe ratio
    daily_mean = float(np.mean(recent_returns))
    daily_std = float(np.std(recent_returns, ddof=1)) if len(recent_returns) > 1 else 0.012
    annual_vol = daily_std * math.sqrt(252.0)
    annual_ret = daily_mean * 252.0
    sharpe = (annual_ret - risk_free_rate) / max(annual_vol, 1e-6)

    # Cumulative equity & drawdown curve (last 90 trading days for chart clarity)
    equity_curve = np.cumprod(1.0 + recent_returns)
    running_peak = np.maximum.accumulate(equity_curve)
    drawdowns = (equity_curve / running_peak) - 1.0
    max_drawdown_pct = float(abs(np.min(drawdowns)) * 100.0)

    if isinstance(aligned_returns.index, pd.DatetimeIndex):
        dates = [d.strftime("%Y-%m-%d") for d in aligned_returns.index[-len(recent_returns) :]]
    else:
        dates = [f"T-{len(recent_returns) - i}" for i in range(len(recent_returns))]

    dd_tail_n = min(90, len(drawdowns))
    drawdown_series = [
        {"date": dates[-dd_tail_n + i], "drawdown_pct": round(float(drawdowns[-dd_tail_n + i] * 100.0), 2)}
        for i in range(dd_tail_n)
    ]

    # Historical VaR and CVaR (Expected Shortfall) as positive USD loss amounts
    def _hist_var_cvar(alpha: float) -> Tuple[float, float]:
        q_ret = float(np.quantile(recent_returns, 1.0 - alpha))
        tail = recent_returns[recent_returns <= q_ret]
        cvar_ret = float(np.mean(tail)) if len(tail) > 0 else q_ret
        var_usd = round(max(0.0, -q_ret * portfolio_value), 2)
        cvar_usd = round(max(var_usd, -cvar_ret * portfolio_value), 2)
        return var_usd, cvar_usd

    var_95, cvar_95 = _hist_var_cvar(0.95)
    var_99, cvar_99 = _hist_var_cvar(0.99)

    # Monte Carlo simulation (1,000 GBM paths over 30 trading days)
    rng = np.random.default_rng(42)
    drift = daily_mean - 0.5 * (daily_std ** 2)
    shocks = rng.normal(loc=0.0, scale=daily_std, size=(n_paths, horizon_days))
    log_paths = np.cumsum(drift + shocks, axis=1)
    mc_values = portfolio_value * np.exp(log_paths)

    monte_carlo: List[Dict[str, float | int]] = [
        {
            "day": 0,
            "p5": round(portfolio_value, 2),
            "p50": round(portfolio_value, 2),
            "p95": round(portfolio_value, 2),
        }
    ]
    for d in range(horizon_days):
        col = mc_values[:, d]
        monte_carlo.append(
            {
                "day": d + 1,
                "p5": round(float(np.percentile(col, 5)), 2),
                "p50": round(float(np.percentile(col, 50)), 2),
                "p95": round(float(np.percentile(col, 95)), 2),
            }
        )

    # Stress-test scenarios scaled by portfolio beta/volatility sensitivity
    vol_sensitivity = max(0.75, min(1.45, annual_vol / 0.18))
    scenarios = [
        ("Market -10%", -10.0, -10.0 * vol_sensitivity),
        ("Market -20%", -20.0, -20.0 * vol_sensitivity),
        ("Market -30%", -30.0, -30.0 * vol_sensitivity),
        ("Rate Shock (+200bps)", -6.5, -6.5 * (0.85 + 0.35 * vol_sensitivity)),
    ]
    stress_tests = [
        {
            "scenario": label,
            "shock_pct": shock,
            "portfolio_impact_pct": round(max(-95.0, impact_pct), 2),
            "estimated_loss_usd": round(
                abs(max(-95.0, impact_pct) / 100.0) * portfolio_value, 2
            ),
        }
        for label, shock, impact_pct in scenarios
    ]

    data_source = "yfinance" if sources == {"yfinance"} else "synthetic_ohlcv"

    return {
        "annual_volatility_pct": round(annual_vol * 100.0, 2),
        "sharpe_ratio": round(sharpe, 3),
        "max_drawdown_pct": round(max_drawdown_pct, 2),
        "var_95": var_95,
        "cvar_95": cvar_95,
        "var_99": var_99,
        "cvar_99": cvar_99,
        "monte_carlo": monte_carlo,
        "drawdown_series": drawdown_series,
        "stress_tests": stress_tests,
        "data_source": data_source,
    }
