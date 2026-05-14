from fastapi.testclient import TestClient

from app.main import create_app


def test_backend_root_explains_available_browser_routes(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path / 'root.db'}")
    client = TestClient(app)

    root = client.get("/")

    assert root.status_code == 200
    assert root.json()["app"] == "Local AI Trading Workstation API"
    assert root.json()["health_url"] == "/api/health"
    assert root.json()["docs_url"] == "/docs"
    assert root.json()["live_execution_enabled"] is False


def test_api_health_market_and_openalgo_disabled_status(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path / 'api.db'}")
    client = TestClient(app)

    health = client.get("/api/health")
    tickers = client.get("/api/market/tickers")
    sentiment = client.get("/api/market/sentiment")
    openalgo = client.get("/api/broker/openalgo/status")

    assert health.status_code == 200
    assert health.json()["ok"] is True
    assert tickers.status_code == 200
    assert len(tickers.json()) == 7
    assert sentiment.status_code == 200
    assert sentiment.json()["label"] in {"bullish", "bearish", "neutral", "risk_off", "mixed"}
    assert openalgo.status_code == 200
    assert openalgo.json()["status"] == "disabled"


def test_generate_recommendation_then_create_paper_order_and_square_off(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path / 'flow.db'}")
    client = TestClient(app)

    generated = client.post("/api/strategies/orb_nifty/generate-recommendation?instrument=NIFTY50")
    assert generated.status_code == 200
    recommendation = generated.json()["recommendation"]
    assert recommendation["status"] == "pending"

    order = client.post(
        "/api/paper/orders",
        json={"recommendation_id": recommendation["id"], "quantity": 20},
    )
    assert order.status_code == 200
    assert order.json()["status"] == "open"

    square_off = client.post("/api/paper/square-off", json={"exit_price": 104.0, "reason": "manual"})
    assert square_off.status_code == 200
    assert square_off.json()["closed_positions"] == 1

    trades = client.get("/api/trades")
    assert trades.status_code == 200
    assert len(trades.json()) == 1


def test_kill_switch_blocks_new_paper_orders(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path / 'risk.db'}")
    client = TestClient(app)

    generated = client.post("/api/strategies/orb_nifty/generate-recommendation?instrument=NIFTY50")
    recommendation = generated.json()["recommendation"]
    kill = client.post("/api/risk/kill-switch/activate", json={"reason": "operator test"})
    order = client.post(
        "/api/paper/orders",
        json={"recommendation_id": recommendation["id"], "quantity": 20},
    )

    assert kill.status_code == 200
    assert order.status_code == 400
    assert order.json()["detail"] == "Kill switch is active"
