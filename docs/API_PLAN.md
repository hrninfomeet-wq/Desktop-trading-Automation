# API Plan

## Health

- `GET /api/health`

## Market

- `GET /api/market/tickers`
- `GET /api/market/sentiment`
- `GET /api/market/watchlist`
- `GET /api/market/candles?instrument=NIFTY50`
- `GET /api/market/option-chain?instrument=NIFTY50`
- `GET /api/market/status`

## Recommendations And Strategies

- `GET /api/recommendations`
- `POST /api/recommendations`
- `PATCH /api/recommendations/{recommendation_id}`
- `GET /api/strategies`
- `POST /api/strategies`
- `POST /api/strategies/{strategy_id}/generate-recommendation?instrument=NIFTY50`

## Paper Trading And Journal

- `GET /api/paper/positions`
- `POST /api/paper/orders`
- `POST /api/paper/square-off`
- `GET /api/trades`
- `POST /api/trades`
- `GET /api/journal/summary`

## Risk

- `GET /api/risk/status`
- `PUT /api/risk/settings`
- `POST /api/risk/kill-switch/activate`
- `POST /api/risk/kill-switch/deactivate`

## Broker Boundary

- `GET /api/broker/openalgo/status`
- `GET /api/broker/openalgo/positions`
- `GET /api/broker/openalgo/orderbook`
- `GET /api/broker/openalgo/tradebook`
- `GET /api/broker/openalgo/funds`

## AI/Codex Preparation

- `GET /api/ai/market-snapshot`
- `POST /api/ai/analyse-recommendation`
- `POST /api/ai/analyse-trade`
