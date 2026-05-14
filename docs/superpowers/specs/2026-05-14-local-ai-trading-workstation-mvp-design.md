# Local AI Trading Workstation MVP Design

Date: 2026-05-14
Status: Approved for planning
Repository: `hrninfomeet-wq/Desktop-trading-Automation`
Local workspace: `C:\Users\haroo\OneDrive\Documents\New project\local-ai-trading-workstation`
Seed reference: `C:\Users\haroo\OneDrive\Documents\New project\index-options-signal-dashboard`

## Purpose

Build a workable local PC trading workstation quickly, starting from the existing `index-options-signal-dashboard` concepts but moving the production app into a cleaner full-stack monorepo. The MVP must provide useful decision support, recommendation logging, paper/sandbox execution flow, and risk controls without enabling real broker order placement.

The product should remain expandable toward the larger long-term vision: AlgoTest-style strategy building, broad backtesting, news sentiment, custom options analytics, multi-broker abstractions, Codex/MCP control tools, and eventually tightly restricted live execution.

## Scope Boundary

The MVP is a local-first command layer, not a full trading terminal clone. It should prove the core loop:

1. Generate or replay market candles.
2. Run one deterministic strategy path.
3. Create a recommendation with reasoning.
4. Optionally convert the recommendation into a paper order.
5. Apply risk and kill-switch checks.
6. Journal recommendations, trades, and risk events.
7. Expose read-only system state to Codex/MCP-style tools later.

Live Flattrade order placement, autonomous execution, full visual charting, broad strategy builder coverage, production-grade backtesting, and multi-broker routing are outside the first MVP.

## Source Assessment

The existing `index-options-signal-dashboard` is useful as a seed because it already has:

- Mock index/option-chain generation for NIFTY and SENSEX.
- Signal scoring, option analytics, and market-bias logic.
- CSV import and primitive backtest/research workspace concepts.
- News-risk connector planning code.
- Broker connector planning notes.
- A desktop-style trading dashboard UI.

It is not the ideal production foundation because it is a lightweight Node/static app with a single large frontend rendering file and no persistent backend. The MVP should reuse its domain ideas and selected logic, but should not simply grow the static app in place.

## Recommended Architecture

Create a new monorepo in `local-ai-trading-workstation`:

- `frontend/`: React + TypeScript + Vite local dashboard.
- `backend/`: FastAPI service with SQLite persistence.
- `docs/`: architecture notes, API plan, risk rules, and implementation plan.
- `seed-reference/` or documentation links only: the old dashboard remains a reference, not the runtime app.

The frontend talks only to the local backend. Broker secrets, OpenAlgo tokens, and future execution permissions never live in frontend code.

The backend owns market simulation, strategy evaluation, paper order lifecycle, risk checks, persistence, and broker adapter boundaries.

## MVP Modules

### Frontend

The frontend should provide a dense but readable desktop dashboard with:

- Command center summary: selected instrument, mode, data status, OpenAlgo status, daily P&L, active recommendations, and kill-switch status.
- Watchlist/market panel for NIFTY and SENSEX.
- Candlestick or lightweight chart panel using mock/replay candles.
- Recommendation bulletin board with status changes: pending, papered, ignored, expired, successful, failed.
- Option-chain panel using mock rows initially.
- Strategy panel for one ORB strategy configuration.
- Trade journal table.
- Risk and safety panel with kill switch and limits.

The first UI can be simpler than the final concept, but every visible trading action must make the current mode obvious. Live execution must appear disabled until explicitly added in a later milestone.

### Backend

The backend should expose local APIs for:

- Health and app status.
- Mock market watchlist, candles, option-chain, and market status.
- Strategy storage and ORB recommendation generation.
- Recommendation create/list/update.
- Paper order creation, paper position lifecycle, and paper square-off.
- Trade journal list/create.
- Risk status, risk settings, kill-switch activation/deactivation.
- OpenAlgo adapter status, positions, order book, trade book, and funds in disabled/read-only mode first.
- AI/Codex snapshot endpoints returning deterministic summaries.

SQLite is the MVP database. DuckDB may be added later for larger historical analytics. PostgreSQL is not needed for a single-user local workstation.

### Strategy Engine

The MVP strategy engine supports one focused ORB path:

- Underlyings: NIFTY and SENSEX.
- Opening range: configurable, default 09:15 to 09:20.
- Entry window: configurable, default 09:20 to 11:30.
- Bullish signal: candle close above opening-range high.
- Bearish signal: candle close below opening-range low.
- Recommendation action: Buy ATM CE for bullish signal, Buy ATM PE for bearish signal.
- Recommendation fields: timestamp, symbol, direction, action, entry, stop loss, target, confidence, reason, strategy id, mode, status.

