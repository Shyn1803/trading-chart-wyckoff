import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { Snapshot, SymbolCode } from "../lib/types";

export function useMarket(symbol: SymbolCode, timeframe: string) {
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
      if (!dead && data.symbol === symbol && data.timeframe === timeframe) {
        setSnapshot(data);
        setLoading(false);
        setError("");
      }
    };
    api<Snapshot>(`/chart?symbol=${symbol}&timeframe=${timeframe}`, {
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
        `${location.protocol === "https:" ? "wss:" : "ws:"}//${location.host}/api/stream?symbol=${symbol}&timeframe=${timeframe}`,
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
  }, [symbol, timeframe, revision]);
  return {
    snapshot:
      snapshot?.symbol === symbol && snapshot.timeframe === timeframe
        ? snapshot
        : null,
    loading:
      loading ||
      (!!snapshot &&
        (snapshot.symbol !== symbol || snapshot.timeframe !== timeframe)),
    error,
    connected,
    retry: () => setRevision((r) => r + 1),
  };
}
