export type SymbolCode = "BTCUSDT" | "XAUUSD";
export type Strategy = "legacy" | "retest-v2" | "confirmed-retest" | "gold-retest" | "gold-entry" | "gold-breakout" | "candle-pattern";
export const GOLD_ENTRY_TIMEFRAMES: readonly string[] = ["1m", "5m", "15m", "1h", "4h"];
export function isGoldStrategy(strategy?: Strategy) {
  return strategy === "gold-retest" || strategy === "gold-entry" || strategy === "gold-breakout" || strategy === "candle-pattern";
}
export type Bias = "bullish" | "bearish" | "neutral";
export interface Candle {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number | null;
  closed: boolean;
}
export interface WyckoffEvent {
  id: string;
  kind: string;
  direction: Bias;
  time: number;
  confirmed_at: number;
  price: number;
  extreme: number;
  range_low: number;
  range_high: number;
  score: number;
  volume_confirmed?: boolean;
  evidence: string[];
  parent_id: string | null;
  version: string;
}
export interface StructureSignal {
  event_id: string;
  kind: string;
  time: number;
  confirmed_at: number;
  action: "warn" | "exit";
  reason: string;
  confirming_ids: string[];
}
type CandleCount = { n: number; right: number; wrong: number };
/** % sau mô hình: giá đi 1 ATR đúng hướng hay ngược hướng trước. */
export interface CandleStats {
  all: CandleCount;
  context: CandleCount | null;
  base: number;
  period: string;
  horizon: number;
  timeframe: string;
}
export interface Plan {
  strategy?: Strategy;
  /** Mô hình nến: mức đủ bối cảnh. */
  context?: string;
  candle_patterns?: {
    code: string;
    name: string;
    english: string;
    continuation: boolean;
    stats: CandleStats | null;
  }[];
  volume_available?: boolean | null;
  volume_confirmed?: boolean;
  entry_mode?: "next_open" | "stop_trigger";
  planned_entry?: number;
  round_trip_cost_usd_per_oz?: number;
  gate_failures?: string[];
  net_rr?: number;
  id: string;
  event_id: string;
  symbol: SymbolCode;
  source: string;
  timeframe: string;
  setup: string;
  direction: "BUY" | "SHORT";
  entry: number;
  entry_low: number;
  entry_high: number;
  stop: number;
  targets: number[];
  rr: number;
  score: number;
  time: number;
  confirmed_at: number;
  expires_at: number;
  eligible: boolean;
  status: string;
  reason: string;
  evidence: string[];
  version: string;
  recorded_at?: number;
  updated_at?: number;
  manual?: boolean;
  exit_policy?: string;
  reference_outcome?: {
    outcome:
      | "unfilled"
      | "open"
      | "tp"
      | "sl"
      | "cancelled"
      | "ambiguous"
      | "ambiguous_entry"
      | "structure_exit"
      | "time_exit";
    warning_signal?: StructureSignal;
    exit_signal?: StructureSignal;
    r: number;
    entry_time: number | null;
    exit_time: number | null;
    entry_price?: number | null;
    exit_price?: number | null;
  };
}
export interface TradingRange {
  id: string;
  start: number;
  end: number;
  low: number;
  high: number;
  quality: number;
}
export interface Summary {
  bias: Bias;
  phase: string;
  volume_available: boolean;
  atr: number;
  closed_bars: number;
  score: number;
  alternative: string;
  trade_gate?: string;
}
export interface Analysis {
  version: string;
  events: WyckoffEvent[];
  plans: Plan[];
  patterns?: Plan[];
  zones?: {
    low: number;
    high: number;
    kind: "support" | "resistance" | "testing";
    start: number;
    touches: number;
    sources: string[];
  }[];
  ranges: TradingRange[];
  swings: { kind: string; time: number; price: number; confirmed_at: number }[];
  summary: Summary;
}
export interface Snapshot {
  strategy?: Strategy;
  symbol: SymbolCode;
  timeframe: string;
  source: string;
  status: "live" | "stale" | "unavailable" | "delayed" | "historical";
  received_at: number;
  latency_ms: number | null;
  last_bar_age: number | null;
  volume_type: string;
  message: string;
  gap_count: number | null;
  error: string | null;
  transport: string;
  bars: Candle[];
  analysis: Analysis;
  replay: boolean;
}
export interface Context extends Summary {
  timeframe: string;
  source: string;
  status: string;
}
export interface PriceAlert {
  source: string;
  id: string;
  symbol: SymbolCode;
  price: number;
  condition: "above" | "below";
  note: string;
  created: number;
  triggered: number | null;
}
export interface BacktestReport {
  trades: {
    id: string;
    setup: string;
    direction: string;
    entry: number;
    stop: number;
    target: number;
    score: number;
    outcome: string;
    r: number;
    entry_time: number | null;
    exit_time: number | null;
  }[];
  equity: { index: number; r: number }[];
  metrics: {
    trades: number;
    wins: number;
    win_rate: number;
    net_r: number;
    expectancy: number;
    max_drawdown_r: number;
    profit_factor: number | null;
    ambiguous: number;
  };
  assumptions: string[];
  fee_bps: number;
  slippage_bps: number;
  source: string;
  symbol: string;
  timeframe: string;
  bars: number;
  from: number;
  to: number;
  engine: string;
  scope: string;
  holdout: {
    split_time: number;
    training_bars: number;
    test_bars: number;
    training: BacktestReport["metrics"];
    testing: BacktestReport["metrics"];
  } | null;
  walk_forward: {
    from: number;
    to: number;
    training_bars: number;
    test_bars: number;
    selected_score: number;
    sufficient_training: boolean;
    metrics: BacktestReport["metrics"];
  }[];
  sensitivity: { min_score: number; metrics: BacktestReport["metrics"] }[];
  research_note?: string;
}
export interface Layers {
  ranges: boolean;
  events: boolean;
  swings: boolean;
  plans: boolean;
  candles: boolean;
  zones: boolean;
}
export const TIMEFRAMES = ["1m", "5m", "15m", "30m", "1h", "4h", "1d"];
export const SECONDS: Record<string, number> = {
  "1m": 60,
  "5m": 300,
  "15m": 900,
  "30m": 1800,
  "1h": 3600,
  "4h": 14400,
  "1d": 86400,
};
