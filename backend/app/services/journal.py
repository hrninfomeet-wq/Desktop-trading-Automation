from __future__ import annotations

from app.models import Recommendation, Trade


def trade_to_dict(trade: Trade) -> dict:
    return {
        "id": trade.id,
        "recommendation_id": trade.recommendation_id,
        "strategy_id": trade.strategy_id,
        "mode": trade.mode,
        "instrument": trade.instrument,
        "option_symbol": trade.option_symbol,
        "side": trade.side,
        "entry_price": trade.entry_price,
        "exit_price": trade.exit_price,
        "quantity": trade.quantity,
        "pnl": trade.pnl,
        "result": trade.result,
        "entry_reason": trade.entry_reason,
        "exit_reason": trade.exit_reason,
        "mistake_tags": trade.mistake_tags,
        "created_at": trade.created_at.isoformat(),
    }


def journal_summary(session) -> dict:
    trades = session.query(Trade).all()
    recommendations = session.query(Recommendation).all()
    total_pnl = round(sum(item.pnl for item in trades), 2)
    wins = len([item for item in trades if item.pnl > 0])
    return {
        "trades": len(trades),
        "recommendations": len(recommendations),
        "total_pnl": total_pnl,
        "win_rate": round((wins / len(trades)) * 100, 1) if trades else 0,
    }
