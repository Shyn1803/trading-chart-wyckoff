import { useEffect, useRef, useState } from "react";
import { Bell, BellRing, Plus, Trash2 } from "lucide-react";
import { api } from "../lib/api";
import type { PriceAlert, SymbolCode } from "../lib/types";
import { date, price } from "../lib/format";

export function AlertsPanel({
  symbol,
  lastPrice,
  onToast,
  onCount,
  source,
  prefill,
  onPrefillConsumed,
}: {
  symbol: SymbolCode;
  lastPrice: number;
  onToast: (s: string) => void;
  onCount: (n: number) => void;
  source: string;
  prefill: { price: number } | null;
  onPrefillConsumed: () => void;
}) {
  const [alerts, setAlerts] = useState<PriceAlert[]>([]),
    [level, setLevel] = useState(""),
    [condition, setCondition] = useState("above"),
    [busy, setBusy] = useState(false);
  const priceInput = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (!prefill) return;
    setLevel(String(prefill.price));
    priceInput.current?.focus();
    onPrefillConsumed();
  }, [prefill, onPrefillConsumed]);
  useEffect(() => {
    let dead = false;
    const load = () =>
      api<PriceAlert[]>("/alerts")
        .then((a) => {
          if (!dead) {
            setAlerts(a);
            onCount(a.filter((x) => !x.triggered).length);
          }
        })
        .catch(() => {});
    load();
    const id = setInterval(load, 10000);
    return () => {
      dead = true;
      clearInterval(id);
    };
  }, [onCount]);
  async function add(e: React.FormEvent) {
    e.preventDefault();
    if (!Number.isFinite(Number(level)) || Number(level) <= 0) return;
    setBusy(true);
    try {
      const item = await api<PriceAlert>("/alerts", {
        method: "POST",
        body: JSON.stringify({
          symbol,
          source,
          price: Number(level),
          condition,
          note: "",
        }),
      });
      setAlerts((a) => [item, ...a.filter((alert) => alert.id !== item.id)]);
      onCount(alerts.filter((a) => !a.triggered).length + 1);
      setLevel("");
      onToast("Đã tạo cảnh báo giá · backend theo dõi mỗi 10 giây");
    } catch (e) {
      onToast((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function remove(id: string) {
    try {
      await api("/alerts/" + id, { method: "DELETE" });
      const next = alerts.filter((a) => a.id !== id);
      setAlerts(next);
      onCount(next.filter((a) => !a.triggered).length);
    } catch (e) {
      onToast((e as Error).message);
    }
  }
  return (
    <div className="alerts-panel">
      <form className="alert-form" onSubmit={add}>
        <Bell size={16} />
        <b>Cảnh báo {symbol === "BTCUSDT" ? "BTC" : "Gold"}</b>
        <select
          aria-label="Điều kiện cảnh báo"
          value={condition}
          onChange={(e) => setCondition(e.target.value)}
        >
          <option value="above">Giá lớn hơn hoặc bằng</option>
          <option value="below">Giá nhỏ hơn hoặc bằng</option>
        </select>
        <input
          ref={priceInput}
          aria-label="Giá cảnh báo"
          placeholder={price(lastPrice)}
          type="number"
          step="any"
          min="0.01"
          required
          value={level}
          onChange={(e) => setLevel(e.target.value)}
        />
        <button className="primary-button" disabled={busy}>
          <Plus size={14} />
          Tạo cảnh báo
        </button>
      </form>
      <div className="alert-list">
        {alerts.length ? (
          alerts.map((a) => (
            <div className="alert-item" key={a.id}>
              {a.triggered ? (
                <BellRing size={16} className="bullish" />
              ) : (
                <Bell size={16} />
              )}
              <b>
                {a.symbol}
                <small className="muted"> · {a.source}</small>
              </b>
              <span>
                {a.condition === "above" ? "≥" : "≤"}{" "}
                <span className="mono">{price(a.price)}</span>
              </span>
              <span className={a.triggered ? "bullish" : "muted"}>
                {a.triggered
                  ? `Đã kích hoạt · ${date(a.triggered)}`
                  : "Đang theo dõi"}
              </span>
              <button
                className="icon-button"
                aria-label={`Xóa cảnh báo ${a.id}`}
                onClick={() => remove(a.id)}
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))
        ) : (
          <div className="empty-inline">
            Chưa có cảnh báo. Thêm một mức giá để backend theo dõi cả khi đóng
            tab.
          </div>
        )}
      </div>
    </div>
  );
}
