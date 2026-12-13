/**
 * Mock market sentiment datasets used as immediate fallback and initial state
 * matching the FastAPI GET /api/market/sentiment schema.
 */

function makeTile(
  ticker,
  name,
  side,
  price,
  change_pct,
  volume_label,
  count_badge,
  signal_strength,
  ai_signal,
  risk_score,
  anomaly_flag = false
) {
  const seed = ticker.split("").reduce((acc, ch) => acc + ch.charCodeAt(0), 0);
  const histogram = Array.from({ length: 10 }, (_, i) =>
    Number((0.25 + 0.75 * Math.abs(Math.sin(seed * 0.3 + i * 0.75)) * signal_strength).toFixed(2))
  );
  const dir = side === "bullish" ? 1 : -1;
  const price_history = Array.from({ length: 12 }, (_, i) =>
    Number(
      (price * (1 - dir * 0.03 * (1 - i / 11) + Math.sin(i + seed) * 0.006)).toFixed(2)
    )
  );
  const ai_predicted_target = Number(
    (price * (1 + dir * (0.025 + signal_strength * 0.04))).toFixed(2)
  );

  return {
    ticker,
    name,
    side,
    price,
    change_pct,
    volume_label,
    count_badge,
    signal_strength,
    ai_signal,
    ai_predicted_target,
    risk_score,
    anomaly_flag,
    histogram,
    price_history,
  };
}

