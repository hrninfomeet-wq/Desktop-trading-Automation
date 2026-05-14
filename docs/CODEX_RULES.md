# Codex Development Rules

1. Never hardcode API keys, passwords, TOTP secrets, broker tokens, or private credentials.
2. Use `.env` files for secrets and keep `.env.example` safe.
3. Default mode must be mock or paper.
4. Live execution must stay disabled unless a future task explicitly enables it with confirmation gating.
5. Every order path must pass through the risk engine.
6. The kill switch must block all new paper/live-intended orders.
7. The kill switch must close open paper positions in MVP.
8. Every recommendation, paper order, trade, and risk event must be logged.
9. Prefer small modules and clear service boundaries.
10. Write tests for strategy, risk, paper order, and broker boundary logic.
11. Do not build UI actions that bypass backend safety.
12. If unsure, implement mock mode first.
