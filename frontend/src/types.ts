export type Ticker = {
  symbol: string;
  display_name: string;
  asset_class: string;
  ltp: number;
  change: number;
  change_pct: number;
  status: string;
  source: string;
  updated_at: string;
};

export type Sentiment = {
  label: "bullish" | "bearish" | "neutral" | "risk_off" | "mixed";
  score: number;
  drivers: string[];
  risk_flags: string[];
  updated_at: string;
};

export type Recommendation = {
  id: string;
  strategy_id: string;
  instrument: string;
  option_symbol: string;
  side: string;
  direction: string;
  action: string;
  entry: number;
  stop_loss: number;
  target: number;
  confidence: number;
  reason: string;
  status: string;
  mode: string;
  trading_session: string;
  created_at: string;
};

export type OptionChainRow = {
  underlying: string;
  strike: number;
  ce_ltp: number;
  ce_oi: number;
  ce_change_oi: number;
  pe_ltp: number;
  pe_oi: number;
  pe_change_oi: number;
  iv: number;
  volume: number;
  atm: boolean;
};

export type Candle = {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
};

export type PaperPosition = {
  id: string;
  recommendation_id: string;
  instrument: string;
  option_symbol: string;
  side: string;
  quantity: number;
  entry_price: number;
  exit_price: number | null;
  pnl: number;
  status: string;
  exit_reason: string | null;
};

export type Trade = {
  id: string;
  recommendation_id: string | null;
  mode: string;
  instrument: string;
  option_symbol: string;
  side: string;
  entry_price: number;
  exit_price: number;
  quantity: number;
  pnl: number;
  result: string;
  entry_reason: string;
  exit_reason: string;
  created_at: string;
};

export type RiskStatus = {
  kill_switch_active: boolean;
  max_trades_per_day: number;
  max_daily_loss: number;
  max_position_size: number;
  stale_data_seconds: number;
  open_positions: number;
  risk_events: number;
};

export type BrokerStatus = {
  status: string;
  connected: boolean;
  reason: string;
  live_execution_enabled: boolean;
  updated_at: string;
};
