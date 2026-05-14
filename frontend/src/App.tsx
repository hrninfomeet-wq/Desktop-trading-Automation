import { useEffect, useMemo, useState, type ReactNode } from "react";
import { api } from "./api";
import type {
  BrokerStatus,
  Candle,
  OptionChainRow,
  PaperPosition,
  Recommendation,
  RiskStatus,
  Sentiment,
  Ticker,
  Trade
} from "./types";

type DashboardState = {
  tickers: Ticker[];
  sentiment: Sentiment | null;
  candles: Candle[];
  optionChain: OptionChainRow[];
  recommendations: Recommendation[];
  positions: PaperPosition[];
  trades: Trade[];
  risk: RiskStatus | null;
  broker: BrokerStatus | null;
  loading: boolean;
  error: string;
};

const emptyState: DashboardState = {
  tickers: [],
  sentiment: null,
  candles: [],
  optionChain: [],
  recommendations: [],
  positions: [],
  trades: [],
  risk: null,
  broker: null,
  loading: true,
  error: ""
};

const currency = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });

function classForDelta(value: number) {
  if (value > 0) return "text-terminal-green";
  if (value < 0) return "text-terminal-red";
  return "text-terminal-muted";
}

function format(value: number) {
  return currency.format(value);
}

export default function App() {
  const [state, setState] = useState<DashboardState>(emptyState);
  const [instrument, setInstrument] = useState("NIFTY50");
  const [busy, setBusy] = useState("");

  async function refresh(nextInstrument = instrument) {
    try {
      const [tickers, sentiment, candles, optionChain, recommendations, positions, trades, risk, broker] =
        await Promise.all([
          api.tickers(),
          api.sentiment(),
          api.candles(nextInstrument),
          api.optionChain(nextInstrument),
          api.recommendations(),
          api.positions(),
          api.trades(),
          api.risk(),
          api.openAlgoStatus()
        ]);
      setState({ tickers, sentiment, candles, optionChain, recommendations, positions, trades, risk, broker, loading: false, error: "" });
    } catch (error) {
      setState((current) => ({ ...current, loading: false, error: error instanceof Error ? error.message : "Unknown error" }));
    }
  }

  useEffect(() => {
    refresh();
    const timer = window.setInterval(() => refresh(), 15000);
    return () => window.clearInterval(timer);
  }, []);

  async function runAction(label: string, action: () => Promise<unknown>) {
    setBusy(label);
    try {
      await action();
      await refresh();
    } catch (error) {
      setState((current) => ({ ...current, error: error instanceof Error ? error.message : "Action failed" }));
    } finally {
      setBusy("");
    }
  }

  const latestRecommendation = state.recommendations[0];
  const dailyPnl = useMemo(() => state.trades.reduce((sum, trade) => sum + trade.pnl, 0), [state.trades]);

  return (
    <div className="min-h-screen bg-terminal-bg text-terminal-text">
      <header className="border-b border-terminal-line bg-[#101720]">
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div>
            <h1 className="text-lg font-semibold tracking-normal">Local AI Trading Workstation</h1>
            <p className="text-xs text-terminal-muted">Mock/Paper MVP - live broker execution disabled</p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <Badge tone="info">Mode: Paper-ready</Badge>
            <Badge tone={state.broker?.status === "disabled" ? "warning" : "info"}>OpenAlgo: {state.broker?.status || "checking"}</Badge>
            <Badge tone={state.risk?.kill_switch_active ? "danger" : "positive"}>
              Kill switch: {state.risk?.kill_switch_active ? "Active" : "Ready"}
            </Badge>
          </div>
        </div>
        <TickerStrip tickers={state.tickers} />
      </header>

      <main className="grid gap-4 p-4 xl:grid-cols-[340px_minmax(0,1fr)_380px]">
        <section className="grid content-start gap-4">
          <CommandCenter
            sentiment={state.sentiment}
            dailyPnl={dailyPnl}
            openPositions={state.positions.filter((item) => item.status === "open").length}
            recommendations={state.recommendations.length}
            loading={state.loading}
          />
          <RiskPanel
            risk={state.risk}
            busy={busy}
            onActivate={() => runAction("kill", api.activateKillSwitch)}
            onDeactivate={() => runAction("reset", api.deactivateKillSwitch)}
          />
          <StrategyPanel
            instrument={instrument}
            busy={busy}
            onInstrumentChange={(value) => {
              setInstrument(value);
              refresh(value);
            }}
            onGenerate={() => runAction("generate", () => api.generateRecommendation(instrument))}
          />
        </section>

        <section className="grid content-start gap-4">
          <MarketPanel candles={state.candles} sentiment={state.sentiment} error={state.error} />
          <RecommendationBoard
            recommendations={state.recommendations}
            busy={busy}
            onPaper={(id) => runAction("paper", () => api.createPaperOrder(id, instrument === "SENSEX" ? 20 : 75))}
          />
          <OptionChain rows={state.optionChain} />
        </section>

        <section className="grid content-start gap-4">
          <PaperPanel
            positions={state.positions}
            busy={busy}
            latestRecommendation={latestRecommendation}
            onSquareOff={() => runAction("square", api.squareOff)}
          />
          <JournalPanel trades={state.trades} />
          <SafetyNotice broker={state.broker} />
        </section>
      </main>
    </div>
  );
}