The engine must be deterministic for test data. It should avoid duplicate recommendations for the same strategy, instrument, side, and trading session.

### Paper Trading

Paper trading should simulate order acceptance and lifecycle without broker calls:

- Create a paper order from a recommendation only after risk approval.
- Simulate entry at current mock/replay LTP.
- Track open paper positions.
- Close on stop loss, target, time exit, opposite signal, manual square-off, or kill-switch square-off.
- Write completed trades to the journal.

### Risk Engine

All order paths, including paper orders, pass through the risk engine. MVP risk rules:

- Kill switch blocks new orders.
- Max trades per day.
- Max daily loss.
- Max position quantity.
- Stale data blocks new paper/live orders.
- Duplicate recommendation/order guard.
- Clear rejection reason for every blocked action.

Kill-switch activation must:

1. Disable new orders.
2. Stop strategy activity.
3. Force-exit paper positions.
4. Log a risk event with timestamp and reason.
5. Require manual reset before new paper orders.

### OpenAlgo Integration

OpenAlgo should be treated as an external local service and future broker bridge, not forked in the MVP.

The MVP creates an adapter boundary with disabled/read-only behavior first:

- `get_status`
- `get_positions`
- `get_orderbook`
- `get_tradebook`
- `get_funds`

Live order methods may exist as interface stubs but must raise a disabled-by-configuration error. No live order placement is implemented in the MVP.

### Codex/MCP Preparation

The MVP should expose backend endpoints that can later be wrapped as MCP tools:

- `GET /api/ai/market-snapshot`
- `POST /api/ai/analyse-recommendation`
- `POST /api/ai/analyse-trade`

For MVP, these return deterministic structured summaries. They do not call an LLM and do not execute orders.

Future Codex/MCP tool levels:

- Level 0: read-only market, risk, positions, journal.
- Level 1: analysis and explanation.
- Level 2: prepare paper/live order tickets.
- Level 3: place paper orders with risk checks.
- Level 4: prepare live orders with dashboard confirmation.
- Level 5: restricted live execution only after long forward testing and explicit user approval.

## Future Backlog

The architecture must keep room for these later features without implementing them now:

- Decision workflow and daily review process.
- Recommendation journal and missed-trade analysis.
- Discipline log and behavioral tags.
- Custom risk policy editor.
- Codex-facing control tools.
- Full AlgoTest-style strategy builder.
- Autonomous paper execution, then restricted live execution.
- Broad historical backtesting and replay.
- News sentiment and event-risk filters.
- Custom options analytics and Greeks/OI dashboards.
- Multi-broker data and execution adapters.
- OpenAlgo MCP bridge and controlled Action Center flow.

## Data Model

MVP entities:

- `MarketSymbol`: normalized instrument metadata.
- `Candle`: timestamped OHLCV data.
- `OptionChainRow`: mock or real option chain row.
- `Strategy`: JSON strategy definition and enabled state.
- `Recommendation`: strategy signal and decision state.
- `PaperOrder`: simulated order request and status.
- `PaperPosition`: open/closed simulated position.
- `Trade`: completed paper/live/backtest trade record.
- `RiskEvent`: kill switch, rejection, stale feed, max loss, manual override.
- `AppSetting`: local configuration values.

## Error Handling

The app should fail closed for trading actions:

- If market data is stale, order creation is rejected.
- If risk settings are missing, conservative defaults apply.
- If OpenAlgo is unavailable, broker read endpoints return disconnected status and live order paths remain disabled.
- If a backend error occurs during paper order creation, no partial position is opened; the user sees a clear error and a backend log entry records the failure.

## Testing Strategy

MVP tests should cover:

- ORB range calculation and breakout detection.
- Duplicate recommendation prevention.
- Recommendation persistence.
- Risk approval and rejection paths.
- Kill switch behavior.
- Paper order creation and journal write.
- API health and representative endpoints.
- Frontend build and smoke render.

Live broker behavior is not tested until a later read-only OpenAlgo milestone.

## Acceptance Criteria

The MVP is accepted when:

- The local project has a clear README and run commands.
- Backend and frontend run locally.
- Frontend displays mock market data, chart/market panel, recommendations, journal, and risk status.
- User can generate an ORB recommendation from mock or replay candles.
- User can paper trade a recommendation through the risk engine.
- Paper trade results are journaled.
- Kill switch blocks new paper orders and logs a risk event.
- OpenAlgo adapter boundary exists but live execution is disabled.
- Automated tests pass for backend strategy/risk/paper logic and frontend build.

## Publishing Plan

Development happens locally first. After the MVP is working and verified, changes can be committed and pushed to `https://github.com/hrninfomeet-wq/Desktop-trading-Automation`, followed by a pull request or direct push depending on the user's preference at that time.
