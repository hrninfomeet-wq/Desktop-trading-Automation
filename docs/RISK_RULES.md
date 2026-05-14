# Risk Rules

The MVP fails closed for all paper/live-intended order actions.

## Active MVP Rules

- Kill switch blocks new orders.
- Stale market data blocks new orders.
- Max trades per day blocks overtrading.
- Max daily loss blocks new orders after loss limit.
- Max position quantity blocks oversized orders.
- Duplicate recommendation/order guard prevents repeated paper orders.

## Kill Switch Behavior

When activated:

1. Set `kill_switch_active=true`.
2. Block new paper/live-intended orders.
3. Close all open paper positions at their entry price for MVP safety.
4. Create a `kill_switch` risk event.
5. Require manual reset before new paper orders.

## Live Execution Policy

Live execution is disabled in the MVP. Future live trading must add:

- OpenAlgo read-only stability checks.
- Manual confirmation UI.
- Small-size live test mode.
- Audit log for every broker action.
- Emergency cancel/square-off behavior.
