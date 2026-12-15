import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import { TIMEFRAMES, getInstrument, type Plan, type SymbolCode } from "../lib/types";
import { DEFAULT_PLAN_DISPLAY, type PlanDisplaySettings } from "./PlanWindow";
import {
  attachGripDrag,
  computeUnifiedToolbarCoords,
  TOOLBAR_POS_EVENT,
} from "./floatingToolbarPosition";

type ModalTab = "inputs" | "style" | "visibility";

interface BarProps {
  toolbarRef: React.RefObject<HTMLDivElement | null>;
  hostRef: React.RefObject<HTMLDivElement | null>;
  display: PlanDisplaySettings;
  locked: boolean;
  canResetWidth?: boolean;
  onChangeDisplay: (patch: Partial<PlanDisplaySettings>) => void;
  onToggleLock: () => void;
  onAddAlert?: () => void;
  onOpenSettings: () => void;
  onResetWidth?: () => void;
  onResetDefaults: () => void;
  onReset: () => void;
}

function ColorSwatchButton({
  title,
  value,
  onChange,
  barColor,
  children,
}: {
  title: string;
  value: string;
  onChange: (hex: string) => void;
  barColor: string;
  children: React.ReactNode;
}) {
  return (
    <label
      title={title}
      className="ghost"
      style={{
        position: "relative",
        display: "inline-flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        width: 30,
        height: 28,
        borderRadius: 6,
        cursor: "pointer",
        color: "var(--text)",
      }}
    >
      {children}
      <span
        style={{
          width: 16,
          height: 3,
          borderRadius: 2,
          background: barColor,
          marginTop: 1,
        }}
      />
      <input
        type="color"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        style={{
          position: "absolute",
          inset: 0,
          opacity: 0,
          width: "100%",
          height: "100%",
          cursor: "pointer",
          border: 0,
          padding: 0,
        }}
      />
    </label>
  );
}

const iconBtnStyle = (active = false): React.CSSProperties => ({
  display: "inline-flex",
  alignItems: "center",
  justifyContent: "center",
  width: 28,
  height: 28,
  padding: 0,
  borderRadius: 6,
  color: active ? "var(--accent, #2962ff)" : "var(--text)",
  background: active ? "rgba(41, 98, 255, 0.14)" : "transparent",
});

const menuItemStyle: React.CSSProperties = {
  display: "block",
  width: "100%",
  textAlign: "left",
  padding: "7px 10px",
  fontSize: 12.5,
  borderRadius: 6,
  border: 0,
  background: "transparent",
  color: "var(--text)",
  cursor: "pointer",
};

