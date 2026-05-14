from datetime import datetime, timedelta, timezone

import pytest

from app.database import create_session_factory, init_db
from app.models import Recommendation, RiskEvent, Trade
from app.services.market import build_orb_test_candles
from app.services.paper import PaperTradingService
from app.services.risk import RiskEngine
from app.services.strategy import (
    ORBStrategyService,
    calculate_opening_range,
    detect_orb_signal,
)


@pytest.fixture()
def session_factory(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'test.db'}"
    engine, factory = create_session_factory(database_url)
    init_db(engine)
    return factory


def test_orb_range_uses_candles_inside_opening_window_only():
    candles = build_orb_test_candles("NIFTY50", breakout="bullish")

    opening_range = calculate_opening_range(candles, "09:15", "09:20")

    assert opening_range == {"high": 100.8, "low": 99.4}


def test_detect_orb_bullish_and_bearish_breakouts():
    bullish = detect_orb_signal(build_orb_test_candles("NIFTY50", breakout="bullish"))
    bearish = detect_orb_signal(build_orb_test_candles("SENSEX", breakout="bearish"))

    assert bullish["side"] == "CE"
    assert bullish["direction"] == "bullish"
    assert bullish["action"] == "Buy ATM CE"
    assert bearish["side"] == "PE"
    assert bearish["direction"] == "bearish"
    assert bearish["action"] == "Buy ATM PE"


def test_strategy_service_prevents_duplicate_session_recommendations(session_factory):
    service = ORBStrategyService(session_factory)
    candles = build_orb_test_candles("NIFTY50", breakout="bullish")

    first = service.generate_recommendation("orb_nifty", "NIFTY50", candles)
    second = service.generate_recommendation("orb_nifty", "NIFTY50", candles)

    assert first["created"] is True
    assert second["created"] is False
    assert second["recommendation"]["id"] == first["recommendation"]["id"]


def test_risk_engine_rejects_orders_when_kill_switch_is_active(session_factory):
    risk = RiskEngine(session_factory)
    risk.activate_kill_switch("test emergency")

    decision = risk.evaluate_order(
        quantity=20,
        recommendation_id="rec-1",
        data_updated_at=datetime.now(timezone.utc),
    )

    assert decision.approved is False
    assert decision.reason == "Kill switch is active"


def test_risk_engine_rejects_stale_market_data(session_factory):
    risk = RiskEngine(session_factory)

    decision = risk.evaluate_order(
        quantity=20,
        recommendation_id="rec-1",
        data_updated_at=datetime.now(timezone.utc) - timedelta(minutes=5),
    )

    assert decision.approved is False
    assert decision.reason == "Market data is stale"


def test_paper_order_creation_opens_position_and_kill_switch_closes_it(session_factory):
    with session_factory() as session:
        recommendation = Recommendation(
            id="rec-paper",
            strategy_id="orb_nifty",
            instrument="NIFTY50",
            option_symbol="NIFTY50_ATM_CE",
            side="CE",
            direction="bullish",
            action="Buy ATM CE",
            entry=101.2,
            stop_loss=99.2,
            target=105.2,
            confidence=72,
            reason="Test ORB breakout",
            status="pending",
            mode="paper",
            trading_session="2026-05-14",
        )
        session.add(recommendation)
        session.commit()

    paper = PaperTradingService(session_factory)
    created = paper.create_order_from_recommendation(
        recommendation_id="rec-paper",
        quantity=20,
        data_updated_at=datetime.now(timezone.utc),
    )

    assert created["status"] == "open"
    assert created["position"]["status"] == "open"

    risk = RiskEngine(session_factory)
    closed = risk.activate_kill_switch("manual test")

    assert closed["closed_positions"] == 1
    with session_factory() as session:
        assert session.query(Trade).count() == 1
        assert session.query(RiskEvent).filter_by(event_type="kill_switch").count() == 1
