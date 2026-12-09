import type { Layers, SymbolCode } from "../lib/types";
import { TIMEFRAMES } from "../lib/types";
import { readStorage } from "../lib/api";
export interface Preferences {
  strategy: "legacy" | "retest-v2";
  symbol: SymbolCode;
  timeframe: string;
  theme: "dark" | "light";
  split: boolean;
  panel: boolean;
  capital: number;
  riskPercent: number;
  minScore: number;
  layers: Layers;
}
const defaults: Preferences = {
  strategy: "legacy",
  symbol: "BTCUSDT",
  timeframe: "15m",
  theme: "dark",
  split: false,
  panel: true,
  capital: 10000,
  riskPercent: 0.5,
  minScore: 50,
  layers: { ranges: true, events: true, swings: false, plans: true },
};

export type SetPreference = <K extends keyof Preferences>(
  key: K,
  value: Preferences[K],
) => void;
export function loadPreferences(): Preferences {
  const raw =
    readStorage<Partial<Preferences> | null>("wyckoff:preferences", null) ?? {};
  const result = { ...defaults, panel: window.innerWidth >= 700 };
  if (raw.strategy === "legacy" || raw.strategy === "retest-v2")
    result.strategy = raw.strategy;
  if (raw.symbol === "BTCUSDT" || raw.symbol === "XAUUSD")
    result.symbol = raw.symbol;
  if (typeof raw.timeframe === "string" && TIMEFRAMES.includes(raw.timeframe))
    result.timeframe = raw.timeframe;
  if (raw.theme === "dark" || raw.theme === "light") result.theme = raw.theme;
  for (const key of ["split", "panel"] as const)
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
  result.layers = { ...defaults.layers };
  for (const key of Object.keys(result.layers) as (keyof Layers)[])
    if (typeof raw.layers?.[key] === "boolean")
      result.layers[key] = raw.layers[key];
  return result;
}
