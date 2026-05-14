from app.services.market import get_mock_tickers
from app.services.sentiment import calculate_market_sentiment


def test_market_tickers_include_required_terminal_strip_symbols():
    tickers = get_mock_tickers()
    symbols = {ticker["symbol"] for ticker in tickers}

    assert symbols == {
        "NIFTY50",
        "SENSEX",
        "BANKNIFTY",
        "CRUDEOIL",
        "MIDCPNIFTY",
        "USDINR",
        "BTCUSD",
    }


def test_sentiment_turns_bullish_when_core_market_is_broadly_positive():
    tickers = [
        {"symbol": "NIFTY50", "asset_class": "index", "change_pct": 0.72},
        {"symbol": "SENSEX", "asset_class": "index", "change_pct": 0.62},
        {"symbol": "BANKNIFTY", "asset_class": "index", "change_pct": 0.83},
        {"symbol": "MIDCPNIFTY", "asset_class": "index", "change_pct": 0.41},
        {"symbol": "CRUDEOIL", "asset_class": "commodity", "change_pct": -0.12},
        {"symbol": "USDINR", "asset_class": "currency", "change_pct": -0.05},
        {"symbol": "BTCUSD", "asset_class": "crypto", "change_pct": 0.2},
    ]

    sentiment = calculate_market_sentiment(tickers, news_risk="normal")

    assert sentiment["label"] == "bullish"
    assert sentiment["score"] > 60
    assert "Index breadth positive" in sentiment["drivers"]


def test_sentiment_turns_risk_off_on_high_news_risk_and_index_weakness():
    tickers = [
        {"symbol": "NIFTY50", "asset_class": "index", "change_pct": -1.2},
        {"symbol": "SENSEX", "asset_class": "index", "change_pct": -1.0},
        {"symbol": "BANKNIFTY", "asset_class": "index", "change_pct": -1.4},
        {"symbol": "MIDCPNIFTY", "asset_class": "index", "change_pct": -0.9},
        {"symbol": "CRUDEOIL", "asset_class": "commodity", "change_pct": 1.1},
        {"symbol": "USDINR", "asset_class": "currency", "change_pct": 0.6},
        {"symbol": "BTCUSD", "asset_class": "crypto", "change_pct": -2.5},
    ]

    sentiment = calculate_market_sentiment(tickers, news_risk="high")

    assert sentiment["label"] == "risk_off"
    assert sentiment["score"] < 40
    assert "High news risk" in sentiment["risk_flags"]
