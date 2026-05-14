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

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "content-type": "application/json", ...(options?.headers || {}) },
    ...options
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<{ ok: boolean; mode: string; live_execution_enabled: boolean }>("/api/health"),
  tickers: () => request<Ticker[]>("/api/market/tickers"),
  sentiment: () => request<Sentiment>("/api/market/sentiment"),
  candles: (instrument = "NIFTY50") => request<Candle[]>(`/api/market/candles?instrument=${instrument}`),
  optionChain: (instrument = "NIFTY50") => request<OptionChainRow[]>(`/api/market/option-chain?instrument=${instrument}`),
  recommendations: () => request<Recommendation[]>("/api/recommendations"),
  generateRecommendation: (instrument = "NIFTY50") =>
    request<{ created: boolean; recommendation: Recommendation }>("/api/strategies/orb_nifty/generate-recommendation?instrument=" + instrument, {
      method: "POST"
    }),
  createPaperOrder: (recommendation_id: string, quantity = 20) =>
    request<{ id: string; status: string; position: PaperPosition }>("/api/paper/orders", {
      method: "POST",
      body: JSON.stringify({ recommendation_id, quantity })
    }),
  positions: () => request<PaperPosition[]>("/api/paper/positions"),
  squareOff: () =>
    request<{ closed_positions: number }>("/api/paper/square-off", {
      method: "POST",
      body: JSON.stringify({ reason: "manual dashboard square-off" })
    }),
  trades: () => request<Trade[]>("/api/trades"),
  risk: () => request<RiskStatus>("/api/risk/status"),
  activateKillSwitch: () =>
    request<{ kill_switch_active: boolean; closed_positions: number }>("/api/risk/kill-switch/activate", {
      method: "POST",
      body: JSON.stringify({ reason: "dashboard kill switch" })
    }),
  deactivateKillSwitch: () =>
    request<{ kill_switch_active: boolean }>("/api/risk/kill-switch/deactivate", {
      method: "POST",
      body: JSON.stringify({ reason: "dashboard manual reset" })
    }),
  openAlgoStatus: () => request<BrokerStatus>("/api/broker/openalgo/status")
};