export function PositionFloatingBar({
  toolbarRef,
  hostRef,
  display,
  locked,
  canResetWidth,
  onChangeDisplay,
  onToggleLock,
  onAddAlert,
  onOpenSettings,
  onResetWidth,
  onResetDefaults,
  onReset,
}: BarProps) {
  const [menu, setMenu] = useState<"templates" | "more" | null>(null);
  const gripRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const grip = gripRef.current;
    const bar = toolbarRef.current;
    if (!grip || !bar) return;
    const applyPos = (left: number, top: number) => {
      bar.style.transform = `translate3d(${left}px, ${top}px, 0)`;
    };
    const sync = () => {
      if (hostRef.current && toolbarRef.current) {
        const coords = computeUnifiedToolbarCoords(hostRef.current, toolbarRef.current);
        applyPos(coords.left, coords.top);
      }
    };
    sync();
    const detach = attachGripDrag(grip, bar, () => hostRef.current, applyPos);
    window.addEventListener(TOOLBAR_POS_EVENT, sync);
    window.addEventListener("resize", sync);
    return () => {
      detach();
      window.removeEventListener(TOOLBAR_POS_EVENT, sync);
      window.removeEventListener("resize", sync);
    };
  }, [hostRef, toolbarRef]);

  useEffect(() => {
    if (!menu) return;
    const onDown = (e: MouseEvent) => {
      if (!toolbarRef.current?.contains(e.target as Node)) setMenu(null);
    };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [menu, toolbarRef]);

  return (
    <div
      ref={toolbarRef}
      data-testid="position-floating-bar"
      style={{
        position: "absolute",
        left: 0,
        top: 0,
        transform: "translate3d(-9999px, -9999px, 0)",
        zIndex: 35,
        display: "flex",
        alignItems: "center",
        gap: 2,
        padding: "3px 6px",
        borderRadius: 9,
        background: "var(--chrome)",
        border: "1px solid var(--border)",
        boxShadow: "0 8px 24px rgba(0,0,0,0.34)",
        pointerEvents: "auto",
      }}
    >
      <div
        ref={gripRef}
        data-testid="floating-drag-grip"
        title="Kéo thanh công cụ (nhấp đúp để căn giữa)"
        aria-hidden="true"
        style={{
          display: "inline-flex",
          alignItems: "center",
          justifyContent: "center",
          width: 18,
          height: 28,
          color: "var(--muted)",
          cursor: "grab",
          userSelect: "none",
          touchAction: "none",
          flexShrink: 0,
        }}
      >
        <svg viewBox="0 0 8 12" width="8" height="12" fill="currentColor">
          <rect width="2" height="2" rx="1" />
          <rect width="2" height="2" rx="1" y="5" />
          <rect width="2" height="2" rx="1" y="10" />
          <rect width="2" height="2" rx="1" x="6" />
          <rect width="2" height="2" rx="1" x="6" y="5" />
          <rect width="2" height="2" rx="1" x="6" y="10" />
        </svg>
      </div>

      {/* Bản mẫu */}
      <button
        type="button"
        className="ghost"
        title="Bản mẫu"
        aria-label="Bản mẫu"
        style={iconBtnStyle(menu === "templates")}
        onClick={() => setMenu((m) => (m === "templates" ? null : "templates"))}
      >
        <svg viewBox="0 0 28 28" width="22" height="22" fill="none" stroke="currentColor">
          <path strokeLinecap="round" d="M15.5 18.5h6m-3 3v-6" />
          <rect width="6" height="6" rx="1.5" x="6.5" y="6.5" />
          <rect width="6" height="6" rx="1.5" x="15.5" y="6.5" />
          <rect width="6" height="6" rx="1.5" x="6.5" y="15.5" />
        </svg>
      </button>

      {/* Màu văn bản */}
      <ColorSwatchButton
        title="Màu văn bản"
        value={display.textColor}
        barColor={display.textColor}
        onChange={(hex) => onChangeDisplay({ textColor: hex })}
      >
        <svg viewBox="0 0 13 15" width="12" height="14" fill="none">
          <path
            stroke="currentColor"
            d="M4 14.5h2.5m2.5 0H6.5m0 0V.5m0 0h-5a1 1 0 0 0-1 1V4m6-3.5h5a1 1 0 0 1 1 1V4"
          />
        </svg>
      </ColorSwatchButton>

      {/* Màu hình nền Phần lợi nhuận */}
      <ColorSwatchButton
        title="Màu hình nền Phần lợi nhuận"
        value={display.rewardColor}
        barColor={display.rewardColor}
        onChange={(hex) => onChangeDisplay({ rewardColor: hex })}
      >
        <svg viewBox="0 0 20 20" width="16" height="16" fill="none">
          <path
            stroke="currentColor"
            d="M13.5 6.5l-3-3-7 7 7.59 7.59a2 2 0 0 0 2.82 0l4.18-4.18a2 2 0 0 0 0-2.82L13.5 6.5zm0 0v-4a2 2 0 0 0-2-2v0a2 2 0 0 0-2 2v6"
          />
          <path
            fill="currentColor"
            d="M0 16.5C0 15 2.5 12 2.5 12S5 15 5 16.5 4 19 2.5 19 0 18 0 16.5z"
          />
          <circle fill="currentColor" cx="9.5" cy="9.5" r="1.5" />
        </svg>
      </ColorSwatchButton>

      {/* Màu hình Nền cho Lệnh dừng */}
      <ColorSwatchButton
        title="Màu hình Nền cho Lệnh dừng"
        value={display.riskColor}
        barColor={display.riskColor}
        onChange={(hex) => onChangeDisplay({ riskColor: hex })}
      >
        <svg viewBox="0 0 20 20" width="16" height="16" fill="none">
          <path
            stroke="currentColor"
            d="M13.5 6.5l-3-3-7 7 7.59 7.59a2 2 0 0 0 2.82 0l4.18-4.18a2 2 0 0 0 0-2.82L13.5 6.5zm0 0v-4a2 2 0 0 0-2-2v0a2 2 0 0 0-2 2v6"
          />
          <path
            fill="currentColor"
            d="M0 16.5C0 15 2.5 12 2.5 12S5 15 5 16.5 4 19 2.5 19 0 18 0 16.5z"
          />
          <circle fill="currentColor" cx="9.5" cy="9.5" r="1.5" />
        </svg>
      </ColorSwatchButton>

      <div style={{ width: 1, height: 16, background: "var(--border-soft)", margin: "0 2px" }} />

      {/* Cài đặt */}
      <button
        type="button"
        className="ghost"
        title="Cài đặt"
        aria-label="Cài đặt"
        data-testid="floating-settings-btn"
        style={iconBtnStyle(false)}
        onClick={() => {
          setMenu(null);
          onOpenSettings();
        }}
      >
        <svg viewBox="0 0 28 28" width="22" height="22" fill="currentColor">
          <path
            fillRule="evenodd"
            d="M18 14a4 4 0 1 1-8 0 4 4 0 0 1 8 0Zm-1 0a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z"
          />
          <path
            fillRule="evenodd"
            d="M8.5 5h11l5 9-5 9h-11l-5-9 5-9Zm-3.86 9L9.1 6h9.82l4.45 8-4.45 8H9.1l-4.45-8Z"
          />
        </svg>
      </button>

      {/* Thêm Cảnh báo */}
      {onAddAlert && (
        <button
          type="button"
          className="ghost"
          title="Thêm Cảnh báo"
          aria-label="Thêm Cảnh báo"
          data-testid="floating-alert-btn"
          style={iconBtnStyle(false)}
          onClick={() => {
            setMenu(null);
            onAddAlert();
          }}
        >
          <svg viewBox="0 0 28 28" width="22" height="22">
            <path
              fill="currentColor"
              d="m19.54 4.5 3.96 4.32-.74.68-3.96-4.32.74-.68ZM7.46 4.5 3.5 8.82l.74.68L8.2 5.18l-.74-.68ZM19.74 10.33A7.5 7.5 0 0 1 21 14.5v.5h1v-.5a8.5 8.5 0 1 0-8.5 8.5h.5v-1h-.5a7.5 7.5 0 1 1 6.24-11.67Z"
            />
            <path
              fill="currentColor"
              d="M13 9v5h-3v1h4V9h-1ZM19 20v-4h1v4h4v1h-4v4h-1v-4h-4v-1h4Z"
            />
          </svg>
        </button>
      )}

      {/* Khóa */}
      <button
        type="button"
        className="ghost"
        title={locked ? "Mở khóa" : "Khóa"}
        aria-label={locked ? "Mở khóa" : "Khóa"}
        aria-pressed={locked}
        data-testid="floating-lock-btn"
        style={iconBtnStyle(locked)}
        onClick={() => {
          setMenu(null);
          onToggleLock();
        }}
      >
        <svg viewBox="0 0 28 28" width="22" height="22">
          <path
            fill="currentColor"
            fillRule="evenodd"
            d={
              locked
                ? "M14 6a3 3 0 0 0-3 3v3h8.5a2.5 2.5 0 0 1 2.5 2.5v7a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 6 21.5v-7A2.5 2.5 0 0 1 8.5 12H10V9a4 4 0 0 1 8 0h-1a3 3 0 0 0-3-3zm-1 11a1 1 0 1 1 2 0v2a1 1 0 1 1-2 0v-2zm-6-2.5c0-.83.67-1.5 1.5-1.5h11c.83 0 1.5.67 1.5 1.5v7c0 .83-.67 1.5-1.5 1.5h-11A1.5 1.5 0 0 1 7 21.5v-7z"
                : "M14 6a3 3 0 0 0-3 3v3h8.5a2.5 2.5 0 0 1 2.5 2.5v7a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 6 21.5v-7A2.5 2.5 0 0 1 8.5 12H10V9a4 4 0 0 1 7.72-1.48l-.92.37A3 3 0 0 0 14 6Zm-1 11a1 1 0 1 1 2 0v2a1 1 0 1 1-2 0v-2Zm-6-2.5c0-.83.67-1.5 1.5-1.5h11c.83 0 1.5.67 1.5 1.5v7c0 .83-.67 1.5-1.5 1.5h-11A1.5 1.5 0 0 1 7 21.5v-7Z"
            }
          />
        </svg>
      </button>

      {/* Loại bỏ / Đặt lại */}
      <button
        type="button"
        className="ghost"
        title="Loại bỏ chỉnh sửa (Đặt lại vị thế)"
        aria-label="Loại bỏ chỉnh sửa"
        data-testid="floating-remove-btn"
        style={iconBtnStyle(false)}
        onClick={() => {
          setMenu(null);
          onReset();
        }}
      >
        <svg viewBox="0 0 28 28" width="22" height="22">
          <path
            fill="currentColor"
            d="M18 7h5v1h-2.01l-1.33 14.64a1.5 1.5 0 0 1-1.5 1.36H9.84a1.5 1.5 0 0 1-1.49-1.36L7.01 8H5V7h5V6c0-1.1.9-2 2-2h4a2 2 0 0 1 2 2v1Zm-6-2a1 1 0 0 0-1 1v1h6V6a1 1 0 0 0-1-1h-4ZM8.02 8l1.32 14.54a.5.5 0 0 0 .5.46h8.33a.5.5 0 0 0 .5-.46L19.99 8H8.02Z"
          />
        </svg>
      </button>

      {/* Xem thêm */}
      <button
        type="button"
        className="ghost"
        title="Xem thêm"
        aria-label="Xem thêm"
        data-testid="floating-more-btn"
        style={iconBtnStyle(menu === "more")}
        onClick={() => setMenu((m) => (m === "more" ? null : "more"))}
      >
        <svg viewBox="0 0 28 28" width="22" height="22" fill="none">
          <path
            fill="currentColor"
            fillRule="evenodd"
            clipRule="evenodd"
            d="M7.5 13a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3zM5 14.5a2.5 2.5 0 1 1 5 0 2.5 2.5 0 0 1-5 0zm9.5-1.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3zM12 14.5a2.5 2.5 0 1 1 5 0 2.5 2.5 0 0 1-5 0zm9.5-1.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3zM19 14.5a2.5 2.5 0 1 1 5 0 2.5 2.5 0 0 1-5 0z"
          />
        </svg>
      </button>

      {menu && (
        <div
          style={{
            position: "absolute",
            top: "calc(100% + 6px)",
            right: menu === "more" ? 0 : undefined,
            left: menu === "templates" ? 0 : undefined,
            minWidth: 190,
            padding: 4,
            borderRadius: 8,
            background: "var(--chrome)",
            border: "1px solid var(--border)",
            boxShadow: "0 10px 26px rgba(0,0,0,0.36)",
            zIndex: 40,
          }}
        >
          {menu === "templates" ? (
            <button
              type="button"
              style={menuItemStyle}
              onClick={() => {
                onResetDefaults();
                setMenu(null);
              }}
            >
              Áp dụng bản mẫu mặc định
            </button>
          ) : (
            <>
              <button
                type="button"
                style={menuItemStyle}
                onClick={() => {
                  setMenu(null);
                  onOpenSettings();
                }}
              >
                Cài đặt vị thế…
              </button>
              {canResetWidth && onResetWidth && (
                <button
                  type="button"
                  style={menuItemStyle}
                  onClick={() => {
                    onResetWidth();
                    setMenu(null);
                  }}
                >
                  Đặt lại độ dài hộp
                </button>
              )}
              <button
                type="button"
                style={menuItemStyle}
                onClick={() => {
                  onReset();
                  setMenu(null);
                }}
              >
                Khôi phục mức giá gốc
              </button>
            </>
          )}
        </div>
      )}
    </div>
  );
}

