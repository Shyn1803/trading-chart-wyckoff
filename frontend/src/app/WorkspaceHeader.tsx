import {
  ArrowDownRight,
  ArrowUpRight,
  ChevronRight,
  Moon,
  Settings2,
  ShieldCheck,
  Sun,
  Wifi,
  WifiOff,
} from "lucide-react";
import type { Analysis, Candle, Snapshot, SymbolCode } from "../lib/types";
import type { Preferences, SetPreference } from "./preferences";
import { compact, price, sourceLabel } from "../lib/format";
interface Props {
  symbol: SymbolCode;
  timeframe: string;
  theme: Preferences["theme"];
  snapshot: Snapshot | null;
  analysis: Analysis | null;
  last: Candle | undefined;
  change: number;
  liveStatus: boolean;
  replay: boolean;
  setPref: SetPreference;
  setSourceOpen: (b: boolean) => void;
  setSettings: (b: boolean) => void;
}
export function WorkspaceHeader({
  symbol,
  timeframe,
  theme,
  snapshot,
  analysis,
  last,
  change,
  liveStatus,
  replay,
  setPref,
  setSourceOpen,
  setSettings,
}: Props) {
  return (
    <>
      {" "}
      <header className="app-header">
        <a className="brand" href="/" aria-label="Wyckoff Desk">
          <span className="brand-symbol">
            <svg viewBox="0 0 32 32">
              <path d="M4 8l6 17 6-11 6 11 6-17" />
            </svg>
          </span>
          <span>
            wyckoff<span className="brand-light">desk</span>
          </span>
          <span className="brand-beta">ANALYTICS</span>
        </a>
        <nav className="workspace-nav">
          <span className="nav-active">Workspace</span>
          <span className="nav-sub">Gold & Bitcoin</span>
        </nav>
        <div className="header-actions">
          <span className="analysis-only">
            <ShieldCheck size={13} />
            Chỉ phân tích
          </span>
          <button
            className={`connection-button ${liveStatus ? "connected" : ""}`}
            onClick={() => setSourceOpen(true)}
            title="Thông tin nguồn dữ liệu"
          >
            {liveStatus ? <Wifi size={13} /> : <WifiOff size={13} />}
            <span>
              {replay ? "REPLAY" : liveStatus ? "LIVE" : "ĐANG KẾT NỐI"}
            </span>
          </button>
          <button
            className="icon-button"
            aria-label="Đổi giao diện"
            title="Đổi sáng / tối"
            onClick={() =>
              setPref("theme", theme === "dark" ? "light" : "dark")
            }
          >
            {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
          </button>
          <button
            className="icon-button"
            aria-label="Cài đặt phân tích"
            title="Cài đặt phân tích"
            onClick={() => setSettings(true)}
          >
            <Settings2 size={16} />
          </button>
          <span className="avatar">W</span>
        </div>
      </header>
      <div className="market-strip">
        <div className="market-tabs">
          {(["BTCUSDT", "XAUUSD"] as SymbolCode[]).map((code) => (
            <button
              key={code}
              className={`market-tab ${symbol === code ? "active" : ""}`}
              onClick={() => setPref("symbol", code)}
              data-testid={`symbol-${code}`}
            >
              <span
                className={`asset-icon ${code === "BTCUSDT" ? "bitcoin" : "gold"}`}
              >
                {code === "BTCUSDT" ? "₿" : <span>Au</span>}
              </span>
              <span>
                <strong>{code === "BTCUSDT" ? "Bitcoin" : "Gold"}</strong>
                <small>{code === "BTCUSDT" ? "BTC / USDT" : "XAU / USD"}</small>
              </span>
              {symbol === code && <span className="market-active-dot" />}
            </button>
          ))}
        </div>
        <div className="market-price">
          <strong className="mono" data-testid="last-price">
            {price(last?.close)}
          </strong>
          <span className={change >= 0 ? "bullish" : "bearish"}>
            {change >= 0 ? (
              <ArrowUpRight size={13} />
            ) : (
              <ArrowDownRight size={13} />
            )}{" "}
            {change >= 0 ? "+" : ""}
            {change.toFixed(2)}% <small>so nến trước</small>
          </span>
        </div>
        <div className="market-detail">
          <span>KHỐI LƯỢNG</span>
          <b className="mono">
            {compact(last?.volume)}{" "}
            <small>{symbol === "BTCUSDT" ? "BTC" : "không có"}</small>
          </b>
        </div>
        <div className="market-detail">
          <span>ATR · {timeframe.toUpperCase()}</span>
          <b className="mono">{price(analysis?.summary.atr)}</b>
        </div>
        <button className="source-chip" onClick={() => setSourceOpen(true)}>
          <span className={`status-dot ${liveStatus ? "green" : ""}`} />
          {sourceLabel[snapshot?.source ?? ""] ?? "Nguồn giá"}
          <ChevronRight size={12} />
        </button>
      </div>
    </>
  );
}
