export const INSTRUMENTS = [
  // Kim loại quý
  { code: "XAUUSD", name: "Vàng / USD", source: "Deriv", backendSource: "deriv", category: "Kim loại", icon: "Au", aliases: "gold vang kim loai", kind: "gold", decimals: 2 },
  { code: "XAGUSD", name: "Bạc / USD", source: "Deriv", backendSource: "deriv", category: "Kim loại", icon: "Ag", aliases: "silver bac kim loai", kind: "silver", decimals: 3 },
  { code: "XPTUSD", name: "Bạch kim / USD", source: "Deriv", backendSource: "deriv", category: "Kim loại", icon: "Pt", aliases: "platinum bach kim", kind: "silver", decimals: 2 },
  { code: "XPDUSD", name: "Palladium / USD", source: "Deriv", backendSource: "deriv", category: "Kim loại", icon: "Pd", aliases: "palladium kim loai", kind: "silver", decimals: 2 },
  // Dầu & Năng lượng
  { code: "WTIUSD", name: "Dầu thô WTI / USD", source: "Yahoo", backendSource: "yahoo", category: "Dầu", icon: "OIL", aliases: "oil dau wti crude usoil nang luong", kind: "oil", decimals: 2 },
  { code: "BRENTUSD", name: "Dầu thô Brent / USD", source: "Yahoo", backendSource: "yahoo", category: "Dầu", icon: "BRN", aliases: "oil dau brent ukoil nang luong", kind: "oil", decimals: 2 },
  // Tiền tệ Forex
  { code: "EURUSD", name: "Euro / USD", source: "Deriv", backendSource: "deriv", category: "Forex", icon: "€", aliases: "forex tien te euro eu", kind: "forex", decimals: 5 },
  { code: "GBPUSD", name: "Bảng Anh / USD", source: "Deriv", backendSource: "deriv", category: "Forex", icon: "£", aliases: "forex tien te pound gu", kind: "forex", decimals: 5 },
  { code: "USDJPY", name: "USD / Yên Nhật", source: "Deriv", backendSource: "deriv", category: "Forex", icon: "¥", aliases: "forex tien te yen uj", kind: "forex", decimals: 3 },
  { code: "AUDUSD", name: "Đô Úc / USD", source: "Deriv", backendSource: "deriv", category: "Forex", icon: "A$", aliases: "forex tien te aussie au", kind: "forex", decimals: 5 },
  { code: "USDCAD", name: "USD / Đô Canada", source: "Deriv", backendSource: "deriv", category: "Forex", icon: "C$", aliases: "forex tien te cad ucad", kind: "forex", decimals: 5 },
  { code: "USDCHF", name: "USD / Franc Thụy Sĩ", source: "Deriv", backendSource: "deriv", category: "Forex", icon: "Fr", aliases: "forex tien te swiss uchf", kind: "forex", decimals: 5 },
  { code: "NZDUSD", name: "Đô New Zealand / USD", source: "Deriv", backendSource: "deriv", category: "Forex", icon: "N$", aliases: "forex tien te kiwi nu", kind: "forex", decimals: 5 },
  { code: "EURJPY", name: "Euro / Yên Nhật", source: "Deriv", backendSource: "deriv", category: "Forex", icon: "EJ", aliases: "forex tien te ej", kind: "forex", decimals: 3 },
  { code: "GBPJPY", name: "Bảng Anh / Yên Nhật", source: "Deriv", backendSource: "deriv", category: "Forex", icon: "GJ", aliases: "forex tien te gj", kind: "forex", decimals: 3 },
  { code: "EURGBP", name: "Euro / Bảng Anh", source: "Deriv", backendSource: "deriv", category: "Forex", icon: "EG", aliases: "forex tien te eg", kind: "forex", decimals: 5 },
  // Chỉ số chứng khoán
  { code: "US500", name: "S&P 500 (US500)", source: "Deriv", backendSource: "deriv", category: "Chỉ số", icon: "SP", aliases: "sp500 spx chi so chung khoan index", kind: "index", decimals: 2 },
  { code: "US100", name: "Nasdaq 100 (US100)", source: "Deriv", backendSource: "deriv", category: "Chỉ số", icon: "NQ", aliases: "nasdaq ndx chi so chung khoan index", kind: "index", decimals: 2 },
  // Crypto
  { code: "BTCUSDT", name: "Bitcoin / Tether", source: "Binance", backendSource: "binance", category: "Crypto", icon: "₿", aliases: "btc coin crypto bitcoin", kind: "bitcoin", decimals: 2 },
  { code: "ETHUSDT", name: "Ethereum / Tether", source: "Binance", backendSource: "binance", category: "Crypto", icon: "Ξ", aliases: "eth coin crypto ethereum", kind: "bitcoin", decimals: 2 },
  { code: "SOLUSDT", name: "Solana / Tether", source: "Binance", backendSource: "binance", category: "Crypto", icon: "◎", aliases: "sol coin crypto solana", kind: "bitcoin", decimals: 2 },
] as const;

