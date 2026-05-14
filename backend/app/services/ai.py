from __future__ import annotations

from app.services.sentiment import calculate_market_sentiment


def market_snapshot(tickers: list[dict]) -> dict:
    sentiment = calculate_market_sentiment(tickers)
    return {
        "summary": f"Mock market state is {sentiment['label']} with score {sentiment['score']}.",
        "sentiment": sentiment,
        "allowed_actions": ["read_only_analysis", "paper_order_preparation"],
        "live_execution_enabled": False,
    }


def analyse_recommendation(payload: dict) -> dict:
    return {
        "analysis": "Recommendation review is deterministic in MVP. Confirm risk limits before paper trading.",
        "recommendation_id": payload.get("recommendation_id"),
        "live_execution_enabled": False,
    }


def analyse_trade(payload: dict) -> dict:
    return {
        "analysis": "Trade review placeholder: compare entry reason, exit reason, and final P&L.",
        "trade_id": payload.get("trade_id"),
        "live_execution_enabled": False,
    }