export const MOCK_MARKET_SENTIMENT = {
  nifty50: {
    universe: "nifty50",
    bullish_count: 48,
    bearish_count: 172,
    hub_marker_value: 21.8,
    model_status: "scaffold_stub",
    disclaimer: "Predictions are informational, not financial advice.",
    indices: [
      {
        symbol: "NIFTY 50",
        value: 24386.45,
        change_pct: -0.64,
        sparkline: [24540, 24510, 24495, 24460, 24485, 24420, 24405, 24386],
      },
      {
        symbol: "SENSEX",
        value: 80142.1,
        change_pct: -0.52,
        sparkline: [80520, 80480, 80410, 80390, 80310, 80260, 80190, 80142],
      },
    ],
    tiles: [
      makeTile("TCS", "Tata Consultancy", "bullish", 4182.5, 2.84, "4.2M", 18, 0.91, "STRONG MOMENTUM", 24.5),
      makeTile("INFY", "Infosys Ltd", "bullish", 1894.2, 2.16, "7.8M", 14, 0.84, "ACCUMULATION", 28.0),
      makeTile("TRENT", "Trent Ltd", "bullish", 6945.0, 3.42, "1.9M", 12, 0.94, "BREAKOUT BIAS", 39.2),
      makeTile("HCLTECH", "HCL Technologies", "bullish", 1762.8, 1.75, "3.1M", 9, 0.78, "BULLISH FLOW", 27.1),
      makeTile("BHARTIARTL", "Bharti Airtel", "bullish", 1648.3, 1.48, "5.4M", 11, 0.76, "TREND SUPPORT", 31.4),
      makeTile("SUNPHARMA", "Sun Pharma", "bullish", 1812.6, 1.12, "2.7M", 7, 0.69, "DEFENSIVE BUY", 22.8),
      makeTile("HDFCBANK", "HDFC Bank", "bearish", 1684.4, -1.94, "16.4M", 29, 0.87, "DISTRIBUTION", 58.6),
      makeTile("RELIANCE", "Reliance Ind", "bearish", 1294.7, -2.18, "12.9M", 34, 0.9, "SELL PRESSURE", 62.3),
      makeTile("ICICIBANK", "ICICI Bank", "bearish", 1248.1, -1.46, "11.1M", 22, 0.74, "WEAK BREADTH", 54.0),
      makeTile("TATAMOTORS", "Tata Motors", "bearish", 814.3, -3.25, "19.8M", 41, 0.95, "ANOMALY SPIKE", 78.4, true),
      makeTile("ADANIENT", "Adani Enterprises", "bearish", 2490.5, -2.88, "6.3M", 26, 0.89, "HIGH VOLATILITY", 81.2, true),
      makeTile("SBIN", "State Bank India", "bearish", 792.6, -1.62, "14.2M", 19, 0.72, "RESISTANCE REJECT", 56.1),
    ],
  },
  nifty500: {
    universe: "nifty500",
    bullish_count: 134,
    bearish_count: 366,
    hub_marker_value: 26.8,
    model_status: "scaffold_stub",
    disclaimer: "Predictions are informational, not financial advice.",
    indices: [
      {
        symbol: "NIFTY 500",
        value: 22614.8,
        change_pct: -0.81,
        sparkline: [22810, 22780, 22740, 22710, 22690, 22650, 22630, 22615],
      },
      {
        symbol: "NIFTY MID",
        value: 56420.15,
        change_pct: -0.43,
        sparkline: [56680, 56620, 56590, 56510, 56540, 56490, 56450, 56420],
      },
    ],
    tiles: [
      makeTile("DIXON", "Dixon Tech", "bullish", 15820.0, 4.18, "1.4M", 21, 0.95, "STRONG BREAKOUT", 42.0),
      makeTile("PERSISTENT", "Persistent Sys", "bullish", 5910.4, 3.05, "1.8M", 16, 0.88, "BULLISH FLOW", 34.2),
      makeTile("KPITTECH", "KPIT Tech", "bullish", 1482.0, 2.41, "2.9M", 13, 0.82, "ACCUMULATION", 36.5),
      makeTile("COFORGE", "Coforge Ltd", "bullish", 8412.6, 1.92, "1.1M", 10, 0.76, "TREND SUPPORT", 31.8),
      makeTile("BSE", "BSE Limited", "bullish", 4680.2, 2.68, "3.6M", 15, 0.86, "MOMENTUM", 46.1),
      makeTile("SUZLON", "Suzlon Energy", "bearish", 61.4, -3.76, "68.5M", 44, 0.93, "ANOMALY SPIKE", 84.0, true),
      makeTile("YESBANK", "Yes Bank", "bearish", 19.8, -2.94, "94.1M", 38, 0.85, "HEAVY SUPPLY", 79.5),
      makeTile("IDEA", "Vodafone Idea", "bearish", 7.9, -4.12, "210M", 52, 0.96, "RISK ALERT", 89.2, true),
      makeTile("PAYTM", "One97 Comm", "bearish", 864.5, -2.35, "8.2M", 27, 0.81, "DISTRIBUTION", 71.0),
      makeTile("ZOMATO", "Zomato Ltd", "bearish", 242.7, -1.84, "34.7M", 24, 0.73, "PROFIT BOOKING", 61.4),
    ],
  },
  crypto: {
    universe: "crypto",
    bullish_count: 64,
    bearish_count: 36,
    hub_marker_value: 64.0,
    model_status: "scaffold_stub",
    disclaimer: "Predictions are informational, not financial advice.",
    indices: [
      {
        symbol: "BTC / USD",
        value: 98420.5,
        change_pct: 2.34,
        sparkline: [95900, 96240, 96800, 96550, 97120, 97680, 98040, 98420],
      },
      {
        symbol: "ETH / USD",
        value: 3684.2,
        change_pct: 1.78,
        sparkline: [3590, 3605, 3620, 3612, 3640, 3655, 3670, 3684],
      },
    ],
    tiles: [
      makeTile("BTC", "Bitcoin", "bullish", 98420.5, 2.34, "$42.8B", 31, 0.92, "SPOT INFLOW", 48.5),
      makeTile("SOL", "Solana", "bullish", 228.4, 4.86, "$8.9B", 28, 0.95, "HIGH VELOCITY", 59.2),
      makeTile("ETH", "Ethereum", "bullish", 3684.2, 1.78, "$21.4B", 22, 0.83, "ACCUMULATION", 46.8),
      makeTile("AVAX", "Avalanche", "bullish", 46.8, 3.12, "$1.7B", 15, 0.81, "BREAKOUT BIAS", 57.0),
      makeTile("LINK", "Chainlink", "bullish", 24.9, 2.95, "$1.4B", 14, 0.79, "ORACLE DEMAND", 52.3),
      makeTile("DOGE", "Dogecoin", "bearish", 0.39, -2.41, "$3.8B", 19, 0.77, "LEVERAGE FLUSH", 74.6, true),
      makeTile("XRP", "Ripple", "bearish", 2.28, -1.65, "$5.2B", 16, 0.71, "MEAN REVERT", 63.4),
      makeTile("ADA", "Cardano", "bearish", 1.04, -2.08, "$1.9B", 13, 0.68, "WEAK BID", 60.2),
      makeTile("SHIB", "Shiba Inu", "bearish", 0.000027, -3.45, "$1.1B", 23, 0.86, "ANOMALY SPIKE", 82.9, true),
    ],
  },
};
