import { useEffect, useRef } from "react";
import { readStorage, writeStorage } from "../lib/api";
import { price } from "../lib/format";
import { playEntrySound, sendBrowserNotification } from "../lib/notifications";
import { getInstrument, type Plan } from "../lib/types";

const STORAGE_KEY = "wyckoff:seen-entries";
const MAX_SEEN = 300;

function readSeenIds(): Set<string> {
  const saved = readStorage<unknown>(STORAGE_KEY, []);
  return new Set(
    Array.isArray(saved) ? saved.filter((x): x is string => typeof x === "string") : [],
  );
}

export function isNewlyEnteredPlan(
  plan: Plan,
  seenIds: ReadonlySet<string>,
  latestBarTime: number | null,
): boolean {
  if (
    !plan.eligible ||
    plan.manual ||
    plan.status === "manual" ||
    plan.strategy === "candle-pattern"
  ) {
    return false;
  }
  const entryTime = plan.reference_outcome?.entry_time ?? null;
  if (entryTime === null || seenIds.has(plan.id)) {
    return false;
  }
  if (plan.status === "tracking") return true;
  // Trường hợp nến live vừa mở đã quét SL/TP1 trong cùng nhịp 1s
  return latestBarTime !== null && entryTime >= latestBarTime;
}

export function formatEntryAlertText(plan: Plan): string {
  const dec = getInstrument(plan.symbol).decimals;
  const side = plan.direction === "BUY" ? "BUY" : "SHORT";
  const tp1 = plan.targets[0];
  const tpTxt = tp1 !== undefined ? ` · TP1 ${price(tp1, dec)}` : "";
  return `Vào lệnh ${side} ${plan.symbol} (${plan.timeframe.toUpperCase()}) @ ${price(plan.entry, dec)} · SL ${price(plan.stop, dec)}${tpTxt} · ${plan.setup}`;
}

export function useEntryNotifications({
  plans,
  snapshotKey,
  latestBarTime,
  paused = false,
  enabled = true,
  soundEnabled = true,
  onEntry,
}: {
  plans: Plan[];
  snapshotKey: string;
  latestBarTime: number | null;
  paused?: boolean;
  enabled?: boolean;
  soundEnabled?: boolean;
  onEntry: (plan: Plan, message: string) => void;
}) {
  const seen = useRef<Set<string>>(readSeenIds());
  const seededKey = useRef<string>("");
  const latestHandler = useRef(onEntry);
  latestHandler.current = onEntry;

  useEffect(() => {
    if (paused) {
      seededKey.current = "";
      return;
    }
    if (!snapshotKey || latestBarTime === null) return;

    // Nạp lần đầu của mỗi mã/khung: chỉ ghi nhận các lệnh đã vào trước đó để tránh báo lại lịch sử.
    if (seededKey.current !== snapshotKey) {
      let changed = false;
      for (const p of plans) {
        if (p.reference_outcome?.entry_time != null && !seen.current.has(p.id)) {
          seen.current.add(p.id);
          changed = true;
        }
      }
      if (changed) {
        writeStorage(STORAGE_KEY, [...seen.current].slice(-MAX_SEEN));
      }
      seededKey.current = snapshotKey;
      return;
    }

    const fresh = plans.filter((p) =>
      isNewlyEnteredPlan(p, seen.current, latestBarTime),
    );
    if (!fresh.length) return;

    for (const p of plans) {
      if (p.reference_outcome?.entry_time != null) {
        seen.current.add(p.id);
      }
    }
    writeStorage(STORAGE_KEY, [...seen.current].slice(-MAX_SEEN));

    if (!enabled) return;

    // Ưu tiên thông báo lệnh mới nhất vừa mở
    const latest = fresh.reduce((a, b) =>
      (b.reference_outcome?.entry_time ?? 0) >= (a.reference_outcome?.entry_time ?? 0)
        ? b
        : a,
    );
    const message = formatEntryAlertText(latest);
    latestHandler.current(latest, message);

    if (soundEnabled) {
      void playEntrySound(latest.direction === "BUY" ? "buy" : "short");
    }

    const dec = getInstrument(latest.symbol).decimals;
    sendBrowserNotification(
      `Vào lệnh ${latest.direction} · ${latest.symbol} ${latest.timeframe.toUpperCase()}`,
      `Entry ${price(latest.entry, dec)} · SL ${price(latest.stop, dec)}${
        latest.targets[0] !== undefined
          ? ` · TP1 ${price(latest.targets[0], dec)}`
          : ""
      }\n${latest.setup}`,
      latest.id,
      () => latestHandler.current(latest, message),
    );
  }, [plans, snapshotKey, latestBarTime, paused, enabled, soundEnabled]);
}
