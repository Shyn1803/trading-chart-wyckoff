import { SYMBOL_CODES, TIMEFRAMES, type Layers, type SymbolCode } from "../lib/types";
import { readStorage } from "../lib/api";
import { isChartBackground, type ChartBackground } from "../chart/theme";
export interface Preferences {
  symbol: SymbolCode;
  timeframe: string;
  theme: "dark" | "light";
  chartBackground: ChartBackground;
  priceCountdown: boolean;
  entryAlerts: boolean;
  soundAlerts: boolean;
  split: boolean;
  panel: boolean;
  capital: number;
  riskPercent: number;
  minScore: number;
  layers: Layers;
  /** Tăng khi đổi bộ lớp mặc định để áp lại một lần. */
  chartStyle: number;
}
const defaults: Preferences = {
  symbol: "XAUUSD",
  timeframe: "15m",
  theme: "dark",
  chartBackground: "default",
  priceCountdown: true,
  entryAlerts: true,
  soundAlerts: true,
  split: false,
  panel: true,
  capital: 1000,
  riskPercent: 1,
  minScore: 50,
  layers: { ranges: false, events: false, swings: false, plans: true, candles: true, zones: true, trendlines: true, allCandles: false, forecasts: true },
  chartStyle: 2,
};

export type SetPreference = <K extends keyof Preferences>(
  key: K,
  value: Preferences[K],
) => void;
export function loadPreferences(): Preferences {
  const raw =
    readStorage<Partial<Preferences> | null>("wyckoff:preferences", null) ?? {};
  const result = { ...defaults, panel: window.innerWidth >= 700 };
  if (typeof raw.symbol === "string" && SYMBOL_CODES.has(raw.symbol))
    result.symbol = raw.symbol as SymbolCode;
  if (typeof raw.timeframe === "string" && TIMEFRAMES.includes(raw.timeframe))
    result.timeframe = raw.timeframe;
  if (raw.theme === "dark" || raw.theme === "light") result.theme = raw.theme;
  if (isChartBackground(raw.chartBackground))
    result.chartBackground = raw.chartBackground;
  for (const key of ["split", "panel", "priceCountdown", "entryAlerts", "soundAlerts"] as const)
    if (typeof raw[key] === "boolean") result[key] = raw[key];
  for (const [key, min, max] of [
    ["capital", 1, 1e9],
    ["riskPercent", 0.1, 5],
    ["minScore", 0, 100],
  ] as const) {
    const value = raw[key];
    if (typeof value === "number" && Number.isFinite(value))
      result[key] = Math.min(max, Math.max(min, value));
  }
  if ("strategy" in raw) {
    result.symbol = "XAUUSD";
    result.timeframe = "15m";
    if (raw.capital === 10000) result.capital = defaults.capital;
  }
  result.layers = { ...defaults.layers };
  // Bản đọc gọn: bỏ lựa chọn lớp cũ một lần, sau đó người dùng chỉnh gì giữ nấy.
  if (raw.chartStyle === defaults.chartStyle)
    for (const key of Object.keys(result.layers) as (keyof Layers)[])
    if (typeof raw.layers?.[key] === "boolean")
      result.layers[key] = raw.layers[key];
  return result;
}
