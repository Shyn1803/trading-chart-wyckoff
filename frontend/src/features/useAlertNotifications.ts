import { useEffect, useRef } from "react";
import { api, readStorage, writeStorage } from "../lib/api";
import { price } from "../lib/format";
import { playEntrySound, sendBrowserNotification } from "../lib/notifications";
import type { PriceAlert } from "../lib/types";

export function useAlertNotifications(
  onToast: (text: string) => void,
  onCount: (count: number) => void,
  paused = false,
  soundEnabled = true,
) {
  const seen = useRef<Set<string>>(
    new Set(
      Array.isArray(readStorage("wyckoff:seen-alerts", []))
        ? readStorage<string[]>("wyckoff:seen-alerts", [])
        : [],
    ),
  );
  useEffect(() => {
    if (paused) return;
    let disposed = false;
    const update = async () => {
      try {
        const alerts = await api<PriceAlert[]>("/alerts");
        if (disposed) return;
        onCount(alerts.filter((a) => !a.triggered).length);
        let triggeredNew = false;
        for (const alert of alerts) {
          if (alert.triggered && !seen.current.has(alert.id)) {
            seen.current.add(alert.id);
            triggeredNew = true;
            const text = `Cảnh báo ${alert.symbol}: giá ${alert.condition === "above" ? "≥" : "≤"} ${price(alert.price)} đã được kích hoạt`;
            onToast(text);
            sendBrowserNotification(`Cảnh báo giá · ${alert.symbol}`, text, alert.id);
          }
        }
        if (triggeredNew && soundEnabled) {
          void playEntrySound("alert");
        }
        writeStorage("wyckoff:seen-alerts", [...seen.current].slice(-200));
      } catch {
        /* Connection status is surfaced by the market connection indicator. */
      }
    };
    update();
    const id = setInterval(update, 5000);
    return () => {
      disposed = true;
      clearInterval(id);
    };
  }, [onToast, onCount, paused, soundEnabled]);
}
