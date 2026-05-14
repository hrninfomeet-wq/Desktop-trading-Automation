from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.database import create_session_factory, init_db
from app.models import Recommendation, Trade
from app.services.ai import analyse_recommendation, analyse_trade, market_snapshot
from app.services.broker import OpenAlgoAdapter
from app.services.journal import journal_summary, trade_to_dict
from app.services.market import (
    get_market_status,
    get_mock_candles,
    get_mock_option_chain,
    get_mock_tickers,
    get_mock_watchlist,
)
from app.services.paper import PaperTradingService
from app.services.risk import RiskEngine
from app.services.sentiment import calculate_market_sentiment
from app.services.strategy import ORBStrategyService, recommendation_to_dict


class PaperOrderRequest(BaseModel):
    recommendation_id: str
    quantity: int = 20


class SquareOffRequest(BaseModel):
    exit_price: float | None = None
    reason: str = "manual"


class KillSwitchRequest(BaseModel):
    reason: str = "manual"


def create_app(database_url: str = "sqlite:///./workstation.db") -> FastAPI:
    engine, session_factory = create_session_factory(database_url)
    init_db(engine)

    app = FastAPI(title="Local AI Trading Workstation", version="0.1.0")
    app.state.session_factory = session_factory
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/")
    def root() -> dict:
        return {
            "app": "Local AI Trading Workstation API",
            "message": "Backend is running. Open the frontend at http://127.0.0.1:5173 or use the API routes below.",
            "health_url": "/api/health",
            "docs_url": "/docs",
            "tickers_url": "/api/market/tickers",
            "sentiment_url": "/api/market/sentiment",
            "live_execution_enabled": False,
        }

    @app.get("/api/health")
    def health() -> dict:
        return {
            "ok": True,
            "app": "Local AI Trading Workstation",
            "mode": "mock",
            "live_execution_enabled": False,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @app.get("/api/market/tickers")
    def market_tickers() -> list[dict]:
        return get_mock_tickers()

    @app.get("/api/market/sentiment")
    def market_sentiment() -> dict:
        return calculate_market_sentiment(get_mock_tickers(), news_risk="normal")

    @app.get("/api/market/watchlist")
    def market_watchlist() -> list[dict]:
        return get_mock_watchlist()

    @app.get("/api/market/candles")
    def market_candles(instrument: str = "NIFTY50") -> list[dict]:
        return [_serialize_candle(item) for item in get_mock_candles(instrument)]

    @app.get("/api/market/option-chain")
    def option_chain(instrument: str = "NIFTY50") -> list[dict]:
        return get_mock_option_chain(instrument)

    @app.get("/api/market/status")
    def market_status() -> dict:
        return get_market_status()

    @app.get("/api/strategies")
    def list_strategies(request: Request) -> list[dict]:
        return ORBStrategyService(request.app.state.session_factory).list_strategies()

    @app.post("/api/strategies")
    def create_strategy(payload: dict[str, Any], request: Request) -> dict:
        return ORBStrategyService(request.app.state.session_factory).create_strategy(payload)

    @app.post("/api/strategies/{strategy_id}/generate-recommendation")
    def generate_recommendation(strategy_id: str, request: Request, instrument: str = "NIFTY50") -> dict:
        service = ORBStrategyService(request.app.state.session_factory)
        return service.generate_recommendation(strategy_id, instrument, get_mock_candles(instrument))

    @app.get("/api/recommendations")
    def list_recommendations(request: Request) -> list[dict]:
        with request.app.state.session_factory() as session:
            rows = session.query(Recommendation).order_by(Recommendation.created_at.desc()).all()
            return [recommendation_to_dict(item) for item in rows]

    @app.post("/api/recommendations")
    def create_recommendation(payload: dict[str, Any], request: Request) -> dict:
        with request.app.state.session_factory() as session:
            recommendation = Recommendation(**payload)
            session.add(recommendation)
            session.commit()
            session.refresh(recommendation)
            return recommendation_to_dict(recommendation)

    @app.patch("/api/recommendations/{recommendation_id}")
    def update_recommendation(recommendation_id: str, payload: dict[str, Any], request: Request) -> dict:
        with request.app.state.session_factory() as session:
            recommendation = session.get(Recommendation, recommendation_id)
            if not recommendation:
                raise HTTPException(status_code=404, detail="Recommendation not found")
            for field in {"status", "reason", "confidence"} & set(payload):
                setattr(recommendation, field, payload[field])
            session.commit()
            session.refresh(recommendation)
            return recommendation_to_dict(recommendation)

    @app.get("/api/paper/positions")
    def paper_positions(request: Request) -> list[dict]:
        return PaperTradingService(request.app.state.session_factory).list_positions()

    @app.post("/api/paper/orders")
    def create_paper_order(payload: PaperOrderRequest, request: Request) -> dict:
        try:
            return PaperTradingService(request.app.state.session_factory).create_order_from_recommendation(
                payload.recommendation_id,
                payload.quantity,
                datetime.now(timezone.utc),
            )
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

    @app.post("/api/paper/square-off")
    def square_off(payload: SquareOffRequest, request: Request) -> dict:
        return PaperTradingService(request.app.state.session_factory).square_off(payload.exit_price, payload.reason)

    @app.get("/api/trades")
    def list_trades(request: Request) -> list[dict]:
        with request.app.state.session_factory() as session:
            return [trade_to_dict(item) for item in session.query(Trade).order_by(Trade.created_at.desc()).all()]

    @app.post("/api/trades")
    def create_trade(payload: dict[str, Any], request: Request) -> dict:
        with request.app.state.session_factory() as session:
            trade = Trade(**payload)
            session.add(trade)
            session.commit()
            session.refresh(trade)
            return trade_to_dict(trade)

    @app.get("/api/journal/summary")
    def summary(request: Request) -> dict:
        with request.app.state.session_factory() as session:
            return journal_summary(session)

    @app.get("/api/risk/status")
    def risk_status(request: Request) -> dict:
        return RiskEngine(request.app.state.session_factory).status()

    @app.put("/api/risk/settings")
    def update_risk_settings(payload: dict[str, Any], request: Request) -> dict:
        return RiskEngine(request.app.state.session_factory).update_settings(payload)

    @app.post("/api/risk/kill-switch/activate")
    def activate_kill_switch(payload: KillSwitchRequest, request: Request) -> dict:
        return RiskEngine(request.app.state.session_factory).activate_kill_switch(payload.reason)

    @app.post("/api/risk/kill-switch/deactivate")
    def deactivate_kill_switch(payload: KillSwitchRequest, request: Request) -> dict:
        return RiskEngine(request.app.state.session_factory).deactivate_kill_switch(payload.reason)

    @app.get("/api/broker/openalgo/status")
    def openalgo_status() -> dict:
        return OpenAlgoAdapter().status()

    @app.get("/api/broker/openalgo/positions")
    def openalgo_positions() -> dict:
        return OpenAlgoAdapter().empty_book("positions")

    @app.get("/api/broker/openalgo/orderbook")
    def openalgo_orderbook() -> dict:
        return OpenAlgoAdapter().empty_book("orderbook")

    @app.get("/api/broker/openalgo/tradebook")
    def openalgo_tradebook() -> dict:
        return OpenAlgoAdapter().empty_book("tradebook")

    @app.get("/api/broker/openalgo/funds")
    def openalgo_funds() -> dict:
        return {"status": OpenAlgoAdapter().status()["status"], "funds": None, "live_execution_enabled": False}

    @app.get("/api/ai/market-snapshot")
    def ai_market_snapshot() -> dict:
        return market_snapshot(get_mock_tickers())

    @app.post("/api/ai/analyse-recommendation")
    def ai_analyse_recommendation(payload: dict[str, Any]) -> dict:
        return analyse_recommendation(payload)

    @app.post("/api/ai/analyse-trade")
    def ai_analyse_trade(payload: dict[str, Any]) -> dict:
        return analyse_trade(payload)

    return app


def _serialize_candle(candle: dict) -> dict:
    return {**candle, "timestamp": candle["timestamp"].isoformat()}


app = create_app()
