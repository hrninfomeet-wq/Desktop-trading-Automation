from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone

from app.models import AppSetting, PaperOrder, PaperPosition, RiskEvent, Trade, utcnow


@dataclass
class RiskDecision:
    approved: bool
    reason: str


DEFAULT_RISK_SETTINGS = {
    "kill_switch_active": "false",
    "max_trades_per_day": "3",
    "max_daily_loss": "3000",
    "max_position_size": "75",
    "stale_data_seconds": "60",
}


class RiskEngine:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def get_settings(self) -> dict:
        with self.session_factory() as session:
            settings = dict(DEFAULT_RISK_SETTINGS)
            for row in session.query(AppSetting).all():
                settings[row.key] = row.value
            return {
                "kill_switch_active": settings["kill_switch_active"] == "true",
                "max_trades_per_day": int(settings["max_trades_per_day"]),
                "max_daily_loss": float(settings["max_daily_loss"]),
                "max_position_size": int(settings["max_position_size"]),
                "stale_data_seconds": int(settings["stale_data_seconds"]),
            }

    def update_settings(self, payload: dict) -> dict:
        with self.session_factory() as session:
            for key in DEFAULT_RISK_SETTINGS:
                if key in payload:
                    setting = session.get(AppSetting, key) or AppSetting(key=key, value="")
                    setting.value = str(payload[key]).lower() if isinstance(payload[key], bool) else str(payload[key])
                    session.merge(setting)
            session.commit()
        return self.get_settings()

    def evaluate_order(self, quantity: int, recommendation_id: str, data_updated_at: datetime | None) -> RiskDecision:
        settings = self.get_settings()
        if settings["kill_switch_active"]:
            return RiskDecision(False, "Kill switch is active")
        if data_updated_at is None:
            return RiskDecision(False, "Market data timestamp is missing")
        if data_updated_at.tzinfo is None:
            data_updated_at = data_updated_at.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - data_updated_at).total_seconds()
        if age > settings["stale_data_seconds"]:
            return RiskDecision(False, "Market data is stale")
        if quantity > settings["max_position_size"]:
            return RiskDecision(False, "Quantity exceeds max position size")

        today = datetime.now(timezone.utc).date()
        with self.session_factory() as session:
            if session.query(PaperOrder).filter_by(recommendation_id=recommendation_id).first():
                return RiskDecision(False, "Duplicate order for recommendation")
            orders_today = [
                item for item in session.query(PaperOrder).all() if _as_date(item.created_at) == today
            ]
            if len(orders_today) >= settings["max_trades_per_day"]:
                return RiskDecision(False, "Max trades per day reached")
            daily_pnl = sum(
                item.pnl for item in session.query(Trade).all() if _as_date(item.created_at) == today
            )
            if daily_pnl <= -settings["max_daily_loss"]:
                return RiskDecision(False, "Max daily loss reached")
        return RiskDecision(True, "Approved")

    def activate_kill_switch(self, reason: str) -> dict:
        closed_positions = 0
        with self.session_factory() as session:
            session.merge(AppSetting(key="kill_switch_active", value="true"))
            for position in session.query(PaperPosition).filter_by(status="open").all():
                _close_position(session, position, position.entry_price, "kill_switch")
                closed_positions += 1
            session.add(
                RiskEvent(
                    event_type="kill_switch",
                    reason=reason,
                    metadata_json=json.dumps({"closed_positions": closed_positions}),
                )
            )
            session.commit()
        return {"kill_switch_active": True, "closed_positions": closed_positions, "reason": reason}

    def deactivate_kill_switch(self, reason: str = "manual reset") -> dict:
        with self.session_factory() as session:
            session.merge(AppSetting(key="kill_switch_active", value="false"))
            session.add(RiskEvent(event_type="kill_switch_reset", reason=reason, metadata_json="{}"))
            session.commit()
        return {"kill_switch_active": False, "reason": reason}

    def status(self) -> dict:
        settings = self.get_settings()
        with self.session_factory() as session:
            open_positions = session.query(PaperPosition).filter_by(status="open").count()
            risk_events = session.query(RiskEvent).count()
        return {**settings, "open_positions": open_positions, "risk_events": risk_events}


def _as_date(value: datetime):
    if value.tzinfo is None:
        return value.date()
    return value.astimezone(timezone.utc).date()


def _close_position(session, position: PaperPosition, exit_price: float, reason: str) -> None:
    pnl = round((exit_price - position.entry_price) * position.quantity, 2)
    position.status = "closed"
    position.exit_price = exit_price
    position.pnl = pnl
    position.closed_at = utcnow()
    position.exit_reason = reason
    result = "Win" if pnl > 0 else "Loss" if pnl < 0 else "Breakeven"
    session.add(
        Trade(
            recommendation_id=position.recommendation_id,
            mode="paper",
            instrument=position.instrument,
            option_symbol=position.option_symbol,
            side=position.side,
            entry_price=position.entry_price,
            exit_price=exit_price,
            quantity=position.quantity,
            pnl=pnl,
            result=result,
            entry_reason="Paper order from recommendation",
            exit_reason=reason,
        )
    )
