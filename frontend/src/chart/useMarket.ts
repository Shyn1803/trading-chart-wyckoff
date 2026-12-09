import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { Snapshot, SymbolCode } from "../lib/types";

export function useMarket(
  symbol: SymbolCode,
  timeframe: string,
  strategy: "legacy" | "retest-v2" = "legacy",
) {
  const query = strategy === "legacy" ? "" : `&strategy=${strategy}`;
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [connected, setConnected] = useState(false);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    let dead = false,
      ws: WebSocket | undefined,
      retry: ReturnType<typeof setTimeout> | undefined;
    const abort = new AbortController();
    setSnapshot(null);
    setLoading(true);
    setError("");
    setConnected(false);
    const accept = (data: Snapshot) => {
      if (
        !dead &&
        data.symbol === symbol &&
        data.timeframe === timeframe &&
        (data.strategy ?? "legacy") === strategy
      ) {
        setSnapshot(data);
        setLoading(false);
        setError("");
      }
    };
    api<Snapshot>(`/chart?symbol=${symbol}&timeframe=${timeframe}${query}`, {
      signal: abort.signal,
    })
      .then(accept)
      .catch((e) => {
        if (!dead) {
          setError(e.message);
          setLoading(false);
        }
      });
    const connect = () => {
      if (dead) return;
      ws = new WebSocket(
        `${location.protocol === "https:" ? "wss:" : "ws:"}//${location.host}/api/stream?symbol=${symbol}&timeframe=${timeframe}${query}`,
      );
      ws.onopen = () => {
        if (!dead) setConnected(true);
      };
      ws.onmessage = (e) => {
        try {
          accept(JSON.parse(e.data));
        } catch {
          if (!dead) setError("Không đọc được cập nhật nguồn giá");
        }
      };
      ws.onerror = () => ws?.close();
      ws.onclose = () => {
        if (!dead) {
          setConnected(false);
          retry = setTimeout(connect, 3000);
        }
      };
    };
    connect();
    return () => {
      dead = true;
      abort.abort();
      clearTimeout(retry);
      ws?.close();
    };
  }, [symbol, timeframe, strategy, query, revision]);
  return {
    snapshot:
      snapshot?.symbol === symbol &&
      snapshot.timeframe === timeframe &&
      (snapshot.strategy ?? "legacy") === strategy
        ? snapshot
        : null,
    loading:
      loading ||
      (!!snapshot &&
        (snapshot.symbol !== symbol ||
          snapshot.timeframe !== timeframe ||
          (snapshot.strategy ?? "legacy") !== strategy)),
    error,
    connected,
    retry: () => setRevision((r) => r + 1),
  };
}
