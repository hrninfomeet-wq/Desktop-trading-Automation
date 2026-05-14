from __future__ import annotations

from datetime import datetime, timezone


def calculate_market_sentiment(tickers: list[dict], news_risk: str = "normal") -> dict:
    index_rows = [row for row in tickers if row.get("asset_class") == "index"]
    index_avg = sum(float(row.get("change_pct", 0)) for row in index_rows) / max(1, len(index_rows))
    crude = next((row for row in tickers if row.get("symbol") == "CRUDEOIL"), {"change_pct": 0})
    usd = next((row for row in tickers if row.get("symbol") == "USDINR"), {"change_pct": 0})

    score = 50 + index_avg * 22 - max(0, float(crude["change_pct"])) * 4 - max(0, float(usd["change_pct"])) * 6
    risk_flags = []
    drivers = []

    if index_avg > 0.35:
        drivers.append("Index breadth positive")
    elif index_avg < -0.35:
        drivers.append("Index breadth negative")
    else:
        drivers.append("Index breadth mixed")

    if float(crude["change_pct"]) > 0.8:
        risk_flags.append("Crude oil rising")
    if float(usd["change_pct"]) > 0.35:
        risk_flags.append("USD/INR pressure")
    if news_risk == "high":
        score -= 18
        risk_flags.append("High news risk")

    if news_risk == "high" and index_avg < -0.6:
        label = "risk_off"
    elif score >= 60:
        label = "bullish"
    elif score <= 40:
        label = "bearish"
    elif abs(index_avg) < 0.15:
        label = "neutral"
    else:
        label = "mixed"

    return {
        "label": label,
        "score": round(max(0, min(100, score)), 1),
        "drivers": drivers,
        "risk_flags": risk_flags,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
