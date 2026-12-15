import { useEffect } from "react";
import { BellRing, ChevronRight, RefreshCw, X } from "lucide-react";
import { compact, date, price, sourceLabel } from "../lib/format";
import {
  browserNotificationPermission,
  playEntrySound,
  requestBrowserNotifications,
  sendBrowserNotification,
  unlockAudio,
} from "../lib/notifications";
import { getInstrument, isCryptoSymbol, type Snapshot, type SymbolCode } from "../lib/types";
import type { Preferences, SetPreference } from "./preferences";
interface Props {
  prefs: Preferences;
  setPref: SetPreference;
  settings: boolean;
  setSettings: (b: boolean) => void;
  sourceOpen: boolean;
  setSourceOpen: (b: boolean) => void;
  showToast: (s: string) => void;
  symbol: SymbolCode;
  live: { snapshot: Snapshot | null; retry: () => void };
  onChartSettings: () => void;
}
export function TerminalDialogs({
  prefs,
  setPref,
  settings,
  setSettings,
  sourceOpen,
  setSourceOpen,
  showToast,
  symbol,
  live,
  onChartSettings,
}: Props) {
  useEffect(() => {
    if (!settings && !sourceOpen) return;
    const before = document.activeElement as HTMLElement | null;
    const dialog = document.querySelector<HTMLElement>(
      '.modal[aria-modal="true"]',
    );
    const focusables = () =>
      Array.from(
        dialog?.querySelectorAll<HTMLElement>(
          'button,input,select,[tabindex="0"]',
        ) ?? [],
      ).filter((e) => !e.hasAttribute("disabled"));
    focusables()[0]?.focus();
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        setSettings(false);
        setSourceOpen(false);
      }
      if (e.key === "Tab") {
        const nodes = focusables();
        if (!nodes.length) return;
        const first = nodes[0],
          last = nodes[nodes.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("keydown", key);
      before?.focus();
    };
  }, [settings, sourceOpen, setSettings, setSourceOpen]);
  return (
    <>
      {" "}
      {settings && (
        <div className="modal-backdrop" onClick={() => setSettings(false)}>
          <form
            className="modal workspace-settings"
            role="dialog"
            aria-modal="true"
            aria-labelledby="workspace-settings-title"
            onClick={(e) => e.stopPropagation()}
            onSubmit={(e) => {
              e.preventDefault();
              const values = new FormData(e.currentTarget);
              setPref(
                "theme",
                values.get("theme") === "light" ? "light" : "dark",
              );
              setPref("priceCountdown", values.has("priceCountdown"));
              setPref("entryAlerts", values.has("entryAlerts"));
              setPref("soundAlerts", values.has("soundAlerts"));
              if (values.has("entryAlerts")) {
                void requestBrowserNotifications();
              }
              if (values.has("soundAlerts")) {
                void unlockAudio();
              }
              // Gold đã chốt thuật toán nên không còn phần mô phỏng trong cài đặt.
              if (isCryptoSymbol(symbol)) {
                setPref("capital", Number(values.get("capital")));
                setPref("riskPercent", Number(values.get("riskPercent")));
              }
              setSettings(false);
              showToast("Đã lưu cài đặt workspace");
            }}
          >
            <div className="modal-heading">
              <h2 id="workspace-settings-title">Cài đặt workspace</h2>
              <button
                className="icon-button"
                type="button"
                aria-label="Đóng cài đặt"
                onClick={() => setSettings(false)}
              >
                <X size={17} />
              </button>
            </div>
            <fieldset className="settings-group">
              <legend>Biểu đồ</legend>
              <label className="setting-row">
                Giao diện
                <select name="theme" defaultValue={prefs.theme}>
                  <option value="dark">Tối</option>
                  <option value="light">Sáng</option>
                </select>
              </label>
              <label className="setting-row">
                Đếm ngược đóng nến cạnh giá
                <input
                  type="checkbox"
                  name="priceCountdown"
                  defaultChecked={prefs.priceCountdown}
                />
              </label>
              <button
                type="button"
                className="setting-row advanced-chart"
                onClick={() => {
                  setSettings(false);
                  requestAnimationFrame(onChartSettings);
                }}
              >
                Cài đặt Canvas và thang giá <ChevronRight size={15} />
              </button>
            </fieldset>
            <fieldset className="settings-group">
              <legend>Thông báo &amp; Âm thanh</legend>
              <label className="setting-row">
                Thông báo khi vào entry mới
                <input
                  type="checkbox"
                  name="entryAlerts"
                  defaultChecked={prefs.entryAlerts}
                />
              </label>
              <label className="setting-row">
                Phát chuông khi vào entry / chạm cảnh báo
                <input
                  type="checkbox"
                  name="soundAlerts"
                  defaultChecked={prefs.soundAlerts}
                />
              </label>
              <button
                type="button"
                className="setting-row advanced-chart"
                onClick={() => {
                  void unlockAudio().then(() => playEntrySound("buy"));
                  void requestBrowserNotifications().then((perm) => {
                    if (perm === "granted") {
                      sendBrowserNotification(
                        "Thử thông báo vào entry · Wyckoff Desk",
                        "Hệ thống sẽ báo chuông & thông báo desktop ngay khi nến mở entry mới.",
                        "wyckoff-test-notice",
                      );
                    }
                    const statusTxt =
                      perm === "granted"
                        ? "đã cấp quyền thông báo desktop"
                        : perm === "denied"
                          ? "trình duyệt đang chặn notification (vẫn báo trên app + kêu chuông)"
                          : `trạng thái quyền: ${browserNotificationPermission()}`;
                    showToast(`Đã phát âm thanh thử · ${statusTxt}`);
                  });
                }}
              >
                <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                  <BellRing size={14} /> Nghe thử chuông &amp; cấp quyền thông báo
                </span>
                <ChevronRight size={15} />
              </button>
            </fieldset>
            {isCryptoSymbol(symbol) && (
              <fieldset className="settings-group">
                <legend>Mô phỏng Crypto</legend>
                <label className="setting-row">
                  Vốn giả định (USD)
                  <input
                    aria-label="Vốn giả định"
                    name="capital"
                    type="number"
                    min="1"
                    max="1000000000"
                    step="any"
                    required
                    defaultValue={prefs.capital}
                  />
                </label>
                <label className="setting-row">
                  Rủi ro mỗi kế hoạch (%)
                  <input
                    aria-label="Rủi ro mỗi kế hoạch"
                    name="riskPercent"
                    type="number"
                    min="0.1"
                    max="5"
                    step="any"
                    required
                    defaultValue={prefs.riskPercent}
                  />
                </label>
                <p className="notice">Khối lượng BTC là quy đổi tham chiếu.</p>
              </fieldset>
            )}
            <div className="settings-actions">
              <button
                className="secondary-button"
                type="button"
                onClick={() => setSettings(false)}
              >
                Hủy
              </button>
              <button className="primary-button" type="submit">
                Lưu cài đặt
              </button>
            </div>
          </form>
        </div>
      )}
      {sourceOpen && (
        <div className="modal-backdrop" onClick={() => setSourceOpen(false)}>
          <section
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-label="Nguồn dữ liệu"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-heading">
              <div>
                <span className="eyebrow">DATA HEALTH</span>
                <h2>Nguồn dữ liệu</h2>
              </div>
              <button
                className="icon-button"
                aria-label="Đóng nguồn dữ liệu"
                onClick={() => setSourceOpen(false)}
              >
                <X size={17} />
              </button>
            </div>
            {[
              [
                "Sản phẩm",
                `${symbol} · ${getInstrument(symbol).name}`,
              ],
              ["Nhà cung cấp", sourceLabel[live.snapshot?.source ?? ""] ?? "—"],
              ["Trạng thái", live.snapshot?.status ?? "connecting"],
              ["Vận chuyển", live.snapshot?.transport ?? "—"],
              [
                "Volume",
                live.snapshot?.volume_type === "exchange"
                  ? "Theo sàn cung cấp"
                  : live.snapshot?.volume_type === "proxy"
                    ? "Tham khảo: Binance XAUUSDT"
                    : "Không có dữ liệu",
              ],
              [
                "Thời gian nhận",
                live.snapshot ? date(live.snapshot.received_at, true) : "—",
              ],
              ["Nến thiếu / gap", String(live.snapshot?.gap_count ?? "—")],
              ["ATR", price(live.snapshot?.analysis.summary.atr)],
              ...(live.snapshot?.volume_type === "exchange"
                ? [
                    [
                      "Volume nến mới nhất",
                      compact(live.snapshot?.bars.at(-1)?.volume),
                    ],
                  ]
                : []),
              ["Phiên bản phân tích", live.snapshot?.analysis.version ?? "—"],
            ].map(([k, v]) => (
              <div className="diagnostic-row" key={k}>
                <span>{k}</span>
                <b>{v}</b>
              </div>
            ))}
            <p className="notice">
              Gold phụ thuộc feed nhà cung cấp, có giờ nghỉ và có thể lệch giá
              broker. Gap có thể là đóng phiên. Không thay bằng dữ liệu giả khi
              mất nguồn.
            </p>
            {live.snapshot?.error && (
              <p className="bearish small">{live.snapshot.error}</p>
            )}
            <button
              className="secondary-button full"
              onClick={() => {
                live.retry();
                setSourceOpen(false);
              }}
            >
              <RefreshCw size={14} />
              Kết nối lại
            </button>
          </section>
        </div>
      )}
    </>
  );
}