interface ModalProps {
  plan: Plan;
  symbol: SymbolCode;
  display: PlanDisplaySettings;
  onApply: (nextDisplay: PlanDisplaySettings, levels: { entry: number; stop: number; target0: number }) => void;
  onResetDefaults: () => void;
  onClose: () => void;
}

function parseNum(s: string): number {
  const trimmed = s.trim().replace(",", ".");
  if (!trimmed) return NaN;
  const n = Number(trimmed);
  return Number.isFinite(n) ? n : NaN;
}

export function PositionSettingsModal({
  plan,
  symbol,
  display,
  onApply,
  onResetDefaults,
  onClose,
}: ModalProps) {
  const dec = getInstrument(symbol).decimals;
  const tickSize = Math.pow(10, -dec);
  const round = (v: number) => Number(v.toFixed(dec));
  const dir = plan.direction === "BUY" ? 1 : -1;

  const [tab, setTab] = useState<ModalTab>("style");
  const [draft, setDraft] = useState<PlanDisplaySettings>({
    ...display,
    visibleTimeframes: [...display.visibleTimeframes],
  });
  const [accountStr, setAccountStr] = useState(String(display.accountSize));
  const [lotStr, setLotStr] = useState(String(display.lotSize));
  const [riskStr, setRiskStr] = useState(String(display.riskPercent));
  const [leverageStr, setLeverageStr] = useState(String(display.leverage));
  const [extendStr, setExtendStr] = useState(String(display.extendBars));
  const [entryStr, setEntryStr] = useState(String(round(plan.entry)));
  const [stopStr, setStopStr] = useState(String(round(plan.stop)));
  const [targetStr, setTargetStr] = useState(String(round(plan.targets[0])));
  const [targetTicksStr, setTargetTicksStr] = useState(
    String(Math.max(0, Math.round(Math.abs(plan.targets[0] - plan.entry) / tickSize))),
  );
  const [stopTicksStr, setStopTicksStr] = useState(
    String(Math.max(0, Math.round(Math.abs(plan.entry - plan.stop) / tickSize))),
  );
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        onClose();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const toggleTf = (tf: string) => {
    setDraft((prev) => {
      const has = prev.visibleTimeframes.includes(tf);
      const next = has
        ? prev.visibleTimeframes.filter((x) => x !== tf)
        : [...prev.visibleTimeframes, tf];
      return { ...prev, visibleTimeframes: next.length ? next : [tf] };
    });
  };

  const commit = () => {
    const eVal = parseNum(entryStr);
    const sVal = parseNum(stopStr);
    const tVal = parseNum(targetStr);
    const entry = Number.isFinite(eVal) ? eVal : plan.entry;
    const stop = Number.isFinite(sVal) ? sVal : plan.stop;
    const target0 = Number.isFinite(tVal) ? tVal : plan.targets[0];
    if ((entry - stop) * dir <= 0) {
      setError(dir === 1 ? "Mức dừng (SL) phải nhỏ hơn Giá vào lệnh." : "Mức dừng (SL) phải lớn hơn Giá vào lệnh.");
      setTab("inputs");
      return;
    }
    if ((target0 - entry) * dir <= 0) {
      setError(dir === 1 ? "Mức lợi nhuận (TP) phải lớn hơn Giá vào lệnh." : "Mức lợi nhuận (TP) phải nhỏ hơn Giá vào lệnh.");
      setTab("inputs");
      return;
    }
    const accountNum = parseNum(accountStr);
    const lotNum = parseNum(lotStr);
    const riskNum = parseNum(riskStr);
    const leverageNum = parseNum(leverageStr);
    const extendNum = parseNum(extendStr);
    const nextDisplay: PlanDisplaySettings = {
      ...draft,
      accountSize: Number.isFinite(accountNum) ? Math.max(0, accountNum) : draft.accountSize,
      lotSize: Number.isFinite(lotNum) ? Math.max(0.0001, lotNum) : draft.lotSize,
      riskPercent: Number.isFinite(riskNum) ? Math.max(0, Math.min(100, riskNum)) : draft.riskPercent,
      leverage: Number.isFinite(leverageNum) ? Math.max(1, Math.round(leverageNum)) : draft.leverage,
      extendBars: Number.isFinite(extendNum)
        ? Math.max(3, Math.min(40, Math.round(extendNum)))
        : draft.extendBars,
    };
    setError(null);
    onApply(nextDisplay, { entry, stop, target0 });
    onClose();
  };

  const tabBtnStyle = (active: boolean): React.CSSProperties => ({
    padding: "6px 2px 8px",
    fontSize: 13,
    fontWeight: active ? 600 : 500,
    color: active ? "var(--text)" : "var(--muted)",
    borderBottom: active ? "2px solid var(--text)" : "2px solid transparent",
    background: "transparent",
    borderTop: 0,
    borderLeft: 0,
    borderRight: 0,
    borderRadius: 0,
    cursor: "pointer",
  });

  const rowStyle: React.CSSProperties = {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: 12,
    fontSize: 13,
  };

  const numInputStyle: React.CSSProperties = {
    width: 128,
    padding: "6px 8px",
    borderRadius: 6,
    border: "1px solid var(--border)",
    background: "var(--surface)",
    color: "var(--text)",
    fontFamily: '"IBM Plex Mono", monospace',
    fontSize: 12.5,
    textAlign: "right",
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="tv-pos-modal-title"
        data-testid="plan-settings-modal"
        style={{
          width: 420,
          maxWidth: "calc(100vw - 32px)",
          maxHeight: "calc(100vh - 32px)",
          overflowY: "auto",
          display: "flex",
          flexDirection: "column",
          gap: 14,
        }}
        onClick={(e) => e.stopPropagation()}
        onKeyDown={(e) => {
          if (e.key === "Enter" && (e.target as HTMLElement)?.tagName === "INPUT") {
            e.preventDefault();
            commit();
          }
        }}
      >
        <div
          className="modal-heading"
          style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}
        >
          <h2 id="tv-pos-modal-title" style={{ margin: 0, fontSize: 16 }}>
            {plan.direction === "BUY" ? "Vị thế mua" : "Vị thế bán"}
          </h2>
          <button type="button" className="ghost" style={{ padding: 4 }} onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        <div style={{ display: "flex", gap: 18, borderBottom: "1px solid var(--border-soft)" }}>
          <button type="button" style={tabBtnStyle(tab === "inputs")} onClick={() => setTab("inputs")}>
            Các đầu vào
          </button>
          <button type="button" style={tabBtnStyle(tab === "style")} onClick={() => setTab("style")}>
            Định dạng
          </button>
          <button type="button" style={tabBtnStyle(tab === "visibility")} onClick={() => setTab("visibility")}>
            Hiển thị
          </button>
        </div>

        {tab === "inputs" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={rowStyle}>
              <span>Quy mô tài khoản</span>
              <input
                type="text"
                inputMode="decimal"
                aria-label="Quy mô tài khoản"
                value={accountStr}
                style={numInputStyle}
                onChange={(e) => setAccountStr(e.target.value)}
              />
            </div>
            <div style={rowStyle}>
              <span>Cỡ lot</span>
              <input
                type="text"
                inputMode="decimal"
                aria-label="Cỡ lot"
                value={lotStr}
                style={numInputStyle}
                onChange={(e) => setLotStr(e.target.value)}
              />
            </div>
            <div style={rowStyle}>
              <span>Rủi ro (%)</span>
              <input
                type="text"
                inputMode="decimal"
                aria-label="Rủi ro (%)"
                value={riskStr}
                style={numInputStyle}
                onChange={(e) => setRiskStr(e.target.value)}
              />
            </div>
            <div style={rowStyle}>
              <span>Giá vào lệnh</span>
              <input
                type="text"
                inputMode="decimal"
                aria-label="Giá vào lệnh"
                value={entryStr}
                style={numInputStyle}
                onChange={(e) => {
                  const val = e.target.value;
                  setEntryStr(val);
                  setError(null);
                  const eNum = parseNum(val);
                  if (Number.isFinite(eNum)) {
                    const tNum = parseNum(targetStr);
                    const sNum = parseNum(stopStr);
                    if (Number.isFinite(tNum)) {
                      setTargetTicksStr(String(Math.max(0, Math.round(Math.abs(tNum - eNum) / tickSize))));
                    }
                    if (Number.isFinite(sNum)) {
                      setStopTicksStr(String(Math.max(0, Math.round(Math.abs(eNum - sNum) / tickSize))));
                    }
                  }
                }}
              />
            </div>
            <div style={rowStyle}>
              <span>Đòn bẩy (1:X)</span>
              <input
                type="text"
                inputMode="numeric"
                aria-label="Đòn bẩy (1:X)"
                value={leverageStr}
                style={numInputStyle}
                onChange={(e) => setLeverageStr(e.target.value)}
              />
            </div>

            <div style={{ borderTop: "1px solid var(--border-soft)", paddingTop: 10, display: "flex", flexDirection: "column", gap: 8 }}>
              <span style={{ fontSize: 11, color: "var(--muted)", letterSpacing: 0.4 }}>MỨC LỢI NHUẬN</span>
              <div style={rowStyle}>
                <span>Ticks</span>
                <input
                  type="text"
                  inputMode="numeric"
                  aria-label="Mức lợi nhuận Ticks"
                  value={targetTicksStr}
                  style={numInputStyle}
                  onChange={(e) => {
                    const val = e.target.value;
                    setTargetTicksStr(val);
                    setError(null);
                    const tk = parseNum(val);
                    const eNum = parseNum(entryStr);
                    const base = Number.isFinite(eNum) ? eNum : plan.entry;
                    if (Number.isFinite(tk) && tk >= 0) {
                      setTargetStr(String(round(base + dir * Math.round(tk) * tickSize)));
                    }
                  }}
                />
              </div>
              <div style={rowStyle}>
                <span>Giá</span>
                <input
                  type="text"
                  inputMode="decimal"
                  aria-label="Mức lợi nhuận Giá"
                  value={targetStr}
                  style={numInputStyle}
                  onChange={(e) => {
                    const val = e.target.value;
                    setTargetStr(val);
                    setError(null);
                    const tNum = parseNum(val);
                    const eNum = parseNum(entryStr);
                    const base = Number.isFinite(eNum) ? eNum : plan.entry;
                    if (Number.isFinite(tNum)) {
                      setTargetTicksStr(String(Math.max(0, Math.round(Math.abs(tNum - base) / tickSize))));
                    }
                  }}
                />
              </div>
            </div>

            <div style={{ borderTop: "1px solid var(--border-soft)", paddingTop: 10, display: "flex", flexDirection: "column", gap: 8 }}>
              <span style={{ fontSize: 11, color: "var(--muted)", letterSpacing: 0.4 }}>MỨC DỪNG</span>
              <div style={rowStyle}>
                <span>Ticks</span>
                <input
                  type="text"
                  inputMode="numeric"
                  aria-label="Mức dừng Ticks"
                  value={stopTicksStr}
                  style={numInputStyle}
                  onChange={(e) => {
                    const val = e.target.value;
                    setStopTicksStr(val);
                    setError(null);
                    const tk = parseNum(val);
                    const eNum = parseNum(entryStr);
                    const base = Number.isFinite(eNum) ? eNum : plan.entry;
                    if (Number.isFinite(tk) && tk >= 0) {
                      setStopStr(String(round(base - dir * Math.round(tk) * tickSize)));
                    }
                  }}
                />
              </div>
              <div style={rowStyle}>
                <span>Giá</span>
                <input
                  type="text"
                  inputMode="decimal"
                  aria-label="Mức dừng Giá"
                  value={stopStr}
                  style={numInputStyle}
                  onChange={(e) => {
                    const val = e.target.value;
                    setStopStr(val);
                    setError(null);
                    const sNum = parseNum(val);
                    const eNum = parseNum(entryStr);
                    const base = Number.isFinite(eNum) ? eNum : plan.entry;
                    if (Number.isFinite(sNum)) {
                      setStopTicksStr(String(Math.max(0, Math.round(Math.abs(base - sNum) / tickSize))));
                    }
                  }}
                />
              </div>
            </div>

            <div style={{ borderTop: "1px solid var(--border-soft)", paddingTop: 10, display: "flex", flexDirection: "column", gap: 8 }}>
              <div style={rowStyle}>
                <span>Mức độ chính xác của K.LG</span>
                <select
                  value={draft.qtyPrecision}
                  style={{ padding: "5px 8px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface)", color: "var(--text)", fontSize: 12.5 }}
                  onChange={(e) => setDraft({ ...draft, qtyPrecision: Number(e.target.value) })}
                >
                  {[0, 1, 2, 3, 4, 5].map((p) => (
                    <option key={p} value={p}>{p === 2 ? "Mặc định (2)" : String(p)}</option>
                  ))}
                </select>
              </div>
              <div style={rowStyle}>
                <span>Kéo dài mặc định (nến)</span>
                <input
                  type="text"
                  inputMode="numeric"
                  aria-label="Kéo dài mặc định (nến)"
                  value={extendStr}
                  style={numInputStyle}
                  onChange={(e) => setExtendStr(e.target.value)}
                />
              </div>
            </div>
          </div>
        )}

        {tab === "style" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={rowStyle}>
              <span>Đường</span>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <input
                  type="checkbox"
                  checked={draft.showLines}
                  onChange={(e) => setDraft({ ...draft, showLines: e.target.checked })}
                />
                <input
                  type="color"
                  value={draft.lineColor}
                  style={{ width: 30, height: 24, padding: 0, border: 0, background: "transparent", cursor: "pointer" }}
                  onChange={(e) => setDraft({ ...draft, lineColor: e.target.value })}
                />
              </div>
            </div>
            <div style={rowStyle}>
              <span>Màu lệnh dừng</span>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <input
                  type="range"
                  min={5}
                  max={55}
                  value={Math.round(draft.fillOpacity * 100)}
                  style={{ width: 88 }}
                  onChange={(e) => setDraft({ ...draft, fillOpacity: Number(e.target.value) / 100 })}
                />
                <input
                  type="color"
                  value={draft.riskColor}
                  style={{ width: 30, height: 24, padding: 0, border: 0, background: "transparent", cursor: "pointer" }}
                  onChange={(e) => setDraft({ ...draft, riskColor: e.target.value })}
                />
              </div>
            </div>
            <div style={rowStyle}>
              <span>Màu mục tiêu</span>
              <input
                type="color"
                value={draft.rewardColor}
                style={{ width: 30, height: 24, padding: 0, border: 0, background: "transparent", cursor: "pointer" }}
                onChange={(e) => setDraft({ ...draft, rewardColor: e.target.value })}
              />
            </div>
            <div style={rowStyle}>
              <span>Văn bản</span>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <input
                  type="color"
                  value={draft.textColor}
                  style={{ width: 30, height: 24, padding: 0, border: 0, background: "transparent", cursor: "pointer" }}
                  onChange={(e) => setDraft({ ...draft, textColor: e.target.value })}
                />
                <select
                  value={draft.fontSize}
                  style={{ padding: "4px 6px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface)", color: "var(--text)" }}
                  onChange={(e) => setDraft({ ...draft, fontSize: Number(e.target.value) })}
                >
                  {[10, 11, 12, 13, 14].map((sz) => (
                    <option key={sz} value={sz}>{sz}</option>
                  ))}
                </select>
              </div>
            </div>
            <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13 }}>
              <input
                type="checkbox"
                checked={draft.showAxisPrices}
                onChange={(e) => setDraft({ ...draft, showAxisPrices: e.target.checked })}
              />
              <span>Nhãn giá</span>
            </label>
            <div style={{ borderTop: "1px solid var(--border-soft)", paddingTop: 10, display: "flex", flexDirection: "column", gap: 9 }}>
              <span style={{ fontSize: 11, color: "var(--muted)", letterSpacing: 0.4 }}>THÔNG TIN</span>
              <div style={rowStyle}>
                <span>Số liệu thống kê</span>
                <select
                  value={draft.statsMode}
                  style={{ padding: "4px 8px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface)", color: "var(--text)", fontSize: 12 }}
                  onChange={(e) => setDraft({ ...draft, statsMode: e.target.value as "full" | "short" })}
                >
                  <option value="full">Chênh lệch giá TP, % và khối lượng</option>
                  <option value="short">Chỉ % và R:R</option>
                </select>
              </div>
              <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13 }}>
                <input
                  type="checkbox"
                  checked={draft.compactStats}
                  onChange={(e) => setDraft({ ...draft, compactStats: e.target.checked })}
                />
                <span>Chế độ thống kê gọn</span>
              </label>
              <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13 }}>
                <input
                  type="checkbox"
                  checked={draft.alwaysShowStats}
                  onChange={(e) => setDraft({ ...draft, alwaysShowStats: e.target.checked })}
                />
                <span>Luôn hiển thị thống kê</span>
              </label>
            </div>
          </div>
        )}

        {tab === "visibility" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <span style={{ fontSize: 12, color: "var(--muted)" }}>Hiển thị trên các khung thời gian:</span>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 8 }}>
              {TIMEFRAMES.map((tf) => (
                <label key={tf} style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12.5 }}>
                  <input
                    type="checkbox"
                    checked={draft.visibleTimeframes.includes(tf)}
                    onChange={() => toggleTf(tf)}
                  />
                  <span>{tf.toUpperCase()}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        {error && (
          <div style={{ fontSize: 12, color: "#ef5350", background: "rgba(239,83,80,0.12)", padding: "6px 10px", borderRadius: 6 }}>
            {error}
          </div>
        )}

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderTop: "1px solid var(--border-soft)",
            paddingTop: 12,
          }}
        >
          <button
            type="button"
            className="ghost"
            style={{ fontSize: 12.5, padding: "6px 10px" }}
            onClick={() => {
              const def = { ...DEFAULT_PLAN_DISPLAY, visibleTimeframes: [...TIMEFRAMES] };
              setDraft(def);
              setAccountStr(String(def.accountSize));
              setLotStr(String(def.lotSize));
              setRiskStr(String(def.riskPercent));
              setLeverageStr(String(def.leverage));
              setExtendStr(String(def.extendBars));
              setError(null);
              onResetDefaults();
            }}
          >
            Bản mẫu mặc định
          </button>
          <div style={{ display: "flex", gap: 8 }}>
            <button type="button" className="ghost" style={{ fontSize: 12.5, padding: "6px 14px" }} onClick={onClose}>
              Hủy bỏ
            </button>
            <button
              type="button"
              style={{
                fontSize: 12.5,
                fontWeight: 600,
                padding: "6px 18px",
                borderRadius: 6,
                border: 0,
                background: "var(--text)",
                color: "var(--bg)",
                cursor: "pointer",
              }}
              onClick={commit}
            >
              Ok
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
