from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy.exc import IntegrityError

from app.models import Recommendation, Strategy


def _time_value(timestamp: Any) -> str:
    if isinstance(timestamp, datetime):
        return timestamp.strftime("%H:%M")
    return datetime.fromisoformat(str(timestamp)).strftime("%H:%M")


def _session_value(timestamp: Any) -> str:
    if isinstance(timestamp, datetime):
        return timestamp.date().isoformat()
    return datetime.fromisoformat(str(timestamp)).date().isoformat()


def calculate_opening_range(candles: list[dict], start: str = "09:15", end: str = "09:20") -> dict:
    range_candles = [candle for candle in candles if start <= _time_value(candle["timestamp"]) < end]
    if not range_candles:
        raise ValueError("No candles found inside opening range")
    return {
        "high": max(float(candle["high"]) for candle in range_candles),
        "low": min(float(candle["low"]) for candle in range_candles),
    }


def detect_orb_signal(
    candles: list[dict],
    instrument: str = "NIFTY50",
    opening_start: str = "09:15",
    opening_end: str = "09:20",
    entry_end: str = "11:30",
) -> dict | None:
    opening_range = calculate_opening_range(candles, opening_start, opening_end)
    for candle in candles:
        candle_time = _time_value(candle["timestamp"])
        if not (opening_end <= candle_time <= entry_end):
            continue
        close = float(candle["close"])
        if close > opening_range["high"]:
            return _signal_payload(instrument, candle, "CE", "bullish", "Buy ATM CE", close)
        if close < opening_range["low"]:
            return _signal_payload(instrument, candle, "PE", "bearish", "Buy ATM PE", close)
    return None


def _signal_payload(instrument: str, candle: dict, side: str, direction: str, action: str, entry: float) -> dict:
    risk_points = max(1.0, entry * 0.02)
    target_points = max(2.0, entry * 0.04)
    return {
        "instrument": instrument,
        "option_symbol": f"{instrument}_ATM_{side}",
        "side": side,
        "direction": direction,
        "action": action,
        "entry": round(entry, 2),
        "stop_loss": round(entry - risk_points, 2),
        "target": round(entry + target_points, 2),
        "confidence": 72,
        "reason": f"{instrument} {direction} ORB breakout after opening range.",
        "trading_session": _session_value(candle["timestamp"]),
    }


class ORBStrategyService:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def ensure_default_strategy(self, strategy_id: str = "orb_nifty", instrument: str = "NIFTY50") -> Strategy:
        with self.session_factory() as session:
            strategy = session.get(Strategy, strategy_id)
            if strategy:
                return strategy
            strategy = Strategy(
                id=strategy_id,
                name="MVP Opening Range Breakout",
                instrument=instrument,
                enabled=True,
                config_json=json.dumps(
                    {
                        "opening_range": {"start": "09:15", "end": "09:20"},
                        "entry_window": {"start": "09:20", "end": "11:30"},
                        "mode": "paper",
                    }
                ),
            )
            session.add(strategy)
            session.commit()
            session.refresh(strategy)
            return strategy

    def list_strategies(self) -> list[dict]:
        self.ensure_default_strategy()
        with self.session_factory() as session:
            return [strategy_to_dict(item) for item in session.query(Strategy).order_by(Strategy.id).all()]

    def create_strategy(self, payload: dict) -> dict:
        with self.session_factory() as session:
            strategy = Strategy(
                id=payload["id"],
                name=payload["name"],
                instrument=payload.get("instrument", "NIFTY50"),
                enabled=payload.get("enabled", True),
                config_json=json.dumps(payload.get("config", {})),
            )
            session.add(strategy)
            session.commit()
            session.refresh(strategy)
            return strategy_to_dict(strategy)

    def generate_recommendation(self, strategy_id: str, instrument: str, candles: list[dict]) -> dict:
        self.ensure_default_strategy(strategy_id=strategy_id, instrument=instrument)
        signal = detect_orb_signal(candles, instrument=instrument)
        if signal is None:
            return {"created": False, "recommendation": None, "reason": "No ORB breakout detected"}

        with self.session_factory() as session:
            existing = (
                session.query(Recommendation)
                .filter_by(
                    trading_session=signal["trading_session"],
                    strategy_id=strategy_id,
                    instrument=instrument,
                    side=signal["side"],
                )
                .first()
            )
            if existing:
                return {"created": False, "recommendation": recommendation_to_dict(existing)}

            recommendation = Recommendation(strategy_id=strategy_id, mode="paper", status="pending", **signal)
            session.add(recommendation)
            try:
                session.commit()
            except IntegrityError:
                session.rollback()
                existing = (
                    session.query(Recommendation)
                    .filter_by(
                        trading_session=signal["trading_session"],
                        strategy_id=strategy_id,
                        instrument=instrument,
                        side=signal["side"],
                    )
                    .one()
                )
                return {"created": False, "recommendation": recommendation_to_dict(existing)}
            session.refresh(recommendation)
            return {"created": True, "recommendation": recommendation_to_dict(recommendation)}


def strategy_to_dict(strategy: Strategy) -> dict:
    return {
        "id": strategy.id,
        "name": strategy.name,
        "instrument": strategy.instrument,
        "enabled": strategy.enabled,
        "config": json.loads(strategy.config_json or "{}"),
        "created_at": strategy.created_at.isoformat(),
    }


def recommendation_to_dict(item: Recommendation) -> dict:
    return {
        "id": item.id,
        "strategy_id": item.strategy_id,
        "instrument": item.instrument,
        "option_symbol": item.option_symbol,
        "side": item.side,
        "direction": item.direction,
        "action": item.action,
        "entry": item.entry,
        "stop_loss": item.stop_loss,
        "target": item.target,
        "confidence": item.confidence,
        "reason": item.reason,
        "status": item.status,
        "mode": item.mode,
        "trading_session": item.trading_session,
        "created_at": item.created_at.isoformat(),
    }
