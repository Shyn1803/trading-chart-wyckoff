import { useEffect, useRef, useState } from "react";
import { Check, ChevronDown, Search, X } from "lucide-react";
import { INSTRUMENTS, getInstrument, type SymbolCode } from "../lib/types";

const CATEGORIES = ["Tất cả", "Kim loại", "Dầu", "Forex", "Chỉ số", "Crypto"] as const;

export function SymbolPicker({ symbol, onSelect, disabled }: {
  symbol: SymbolCode;
  onSelect: (symbol: SymbolCode) => void;
  disabled: boolean;
}) {
  const trigger = useRef<HTMLButtonElement>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<(typeof CATEGORIES)[number]>("Tất cả");
  const [cursor, setCursor] = useState(0);
  const current = getInstrument(symbol);
  const normalize = (text: string) => text.normalize("NFD").replace(/\p{Diacritic}|[\s/-]/gu, "").toLowerCase();
  const matches = INSTRUMENTS.filter((row) => {
    if (category !== "Tất cả" && row.category !== category) return false;
    return normalize(`${row.code} ${row.name} ${row.source} ${row.category} ${row.aliases}`).includes(normalize(query));
  });

  function open() {
    if (disabled || !dialog.current || dialog.current.open) return;
    setQuery("");
    setCategory("Tất cả");
    setCursor(Math.max(0, INSTRUMENTS.findIndex((row) => row.code === symbol)));
    dialog.current.showModal();
    input.current?.focus();
  }

  useEffect(() => {
    function shortcut(e: KeyboardEvent) {
      if (!(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== "k" || disabled) return;
      e.preventDefault();
      trigger.current?.click();
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, [disabled]);

  function select(code: SymbolCode) {
    if (disabled) return;
    onSelect(code);
    dialog.current?.close();
  }

  return (
    <>
      <button ref={trigger} type="button" className="symbol-trigger" disabled={disabled}
        data-testid="symbol-picker" aria-label={`Chọn mã giao dịch · ${symbol}`}
        aria-haspopup="dialog" aria-keyshortcuts="Control+K Meta+K" onClick={open}>
        <span className={`asset-icon ${current.kind}`} aria-hidden="true">{current.icon}</span>
        <strong>{symbol}</strong>
        <ChevronDown size={13} />
      </button>
      <dialog ref={dialog} className="symbol-dialog" aria-labelledby="symbol-dialog-title"
        onClose={() => trigger.current?.focus()}>
        <div className="symbol-dialog-header">
          <h2 id="symbol-dialog-title">Chọn mã giao dịch ({INSTRUMENTS.length})</h2>
          <button type="button" className="icon-button" aria-label="Đóng tìm mã"
            onClick={() => dialog.current?.close()}><X size={17} /></button>
        </div>
        <label className="symbol-search">
          <Search size={16} />
          <input ref={input} aria-label="Tìm mã giao dịch" placeholder="Tìm XAUUSD, XAGUSD, WTIUSD, EURUSD, US500, BTCUSDT…" value={query}
            onChange={(e) => { setQuery(e.target.value); setCursor(0); }}
            onKeyDown={(e) => {
              if (!matches.length) return;
              if (e.key === "ArrowDown" || e.key === "ArrowUp") {
                e.preventDefault();
                const step = e.key === "ArrowDown" ? 1 : -1;
                setCursor((i) => (i + step + matches.length) % matches.length);
              } else if (e.key === "Enter") {
                e.preventDefault();
                select(matches[cursor].code);
              }
            }} />
        </label>
        <div className="symbol-tabs" role="tablist" aria-label="Nhóm tài sản">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              type="button"
              role="tab"
              aria-selected={category === cat}
              className={`symbol-tab ${category === cat ? "active" : ""}`}
              onClick={() => { setCategory(cat); setCursor(0); }}
            >
              {cat}
            </button>
          ))}
        </div>
        <div className="symbol-results">
          {matches.map((row, index) => (
            <button type="button" key={row.code} data-testid={`symbol-${row.code}`}
              className={`symbol-result ${index === cursor ? "highlighted" : ""}`}
              aria-pressed={symbol === row.code} onClick={() => select(row.code)}>
              <span className={`asset-icon ${row.kind}`} aria-hidden="true">{row.icon}</span>
              <span className="symbol-result-name"><b>{row.code}</b><small>{row.name}</small></span>
              <span className="symbol-result-source">{row.source}<small>{row.category}</small></span>
              <span className="symbol-result-check">{symbol === row.code && <Check size={15} />}</span>
            </button>
          ))}
          {!matches.length && <p className="symbol-empty" role="status">Không tìm thấy mã phù hợp.</p>}
        </div>
      </dialog>
    </>
  );
}
