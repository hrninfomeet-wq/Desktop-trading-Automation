from __future__ import annotations

from datetime import datetime

from app.models import PaperOrder, PaperPosition, Recommendation, Trade, utcnow
from app.services.risk import RiskEngine
from app.services.strategy import recommendation_to_dict


class PaperTradingService:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def create_order_from_recommendation(
        self,
        recommendation_id: str,
        quantity: int,
        data_updated_at: datetime,
    ) -> dict:
        risk = RiskEngine(self.session_factory)
        decision = risk.evaluate_order(quantity, recommendation_id, data_updated_at)
        if not decision.approved:
            raise ValueError(decision.reason)

        with self.session_factory() as session:
            recommendation = session.get(Recommendation, recommendation_id)
            if not recommendation:
                raise ValueError("Recommendation not found")
            if recommendation.status not in {"pending", "ignored"}:
                raise ValueError("Recommendation is not available for paper order")

            order = PaperOrder(
                recommendation_id=recommendation.id,
                instrument=recommendation.instrument,
                option_symbol=recommendation.option_symbol,
                side=recommendation.side,
                quantity=quantity,
                entry_price=recommendation.entry,
                status="open",
            )
            session.add(order)
            session.flush()
            position = PaperPosition(
                order_id=order.id,
                recommendation_id=recommendation.id,
                instrument=recommendation.instrument,
                option_symbol=recommendation.option_symbol,
                side=recommendation.side,
                quantity=quantity,
                entry_price=recommendation.entry,
                status="open",
            )
            recommendation.status = "papered"
            session.add(position)
            session.commit()
            session.refresh(order)
            session.refresh(position)
            session.refresh(recommendation)
            return {
                "id": order.id,
                "status": order.status,
                "recommendation": recommendation_to_dict(recommendation),
                "position": position_to_dict(position),
            }

    def list_positions(self) -> list[dict]:
        with self.session_factory() as session:
            return [position_to_dict(item) for item in session.query(PaperPosition).order_by(PaperPosition.opened_at).all()]

    def square_off(self, exit_price: float | None = None, reason: str = "manual") -> dict:
        closed = 0
        with self.session_factory() as session:
            for position in session.query(PaperPosition).filter_by(status="open").all():
                final_exit = exit_price if exit_price is not None else position.entry_price
                pnl = round((final_exit - position.entry_price) * position.quantity, 2)
                position.status = "closed"
                position.exit_price = final_exit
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
                        exit_price=final_exit,
                        quantity=position.quantity,
                        pnl=pnl,
                        result=result,
                        entry_reason="Paper order from recommendation",
                        exit_reason=reason,
                    )
                )
                closed += 1
            session.commit()
        return {"closed_positions": closed, "reason": reason}


def position_to_dict(position: PaperPosition) -> dict:
    return {
        "id": position.id,
        "order_id": position.order_id,
        "recommendation_id": position.recommendation_id,
        "instrument": position.instrument,
        "option_symbol": position.option_symbol,
        "side": position.side,
        "quantity": position.quantity,
        "entry_price": position.entry_price,
        "exit_price": position.exit_price,
        "pnl": position.pnl,
        "status": position.status,
        "opened_at": position.opened_at.isoformat(),
        "closed_at": position.closed_at.isoformat() if position.closed_at else None,
        "exit_reason": position.exit_reason,
    }
