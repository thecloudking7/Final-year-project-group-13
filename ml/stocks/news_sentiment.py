"""Optional FinBERT (ProsusAI/finbert) news headline fetching and sentiment scoring.

Designed to degrade gracefully: if yfinance, RSS network access, transformers,
or HuggingFace model downloads fail, the module falls back automatically to
deterministic sample headlines and a lightweight financial lexicon scorer so
the stocks prediction pipeline continues operating normally.

Disclaimer: Predictions are informational, not financial advice.
"""

from __future__ import annotations

from functools import lru_cache
import re
from typing import Any, Dict, List, Optional, Tuple
import urllib.request
import xml.etree.ElementTree as ET

import torch

FINBERT_MODEL_ID = "ProsusAI/finbert"

_POSITIVE_WORDS = {
    "beat", "beats", "growth", "surge", "surges", "rally", "strong", "gain",
    "gains", "upgrade", "profit", "profits", "expansion", "bullish", "record",
    "outperform", "buy", "momentum", "dividend", "deal", "partnership", "win",
}
_NEGATIVE_WORDS = {
    "miss", "misses", "drop", "drops", "fall", "falls", "decline", "slump",
    "downgrade", "loss", "losses", "bearish", "risk", "lawsuit", "probe",
    "weak", "warning", "cut", "cuts", "sell", "volatility", "debt", "delay",
}

_FALLBACK_HEADLINES: Dict[str, List[str]] = {
    "RELIANCE.NS": [
        "Reliance Industries reports steady retail margin expansion and resilient telecom ARPU growth",
        "Brokerages highlight capex discipline across Reliance energy and digital segments",
        "Crude refining volatility keeps near-term petrochemical margins in focus for Reliance",
        "Reliance Jio subscriber momentum continues to support consolidated EBITDA outlook",
    ],
    "TCS.NS": [
        "TCS secures multi-year cloud modernization deal with European banking client",
        "IT services deal pipeline stays healthy while discretionary tech spend recovers gradually",
        "TCS maintains strong operating margin and dividend payout consistency",
        "Analysts monitor North America banking demand for near-term revenue acceleration",
    ],
    "INFY.NS": [
        "Infosys raises enterprise AI platform adoption across financial services accounts",
        "Infosys reports stable large-deal total contract value amid cautious macro backdrop",
        "Margin tailwinds from utilization offset seasonal furlough softness at Infosys",
        "Brokerages maintain constructive medium-term growth view on Infosys digital services",
    ],
}


def fetch_recent_headlines(symbol: str, max_items: int = 6) -> Tuple[List[str], str]:
    """Fetch recent financial headlines via yfinance, RSS, or offline fallback."""
    ticker = symbol.upper().strip()

    # 1. Try yfinance Ticker.news
    try:
        import yfinance as yf  # type: ignore

        news_items = yf.Ticker(ticker).news or []
        titles: List[str] = []
        for item in news_items:
            title = item.get("title") or item.get("content", {}).get("title")
            if title and isinstance(title, str):
                titles.append(title.strip())
            if len(titles) >= max_items:
                break
        if titles:
            return titles, "yfinance"
    except Exception:
        pass

    # 2. Try Google News RSS XML (3s timeout)
    try:
        query = ticker.replace(".NS", " NSE stock")
        rss_url = (
            "https://news.google.com/rss/search"
            f"?q={urllib.request.quote(query)}&hl=en-IN&gl=IN&ceid=IN:en"
        )
        req = urllib.request.Request(rss_url, headers={"User-Agent": "FinSightAI/1.0"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        titles = [
            node.text.strip()
            for node in root.findall(".//item/title")
            if node.text and node.text.strip()
        ][:max_items]
        if titles:
            return titles, "rss"
    except Exception:
        pass

    # 3. Deterministic offline fallback
    if ticker in _FALLBACK_HEADLINES:
        return _FALLBACK_HEADLINES[ticker][:max_items], "synthetic_fallback"

    generic = [
        f"{ticker} posts steady quarterly revenue growth amid resilient institutional demand",
        f"Analysts weigh valuation and margin momentum ahead of {ticker} earnings",
        f"Sector rotation and macro volatility shape near-term trading for {ticker}",
    ]
    return generic[:max_items], "synthetic_fallback"


@lru_cache(maxsize=1)
def _load_finbert_pipeline() -> Tuple[Any, Any]:
    """Lazily load ProsusAI/finbert tokenizer and classification model."""
    from transformers import AutoModelForSequenceClassification, AutoTokenizer  # type: ignore

    tokenizer = AutoTokenizer.from_pretrained(FINBERT_MODEL_ID)
    model = AutoModelForSequenceClassification.from_pretrained(FINBERT_MODEL_ID)
    model.eval()
    return tokenizer, model


def _score_lexicon(title: str) -> float:
    """Lightweight deterministic fallback scorer in [-1.0, 1.0]."""
    tokens = re.findall(r"[a-z]+", title.lower())
    pos = sum(1 for tok in tokens if tok in _POSITIVE_WORDS)
    neg = sum(1 for tok in tokens if tok in _NEGATIVE_WORDS)
    if pos == 0 and neg == 0:
        return 0.0
    return round(max(-1.0, min(1.0, (pos - neg) / max(pos + neg, 1))), 4)


def _label_from_score(score: float) -> str:
    if score >= 0.15:
        return "bullish"
    if score <= -0.15:
        return "bearish"
    return "neutral"


def score_headlines_finbert(headlines: List[str]) -> Tuple[List[Dict[str, Any]], str]:
    """Score headlines with ProsusAI/finbert, falling back cleanly on error."""
    if not headlines:
        return [], "fallback_lexicon"

    try:
        tokenizer, model = _load_finbert_pipeline()
        id2label = {int(k): str(v).lower() for k, v in model.config.id2label.items()}
        pos_idx = next((idx for idx, lbl in id2label.items() if "pos" in lbl), 0)
        neg_idx = next((idx for idx, lbl in id2label.items() if "neg" in lbl), 1)

        inputs = tokenizer(
            headlines,
            padding=True,
            truncation=True,
            max_length=128,
            return_tensors="pt",
        )
        with torch.no_grad():
            logits = model(**inputs).logits
            probs = torch.softmax(logits, dim=-1).cpu().numpy()

        scored: List[Dict[str, Any]] = []
        for title, row_probs in zip(headlines, probs):
            score = round(float(row_probs[pos_idx] - row_probs[neg_idx]), 4)
            scored.append(
                {
                    "title": title,
                    "score": score,
                    "label": _label_from_score(score),
                }
            )
        return scored, "finbert"
    except Exception:
        scored = []
        for title in headlines:
            score = _score_lexicon(title)
            scored.append(
                {
                    "title": title,
                    "score": score,
                    "label": _label_from_score(score),
                }
            )
        return scored, "fallback_lexicon"


def get_ticker_news_sentiment(
    symbol: str,
    max_items: int = 6,
) -> Dict[str, Any]:
    """Fetch recent headlines for a ticker and return aggregated FinBERT sentiment."""
    headlines, headline_source = fetch_recent_headlines(symbol, max_items=max_items)
    scored, sentiment_source = score_headlines_finbert(headlines)

    avg_score = (
        round(sum(item["score"] for item in scored) / len(scored), 4)
        if scored
        else 0.0
    )
    return {
        "average_score": avg_score,
        "label": _label_from_score(avg_score),
        "headline_count": len(scored),
        "sentiment_source": sentiment_source,
        "headline_source": headline_source,
        "headlines": scored,
    }
