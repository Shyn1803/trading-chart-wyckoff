import { useEffect } from "react";
import { RefreshCw, ShieldCheck, X } from "lucide-react";
import { date, sourceLabel } from "../lib/format";
import type { Snapshot, SymbolCode } from "../lib/types";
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
          <section
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-label="Cài đặt phân tích"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-heading">
              <div>
                <span className="eyebrow">WORKSPACE SETTINGS</span>
                <h2>Cài đặt phân tích</h2>
              </div>
              <button
                className="icon-button"
                aria-label="Đóng cài đặt"
                onClick={() => setSettings(false)}
              >
                <X size={17} />
              </button>
            </div>
            <label className="setting-field">
              Vốn giả định (USD)
              <input
                aria-label="Vốn giả định"
                type="number"
                min="1"
                max="1000000000"
                value={prefs.capital}
                onChange={(e) =>
                  setPref("capital", Math.max(1, Number(e.target.value)))
                }
              />
            </label>
            <label className="setting-field">
              Rủi ro mỗi kế hoạch (%)
              <input
                aria-label="Rủi ro mỗi kế hoạch"
                type="number"
                min="0.1"
                max="5"
                step="0.1"
                value={prefs.riskPercent}
                onChange={(e) =>
                  setPref(
                    "riskPercent",
                    Math.min(5, Math.max(0.1, Number(e.target.value))),
                  )
                }
              />
            </label>
            <p className="notice">
              Khối lượng chỉ là quy đổi BTC hoặc ounce tham chiếu. Không phải
              lot của broker; không tính margin hay giá khớp thực.
            </p>
            <div className="settings-info">
              <ShieldCheck size={18} />
              <div>
                <b>Không có chức năng đặt lệnh</b>
                <p>
                  Ứng dụng chỉ đọc dữ liệu, phân tích và hiển thị kế hoạch.
                  Không cần khóa giao dịch.
                </p>
              </div>
            </div>
            <button
              className="primary-button full"
              onClick={() => {
                setSettings(false);
                showToast("Đã lưu cấu hình trên trình duyệt");
              }}
            >
              Hoàn tất
            </button>
          </section>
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
                symbol === "BTCUSDT"
                  ? "BTCUSDT Spot"
                  : "XAU/USD giá tham chiếu",
              ],
              ["Nhà cung cấp", sourceLabel[live.snapshot?.source ?? ""] ?? "—"],
              ["Trạng thái", live.snapshot?.status ?? "connecting"],
              ["Vận chuyển", live.snapshot?.transport ?? "—"],
              [
                "Volume",
                live.snapshot?.volume_type === "exchange"
                  ? "Giao dịch tại Binance"
                  : "Không có dữ liệu",
              ],
              [
                "Thời gian nhận",
                live.snapshot ? date(live.snapshot.received_at, true) : "—",
              ],
              ["Nến thiếu / gap", String(live.snapshot?.gap_count ?? "—")],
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