export type SymbolCode = (typeof INSTRUMENTS)[number]["code"];
export const SYMBOL_CODES = new Set<string>(INSTRUMENTS.map((i) => i.code));
export function getInstrument(symbol?: string) {
  return INSTRUMENTS.find((i) => i.code === symbol) ?? INSTRUMENTS[0];
}
export function isCryptoSymbol(symbol?: string) {
  return getInstrument(symbol).category === "Crypto";
}
export type Strategy = "legacy" | "retest-v2" | "confirmed-retest" | "gold-retest" | "gold-entry" | "gold-breakout" | "candle-pattern";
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
export interface Trendline {
  side: "support" | "resistance";
  start: number;
  start_price: number;
  formed: number;
  end: number;
  end_price: number;
  touches: number;
  broken: boolean;
  active: boolean;
}
export interface Zone {
  low: number;
  high: number;
  kind: "support" | "resistance" | "testing";
  start: number;
  touches: number;
  sources: string[];
  hit?: boolean;
}
export interface EntryFactors {
  kind?: "tl_break" | "ema_pb" | "sr_retest" | "candle_qualified" | "volman_crown";
  trendline?: {
    side: "support" | "resistance";
    start: number;
    start_price: number;
    end: number;
    end_price: number;
    touches: { time: number; price: number }[];
    touch_count: number;
    age: number;
  };
  ema?: {
    period: number;
    value: number;
    points: { time: number; price: number }[];
    pattern: string;
  };
  sr_retest?: {
    low: number;
    high: number;
    touches: number;
    sources: string[];
    break_time: number;
    break_price: number;
    wait_bars: number;
  };
  candle_pattern?: {
    name: string;
    pattern_time: number;
    confirm_time: number;
    wait_bars: number;
    passed: number;
    total: number;
    skipped?: "session" | "confirm" | null;
  };
  volman?: {
    pattern: "BB" | "PS" | "SB" | "PB";
    label: string;
    ema20_value: number;
    target_rr: number;
    entry_gap_atr?: number;
    entry_from_barrier_atr?: number;
    entry_risk_atr?: number;
    spread_r?: number;
    box_start: number;
    box_end: number;
    box_low: number;
    box_high: number;
    full_box_start?: number;
    full_box_end?: number;
    full_box_low?: number;
    full_box_high?: number;
    barrier_start: number;
    barrier: number;
    line_break_price?: number;
    first_break_at?: number;
    first_break_level?: number;
    failure_at?: number;
    second_break_at?: number;
    gap_bars?: number;
    touches: number;
    leg1?: { time: number; price: number } | null;
    leg2?: { time: number; price: number } | null;
  };
  cluster: {
    start: number;
    end: number;
    with_count: number;
    against_count: number;
    patterns: string[];
    events: { time: number; price: number; kind: "with" | "against"; names: string[] }[];
  };
  break_candle: {
    time: number;
    body_atr: number;
    range_atr: number;
    wick_price: number;
  };
  sr: {
    ahead_atr: number;
    ahead_price: number | null;
  };
  d1_vote: number;
}
export interface Plan {
  /** Vùng hỗ trợ/kháng cự đã biết lúc mô hình nến / tín hiệu hình thành. */
  zones?: Zone[];
  /** Hình học 3 trụ cột (phá TL + cụm 5 nến + S/R + D1) để vẽ trực tiếp lên chart. */
  entry_factors?: EntryFactors | null;
  strategy?: Strategy;
  /** Mô hình nến: mức đủ bối cảnh. */
  context?: string;
  checks?: { key: string; label: string; status: "pass" | "fail" | "pending" | "na"; detail: string }[];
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
      | "time_exit"
      | "trail";
    stop_moves?: { time: number; price: number; reason: 'pinbar' | 'reversal' | 'volume' }[];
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
export interface SmcForecast {
  id: string;
  symbol: SymbolCode;
  timeframe: string;
  direction: "BUY" | "SHORT";
  zone_label: string;
  zone_low: number;
  zone_high: number;
  zone_start: number;
  impulse_start: number;
  impulse_end: number;
  fvg: { low: number; high: number; start: number } | null;
  ote: { low: number; high: number };
  entry: number;
  stop: number;
  tp1: number;
  tp2: number;
  rr_tp1: number;
  rr_tp2: number;
  score: number;
  confluence: string[];
  status: "pending" | "in_zone";
  path: { bar_offset: number; price: number }[];
}
export interface Analysis {
  version: string;
  events: WyckoffEvent[];
  plans: Plan[];
  patterns?: Plan[];
  forecasts?: SmcForecast[];
  trendlines?: Trendline[];
  shape?: {
    name: string;
    upper: { start: number; start_price: number; end: number; end_price: number };
    lower: { start: number; start_price: number; end: number; end_price: number };
  } | null;
  zones?: Zone[];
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
  server_time?: number;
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
  trendlines: boolean;
  allCandles: boolean;
  forecasts: boolean;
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
