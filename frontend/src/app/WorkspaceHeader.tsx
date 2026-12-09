import {
  ArrowDownRight,
  ArrowUpRight,
  ChevronRight,
  Moon,
  Settings2,
  Sun,
  Wifi,
  WifiOff,
} from "lucide-react";
import type { Candle, Snapshot, SymbolCode } from "../lib/types";
import type { ReactNode } from "react";
import type { Preferences, SetPreference } from "./preferences";
import { price, sourceLabel } from "../lib/format";
import { SymbolPicker } from "./SymbolPicker";
interface Props {
  symbol: SymbolCode;
  theme: Preferences["theme"];
  snapshot: Snapshot | null;
  last: Candle | undefined;
  change: number;
  liveStatus: boolean;
  replay: boolean;
  setPref: SetPreference;
  setSourceOpen: (b: boolean) => void;
  setSettings: (b: boolean) => void;
  children: ReactNode;
}
export function WorkspaceHeader({
  symbol,
  theme,
  snapshot,
  last,
  change,
  liveStatus,
  replay,
  setPref,
  setSourceOpen,
  setSettings,
  children,
}: Props) {
  return (
    <header className="app-header workspace-header">
      <a className="brand" href="/" aria-label="Wyckoff Desk">
        <span className="brand-symbol">
          <svg viewBox="0 0 32 32">
            <path d="M4 8l6 17 6-11 6 11 6-17" />
          </svg>
        </span>
        <span className="brand-name">
          wyckoff<span className="brand-light">desk</span>
        </span>
      </a>
      <div className="workspace-quote">
        <SymbolPicker
          symbol={symbol}
          disabled={replay}
          onSelect={(code) => setPref("symbol", code)}
        />
        <div className="market-price">
          <strong className="mono" data-testid="last-price">
            {price(last?.close)}
          </strong>
          {last && (
            <span
              className={change >= 0 ? "bullish" : "bearish"}
              title="Thay đổi so với nến trước"
            >
              {change >= 0 ? (
                <ArrowUpRight size={13} />
              ) : (
                <ArrowDownRight size={13} />
              )}
              {change >= 0 ? "+" : ""}
              {change.toFixed(2)}%
            </span>
          )}
        </div>
      </div>
      {children}
      <div className="header-actions">
        <button
          className={`connection-button source-chip ${liveStatus ? "connected" : ""}`}
          onClick={() => setSourceOpen(true)}
          title="Thông tin nguồn dữ liệu"
          aria-label="Thông tin nguồn dữ liệu"
        >
          {liveStatus ? <Wifi size={13} /> : <WifiOff size={13} />}
          <span className="quote-source">
            {sourceLabel[snapshot?.source ?? ""] ?? "Nguồn giá"}
          </span>
          <span className="quote-status">
            {replay
              ? "Replay"
              : liveStatus
                ? "LIVE"
                : snapshot?.status === "delayed"
                  ? "Trễ"
                  : snapshot?.status === "stale" ||
                      snapshot?.status === "historical"
                    ? "Dữ liệu lưu"
                    : "Kết nối"}
          </span>
          <ChevronRight className="quote-source" size={12} />
        </button>
        <button
          className="icon-button theme-toggle"
          aria-label="Đổi giao diện"
          title="Đổi sáng / tối"
          onClick={() => setPref("theme", theme === "dark" ? "light" : "dark")}
        >
          {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
        </button>
        <button
          className="icon-button"
          aria-label="Cài đặt workspace"
          title="Cài đặt workspace"
          onClick={() => setSettings(true)}
        >
          <Settings2 size={16} />
        </button>
      </div>
    </header>
  );
}
