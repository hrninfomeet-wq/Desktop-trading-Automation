from __future__ import annotations

from datetime import datetime, time, timezone
from math import sin

TICKER_DEFINITIONS = [
    ("NIFTY50", "NIFTY 50", "index", 22650.0),
    ("SENSEX", "SENSEX", "index", 74200.0),
    ("BANKNIFTY", "BANKNIFTY", "index", 48600.0),
    ("CRUDEOIL", "CRUDEOIL", "commodity", 6820.0),
    ("MIDCPNIFTY", "MIDCPNIFTY", "index", 11850.0),
    ("USDINR", "USD/INR", "currency", 83.4),
    ("BTCUSD", "BTC/USD", "crypto", 64200.0),
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_mock_tickers(seed: int = 6) -> list[dict]:
    rows = []
    for index, (symbol, display_name, asset_class, base) in enumerate(TICKER_DEFINITIONS):
        wave = sin(seed + index * 0.9)
        change_pct = round(wave * (0.35 if asset_class in {"currency", "commodity"} else 0.75), 2)
        change = round(base * change_pct / 100, 2)
        rows.append(
            {
                "symbol": symbol,
                "display_name": display_name,
                "asset_class": asset_class,
                "ltp": round(base + change, 2),
                "change": change,
                "change_pct": change_pct,
                "status": "mock",
                "source": "simulator",
                "updated_at": _now_iso(),
            }
        )
    return rows


def _dt(hour: int, minute: int) -> datetime:
    return datetime(2026, 5, 14, hour, minute, tzinfo=timezone.utc)


def build_orb_test_candles(instrument: str, breakout: str = "bullish") -> list[dict]:
    after_close = 101.2 if breakout == "bullish" else 98.8
    after_high = max(101.4, after_close + 0.2)
    after_low = min(98.6, after_close - 0.2)
    return [
        {"timestamp": _dt(9, 15), "open": 100.0, "high": 100.4, "low": 99.7, "close": 100.1, "volume": 10000},
        {"timestamp": _dt(9, 16), "open": 100.1, "high": 100.8, "low": 99.6, "close": 100.3, "volume": 12000},
        {"timestamp": _dt(9, 18), "open": 100.3, "high": 100.5, "low": 99.4, "close": 99.9, "volume": 11000},
        {"timestamp": _dt(9, 21), "open": 99.9, "high": after_high, "low": after_low, "close": after_close, "volume": 18000},
    ]


def get_mock_candles(instrument: str = "NIFTY50") -> list[dict]:
    return build_orb_test_candles(instrument, breakout="bullish")


def get_mock_watchlist() -> list[dict]:
    return [row for row in get_mock_tickers() if row["symbol"] in {"NIFTY50", "SENSEX", "BANKNIFTY"}]


def get_mock_option_chain(instrument: str = "NIFTY50") -> list[dict]:
    base_strike = 22650 if instrument == "NIFTY50" else 74200
    step = 50 if instrument == "NIFTY50" else 100
    rows = []
    for offset in range(-2, 3):
        strike = base_strike + offset * step
        rows.append(
            {
                "underlying": instrument,
                "strike": strike,
                "ce_ltp": round(112 - offset * 8, 2),
                "ce_oi": 120000 + offset * 9000,
                "ce_change_oi": 3200 + offset * 300,
                "pe_ltp": round(105 + offset * 7, 2),
                "pe_oi": 115000 - offset * 8000,
                "pe_change_oi": 2800 - offset * 250,
                "iv": round(14.5 + abs(offset) * 0.8, 2),
                "volume": 45000 + abs(offset) * 5000,
                "atm": offset == 0,
            }
        )
    return rows


def get_market_status() -> dict:
    return {
        "mode": "mock",
        "data_status": "connected",
        "source": "simulator",
        "updated_at": _now_iso(),
        "stale": False,
    }
