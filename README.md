# Local AI Trading Workstation

Local-first mock/paper trading workstation for Indian index/options research. The MVP includes a FastAPI backend, SQLite persistence, a React dashboard, mock market data, ORB recommendations, paper trading, journal, risk controls, kill switch, and disabled/read-only OpenAlgo adapter boundaries.

Live Flattrade/OpenAlgo order execution is intentionally not implemented in this MVP.

## Project Structure

```text
backend/   FastAPI app, SQLite models, strategy/risk/paper services, tests
frontend/  React + TypeScript + Vite dashboard
docs/      Safety rules, API plan, risk rules, future backlog, design specs
```

## Run Backend

```powershell
cd "C:\Users\haroo\OneDrive\Documents\New project\local-ai-trading-workstation"
python -m pip install -r backend\requirements.txt
python -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Backend health check:

```text
http://127.0.0.1:8000/api/health
```

Opening `http://127.0.0.1:8000/` in Chrome now shows a small API status/help response. The trading dashboard itself is the frontend URL below.

## Run Frontend

Open a second terminal:

```powershell
cd "C:\Users\haroo\OneDrive\Documents\New project\local-ai-trading-workstation\frontend"
npm install
npm run dev
```

Frontend:

```text
http://127.0.0.1:5173
```

## Verify

```powershell
cd "C:\Users\haroo\OneDrive\Documents\New project\local-ai-trading-workstation"
python -m pytest backend\tests -q
cd frontend
npm run build
```

## Current MVP Status

- Mock ticker strip: NIFTY50, SENSEX, BANKNIFTY, CRUDEOIL, MIDCPNIFTY, USD/INR, BTC/USD.
- Market sentiment: deterministic mock score and label.
- Strategy: ORB recommendation engine for NIFTY50/SENSEX.
- Execution: paper trading only.
- Risk: kill switch, stale data guard, max trades, max loss, max quantity, duplicate order guard.
- Broker: OpenAlgo adapter boundary exists, but live execution is disabled.
- AI/Codex: deterministic analysis endpoints only.

## Safety

Do not put real broker credentials in frontend files or Git. Use `.env` locally and keep `.env.example` as the safe template.