function TickerStrip({ tickers }: { tickers: Ticker[] }) {
  return (
    <div className="ticker-strip border-t border-terminal-line bg-[#0b1016] px-4 py-2">
      <div className="flex min-w-max gap-2">
        {tickers.map((ticker) => (
          <div key={ticker.symbol} className="ticker-cell">
            <span className="text-[11px] text-terminal-muted">{ticker.display_name}</span>
            <strong>{format(ticker.ltp)}</strong>
            <span className={classForDelta(ticker.change_pct)}>
              {ticker.change_pct > 0 ? "+" : ""}
              {ticker.change_pct}%
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

function CommandCenter({
  sentiment,
  dailyPnl,
  openPositions,
  recommendations,
  loading
}: {
  sentiment: Sentiment | null;
  dailyPnl: number;
  openPositions: number;
  recommendations: number;
  loading: boolean;
}) {
  return (
    <Panel title="Command Center" tag={loading ? "loading" : "mock live"}>
      <div className="grid grid-cols-2 gap-3">
        <Metric label="Market Sentiment" value={sentiment?.label.replace("_", " ") || "-"} accent="text-terminal-cyan" />
        <Metric label="Sentiment Score" value={sentiment ? `${sentiment.score}/100` : "-"} />
        <Metric label="Today P&L" value={format(dailyPnl)} accent={classForDelta(dailyPnl)} />
        <Metric label="Open Paper Positions" value={String(openPositions)} />
        <Metric label="Recommendations" value={String(recommendations)} />
        <Metric label="Live Execution" value="Disabled" accent="text-terminal-amber" />
      </div>
      <div className="mt-3 space-y-2 text-xs text-terminal-muted">
        {(sentiment?.drivers || []).map((driver) => (
          <div key={driver} className="rounded border border-terminal-line bg-[#111821] px-3 py-2">{driver}</div>
        ))}
        {(sentiment?.risk_flags || []).map((flag) => (
          <div key={flag} className="rounded border border-terminal-red/40 bg-terminal-red/10 px-3 py-2 text-terminal-red">{flag}</div>
        ))}
      </div>
    </Panel>
  );
}

function RiskPanel({
  risk,
  busy,
  onActivate,
  onDeactivate
}: {
  risk: RiskStatus | null;
  busy: string;
  onActivate: () => void;
  onDeactivate: () => void;
}) {
  return (
    <Panel title="Risk And Kill Switch" tag={risk?.kill_switch_active ? "disabled" : "armed"}>
      <div className="grid grid-cols-2 gap-3">
        <Metric label="Max Trades" value={String(risk?.max_trades_per_day ?? "-")} />
        <Metric label="Max Loss" value={risk ? format(risk.max_daily_loss) : "-"} />
        <Metric label="Max Qty" value={String(risk?.max_position_size ?? "-")} />
        <Metric label="Risk Events" value={String(risk?.risk_events ?? 0)} />
      </div>
      <div className="mt-3 grid grid-cols-2 gap-2">
        <button className="danger-button" disabled={busy === "kill"} onClick={onActivate}>Kill Switch</button>
        <button className="secondary-button" disabled={busy === "reset"} onClick={onDeactivate}>Manual Reset</button>
      </div>
    </Panel>
  );
}

function StrategyPanel({
  instrument,
  busy,
  onInstrumentChange,
  onGenerate
}: {
  instrument: string;
  busy: string;
  onInstrumentChange: (value: string) => void;
  onGenerate: () => void;
}) {
  return (
    <Panel title="ORB Strategy" tag="09:15-09:20">
      <label className="text-xs uppercase text-terminal-muted">Underlying</label>
      <select className="mt-1 w-full rounded border border-terminal-line bg-terminal-panel2 px-3 py-2" value={instrument} onChange={(event) => onInstrumentChange(event.target.value)}>
        <option value="NIFTY50">NIFTY50</option>
        <option value="SENSEX">SENSEX</option>
      </select>
      <button className="primary-button mt-3 w-full" disabled={busy === "generate"} onClick={onGenerate}>
        Generate ORB Recommendation
      </button>
      <p className="mt-3 text-xs leading-5 text-terminal-muted">Bullish breakouts create ATM CE recommendations. Bearish breaks create ATM PE recommendations. Orders remain paper-only.</p>
    </Panel>
  );
}

function MarketPanel({ candles, sentiment, error }: { candles: Candle[]; sentiment: Sentiment | null; error: string }) {
  const latest = candles[candles.length - 1];
  return (
    <Panel title="Market Chart Panel" tag={sentiment?.label || "mock"}>
      {error ? <div className="mb-3 rounded border border-terminal-red/40 bg-terminal-red/10 p-3 text-sm text-terminal-red">{error}</div> : null}
      <div className="chart-area">
        {candles.map((candle, index) => {
          const up = candle.close >= candle.open;
          const height = Math.max(18, Math.abs(candle.close - candle.open) * 18);
          return (
            <div key={candle.timestamp} className="flex h-full items-end">
              <div className={up ? "candle-up" : "candle-down"} style={{ height: `${height}px`, opacity: 0.65 + index * 0.08 }} />
            </div>
          );
        })}
      </div>
      <div className="mt-3 grid grid-cols-4 gap-2">
        <Metric label="Open" value={latest ? format(latest.open) : "-"} />
        <Metric label="High" value={latest ? format(latest.high) : "-"} />
        <Metric label="Low" value={latest ? format(latest.low) : "-"} />
        <Metric label="Close" value={latest ? format(latest.close) : "-"} />
      </div>
    </Panel>
  );
}

function RecommendationBoard({
  recommendations,
  busy,
  onPaper
}: {
  recommendations: Recommendation[];
  busy: string;
  onPaper: (id: string) => void;
}) {
  return (
    <Panel title="Recommendation Board" tag={`${recommendations.length} total`}>
      <div className="grid gap-3">
        {recommendations.length === 0 ? <Empty text="No recommendations yet. Generate an ORB signal to begin." /> : null}
        {recommendations.map((item) => (
          <article key={item.id} className="rounded border border-terminal-line bg-[#111821] p-3">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <h3 className="font-semibold">{item.action} - {item.option_symbol}</h3>
                <p className="text-xs text-terminal-muted">{item.reason}</p>
              </div>
              <Badge tone={item.status === "pending" ? "warning" : "positive"}>{item.status}</Badge>
            </div>
            <div className="mt-3 grid grid-cols-4 gap-2">
              <Metric label="Entry" value={format(item.entry)} />
              <Metric label="SL" value={format(item.stop_loss)} />
              <Metric label="Target" value={format(item.target)} />
              <Metric label="Confidence" value={`${item.confidence}%`} />
            </div>
            <button className="secondary-button mt-3" disabled={busy === "paper" || item.status !== "pending"} onClick={() => onPaper(item.id)}>
              Paper Trade
            </button>
          </article>
        ))}
      </div>
    </Panel>
  );
}

function OptionChain({ rows }: { rows: OptionChainRow[] }) {
  return (
    <Panel title="Option Chain" tag="mock">
      <div className="overflow-auto">
        <table className="min-w-full text-right text-xs">
          <thead className="text-terminal-muted">
            <tr>
              <th className="px-2 py-2 text-left">Strike</th>
              <th className="px-2 py-2">CE LTP</th>
              <th className="px-2 py-2">CE OI</th>
              <th className="px-2 py-2">PE LTP</th>
              <th className="px-2 py-2">PE OI</th>
              <th className="px-2 py-2">IV</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.strike} className={row.atm ? "bg-terminal-cyan/10" : ""}>
                <td className="px-2 py-2 text-left">{row.strike}</td>
                <td className="px-2 py-2">{row.ce_ltp}</td>
                <td className="px-2 py-2">{format(row.ce_oi)}</td>
                <td className="px-2 py-2">{row.pe_ltp}</td>
                <td className="px-2 py-2">{format(row.pe_oi)}</td>
                <td className="px-2 py-2">{row.iv}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}

function PaperPanel({
  positions,
  latestRecommendation,
  busy,
  onSquareOff
}: {
  positions: PaperPosition[];
  latestRecommendation?: Recommendation;
  busy: string;
  onSquareOff: () => void;
}) {
  const openPositions = positions.filter((item) => item.status === "open");
  return (
    <Panel title="Paper Trading" tag={`${openPositions.length} open`}>
      {openPositions.length === 0 ? <Empty text="No open paper positions." /> : null}
      <div className="grid gap-2">
        {openPositions.map((position) => (
          <div key={position.id} className="rounded border border-terminal-line bg-[#111821] p-3 text-sm">
            <div className="font-semibold">{position.option_symbol}</div>
            <div className="text-xs text-terminal-muted">Qty {position.quantity} at {format(position.entry_price)}</div>
          </div>
        ))}
      </div>
      <button className="secondary-button mt-3 w-full" disabled={busy === "square" || openPositions.length === 0} onClick={onSquareOff}>
        Square Off Paper Positions
      </button>
      <p className="mt-3 text-xs text-terminal-muted">Latest recommendation: {latestRecommendation?.option_symbol || "none"}</p>
    </Panel>
  );
}

function JournalPanel({ trades }: { trades: Trade[] }) {
  return (
    <Panel title="Trade Journal" tag={`${trades.length} trades`}>
      <div className="grid gap-2">
        {trades.length === 0 ? <Empty text="Closed paper trades will appear here." /> : null}
        {trades.slice(0, 5).map((trade) => (
          <div key={trade.id} className="rounded border border-terminal-line bg-[#111821] p-3 text-sm">
            <div className="flex justify-between gap-2">
              <strong>{trade.option_symbol}</strong>
              <span className={classForDelta(trade.pnl)}>{format(trade.pnl)}</span>
            </div>
            <div className="text-xs text-terminal-muted">{trade.result} - {trade.exit_reason}</div>
          </div>
        ))}
      </div>
    </Panel>
  );
}

function SafetyNotice({ broker }: { broker: BrokerStatus | null }) {
  return (
    <Panel title="Execution Safety" tag="live disabled">
      <p className="text-sm leading-6 text-terminal-muted">{broker?.reason || "OpenAlgo status is loading."}</p>
      <div className="mt-3 rounded border border-terminal-amber/40 bg-terminal-amber/10 p-3 text-sm text-terminal-amber">
        Real Flattrade/OpenAlgo order placement is not implemented in this MVP.
      </div>
    </Panel>
  );
}

function Panel({ title, tag, children }: { title: string; tag: string; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-terminal-line bg-terminal-panel shadow-[0_18px_50px_rgba(0,0,0,0.25)]">
      <div className="flex items-center justify-between gap-3 border-b border-terminal-line bg-[#111821] px-4 py-3">
        <h2 className="text-sm font-semibold tracking-normal">{title}</h2>
        <span className="rounded-full border border-terminal-line px-2 py-1 text-[11px] uppercase text-terminal-muted">{tag}</span>
      </div>
      <div className="p-4">{children}</div>
    </section>
  );
}

function Metric({ label, value, accent = "" }: { label: string; value: string; accent?: string }) {
  return (
    <div className="rounded border border-terminal-line bg-[#101720] p-3">
      <div className="text-[11px] uppercase text-terminal-muted">{label}</div>
      <div className={`mt-1 text-base font-semibold ${accent}`}>{value}</div>
    </div>
  );
}

function Badge({ tone, children }: { tone: "positive" | "warning" | "danger" | "info"; children: ReactNode }) {
  const tones = {
    positive: "border-terminal-green/50 bg-terminal-green/10 text-terminal-green",
    warning: "border-terminal-amber/50 bg-terminal-amber/10 text-terminal-amber",
    danger: "border-terminal-red/50 bg-terminal-red/10 text-terminal-red",
    info: "border-terminal-blue/50 bg-terminal-blue/10 text-terminal-blue"
  };
  return <span className={`rounded-full border px-2 py-1 text-[11px] uppercase ${tones[tone]}`}>{children}</span>;
}

function Empty({ text }: { text: string }) {
  return <div className="rounded border border-dashed border-terminal-line bg-[#101720] p-4 text-sm text-terminal-muted">{text}</div>;
}
