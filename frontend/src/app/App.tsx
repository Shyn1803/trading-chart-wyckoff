import { WorkspaceHeader } from "./WorkspaceHeader";
import { TerminalDialogs } from "./TerminalDialogs";
import { SecondaryChart } from "../chart/SecondaryChart";
import { loadPreferences, type Preferences } from "./preferences";
import { useAlertNotifications } from "../features/useAlertNotifications";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  Bell,
  BookOpen,
  Camera,
  Check,
  ChevronDown,
  Clock3,
  Columns2,
  Expand,
  FlaskConical,
  History,
  Layers3,
  LoaderCircle,
  Maximize2,
  Minus,
  PanelRightClose,
  PanelRightOpen,
  Pause,
  Play,
  Radio,
  RefreshCw,
  SkipForward,
  SlidersHorizontal,
  Target,
  WifiOff,
  X,
} from "lucide-react";
import { createLinkGroup } from "openalgo-charts";
import { ChartPane, type ChartHandle } from "../chart/ChartPane";
import { useMarket } from "../chart/useMarket";
import { AnalysisPanel } from "../features/AnalysisPanel";
import { AlertsPanel } from "../features/AlertsPanel";
import { ResearchPanel } from "../features/ResearchPanel";
import { SignalTable } from "../features/SignalTable";
import { tradeMarkers } from "../lib/planLifecycle";
import { api, readStorage, writeStorage } from "../lib/api";
import { date, price, sourceLabel } from "../lib/format";
import {
  TIMEFRAMES,
  type Analysis,
  type Context,
  type Plan,
  type Snapshot,
} from "../lib/types";

type Tab = "signals" | "research" | "history" | "alerts";

export default function App() {
  const [prefs, setPrefs] = useState<Preferences>(loadPreferences);
  const { symbol, timeframe, theme, split, panel, layers, strategy } = prefs;
  const strategyQuery = strategy === "legacy" ? "" : `&strategy=${strategy}`;
  const setPref = <K extends keyof Preferences>(
    key: K,
    value: Preferences[K],
  ) => setPrefs((p) => ({ ...p, [key]: value }));
  const live = useMarket(symbol, timeframe, strategy);
  const [tab, setTab] = useState<Tab>("signals"),
    [bottomOpen, setBottomOpen] = useState(true);
  const [selectedId, setSelectedId] = useState<string | null>(null),
    [selectedEvent, setSelectedEvent] = useState<string | null>(null);
  const [pinnedPlan, setPinnedPlan] = useState<Plan | null>(null);
  const [computedReplayIndex, setComputedReplayIndex] = useState<number | null>(
    null,
  );
  const [drafts, setDrafts] = useState<Record<string, Plan>>(() =>
    readStorage("wyckoff:drafts", {}),
  );
  const [contexts, setContexts] = useState<Context[]>([]),
    [history, setHistory] = useState<Plan[]>([]);
  const [toast, setToast] = useState(""),
    [settings, setSettings] = useState(false),
    [sourceOpen, setSourceOpen] = useState(false);
  const [alertCount, setAlertCount] = useState(0),
    [clock, setClock] = useState(new Date()),
    [chartRevision, setChartRevision] = useState(0);
  const chart = useRef<ChartHandle>(null),
    second = useRef<ChartHandle>(null);
  const focusedSelection = useRef("");
  const older = useRef<CandlePage>({
    key: "",
    bars: [],
    busy: false,
    exhausted: false,
  });
  const [olderRevision, setOlderRevision] = useState(0);
  const [frozen, setFrozen] = useState<Snapshot | null>(null),
    [replayIndex, setReplayIndex] = useState(300),
    [playing, setPlaying] = useState(false),
    [speed, setSpeed] = useState(1),
    [replaySnapshot, setReplaySnapshot] = useState<Snapshot | null>(null),
    [replayBusy, setReplayBusy] = useState(false);
  const replay = !!frozen;
  const showToast = useCallback((s: string) => setToast(s), []);
  const onCount = useCallback((n: number) => setAlertCount(n), []);
  useAlertNotifications(showToast, onCount, replay);
  useEffect(() => {
    writeStorage("wyckoff:preferences", prefs);
    document.documentElement.dataset.theme = theme;
  }, [prefs, theme]);
  useEffect(() => writeStorage("wyckoff:drafts", drafts), [drafts]);
  useEffect(() => {
    if (!toast) return;
    const id = setTimeout(() => setToast(""), 5000);
    return () => clearTimeout(id);
  }, [toast]);
  useEffect(() => {
    const id = setInterval(() => setClock(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  useEffect(() => {
    if (
      !pinnedPlan ||
      pinnedPlan.symbol !== symbol ||
      pinnedPlan.timeframe !== timeframe ||
      (pinnedPlan.strategy ?? "legacy") !== strategy
    ) {
      setSelectedId(null);
      setSelectedEvent(null);
      setPinnedPlan(null);
    }
    setFrozen(null);
    setReplaySnapshot(null);
    setPlaying(false);
    older.current = {
      key: `${symbol}:${timeframe}:${strategy}`,
      bars: [],
      busy: false,
      exhausted: false,
    };
    setOlderRevision((x) => x + 1);
  }, [symbol, timeframe, strategy]);
  useEffect(() => {
    let dead = false;
    setContexts([]);
    if (replay) return;
    const refresh = () =>
      api<Context[]>(`/context?symbol=${symbol}${strategyQuery}`)
        .then((c) => {
          if (!dead) setContexts(c);
        })
        .catch(() => {});
    refresh();
    const id = setInterval(refresh, 60000);
    return () => {
      dead = true;
      clearInterval(id);
    };
  }, [symbol, replay, strategyQuery]);
  useEffect(() => {
    let dead = false;
    setHistory([]);
    const refresh = () =>
      api<Plan[]>(`/signals?symbol=${symbol}${strategyQuery}`)
        .then((p) => {
          if (!dead) setHistory(p);
        })
        .catch(() => {});
    refresh();
    const id = setInterval(refresh, 15000);
    return () => {
      dead = true;
      clearInterval(id);
    };
  }, [symbol, strategyQuery]);
  useEffect(() => {
    if (!frozen) return;
    const abort = new AbortController();
    setReplayBusy(true);
    api<Analysis>("/replay", {
      method: "POST",
      signal: abort.signal,
      body: JSON.stringify({
        symbol: frozen.symbol,
        timeframe: frozen.timeframe,
        source: frozen.source,
        strategy: frozen.strategy ?? "legacy",
        bars: frozen.bars,
        index: replayIndex,
      }),
    })
      .then((analysis) => {
        if (abort.signal.aborted) return;
        setReplaySnapshot({
          ...frozen,
          bars: frozen.bars.slice(0, replayIndex),
          analysis,
          replay: true,
          status: "historical",
        });
        setComputedReplayIndex(replayIndex);
        setReplayBusy(false);
      })
      .catch((e) => {
        if (!abort.signal.aborted) {
          setReplayBusy(false);
          setPlaying(false);
          showToast(e.message);
        }
      });
    return () => abort.abort();
  }, [frozen, replayIndex, showToast]);
  useEffect(() => {
    if (!playing || !frozen || replayBusy) return;
    const id = setTimeout(
      () =>
        setReplayIndex((i) => {
          if (i >= frozen.bars.length) {
            setPlaying(false);
            return i;
          }
          return i + 1;
        }),
      1000 / speed,
    );
    return () => clearTimeout(id);
  }, [playing, frozen, replayIndex, speed, replayBusy]);
  const snapshot = replay
    ? computedReplayIndex === replayIndex
      ? replaySnapshot
      : null
    : live.snapshot;
  const analysis = snapshot?.analysis ?? null;
  const plans = (analysis?.plans ?? []).filter(
    (p) => p.score >= prefs.minScore,
  );
  const original = selectedId
    ? (analysis?.plans.find((p) => p.id === selectedId) ??
      (!replay &&
      pinnedPlan?.id === selectedId &&
      pinnedPlan.symbol === symbol &&
      pinnedPlan.timeframe === timeframe &&
      pinnedPlan.source === snapshot?.source &&
      (pinnedPlan.strategy ?? "legacy") === strategy
        ? pinnedPlan
        : null))
    : ([...plans]
        .reverse()
        .find((p) => ["confirmed", "tracking"].includes(p.status)) ??
      [...plans].reverse().find((p) => p.eligible) ??
      plans.at(-1) ??
      null);
  const selectedPlan = original
    ? !replay && drafts[original.id]
      ? {
          ...drafts[original.id],
          status: "manual",
          reason:
            "Kịch bản chỉnh tay · chưa đánh giá lại kết quả theo giá tham chiếu",
          eligible: false,
        }
      : original
    : null;
  const event =
    analysis?.events.find((e) => e.id === selectedEvent) ??
    analysis?.events.find((e) => e.id === selectedPlan?.event_id) ??
    null;
  useEffect(() => {
    if (!selectedId || !original || !snapshot) return;
    const key = `${snapshot.source}:${snapshot.symbol}:${snapshot.timeframe}:${selectedId}`;
    if (focusedSelection.current === key) return;
    focusedSelection.current = key;
    if (snapshot.bars.length && original.time < snapshot.bars[0].time) {
      showToast(
        "Kế hoạch lịch sử đang chọn nằm trước cửa sổ nến đã tải; mức giá vẫn hiển thị, nhãn sự kiện chưa có trong cửa sổ này",
      );
    } else chart.current?.focus(original.time);
  }, [selectedId, original, snapshot, showToast]);
  const last = snapshot?.bars.at(-1),
    previous = snapshot?.bars.at(-2);
  const change =
    last && previous
      ? ((last.close - previous.close) / previous.close) * 100
      : 0;
  const liveStatus =
    live.connected && live.snapshot?.status === "live" && !replay;
  const selectPlan = (p: Plan) => {
    if (snapshot && p.source !== snapshot.source) {
      showToast(
        "Kế hoạch thuộc nguồn khác; hãy chọn cùng nhà cung cấp để xem trên chart",
      );
      return;
    }
    setPinnedPlan(p);
    if (p.timeframe !== timeframe) setPref("timeframe", p.timeframe);
    setSelectedId(p.id);
    setSelectedEvent(p.event_id);
    chart.current?.focus(p.time);
  };
  const selectEvent = (id: string) => {
    setPinnedPlan(null);
    setSelectedEvent(id);
    const p = plans.find((p) => p.event_id === id);
    if (p) setSelectedId(p.id);
  };
  const currentOpen = (analysis?.plans ?? []).filter(
    (p) => p.eligible && p.status === "tracking",
  );
  const currentPending = (analysis?.plans ?? []).filter(
    (p) => p.eligible && p.status === "confirmed",
  );
  const newestCurrent = currentOpen.at(-1) ?? currentPending.at(-1);
  const stateAvailable =
    !!snapshot && !!analysis && snapshot.status !== "unavailable";
  const displayMarkerPlans = plans.filter((p) => p.id !== selectedPlan?.id);
  if (selectedPlan) displayMarkerPlans.push(selectedPlan);
  const focusTime = (time: number) => {
    if (!chart.current?.focus(time))
      showToast(
        "Nến này chưa có trong cửa sổ dữ liệu đã tải. Hãy tải thêm lịch sử hoặc chọn đúng khung thời gian.",
      );
  };
  const editPlan = (field: string, value: number) => {
    if (!selectedPlan || !Number.isFinite(value)) return;
    const next = {
      ...selectedPlan,
      targets: [...selectedPlan.targets],
      manual: true,
    };
    if (field === "entry") {
      const delta = value - next.entry;
      next.entry = value;
      next.entry_low += delta;
      next.entry_high += delta;
    } else if (field === "stop") next.stop = value;
    else if (field.startsWith("target"))
      next.targets[Number(field.slice(6))] = value;
    const sign = next.direction === "BUY" ? 1 : -1;
    if (
      (next.entry - next.stop) * sign <= 0 ||
      next.targets.some(
        (t, i) =>
          (t - next.entry) * sign <= 0 ||
          (i > 0 && (t - next.targets[i - 1]) * sign < 0),
      )
    )
      return;
    next.rr =
      ((next.targets[0] - next.entry) * sign) /
      Math.abs(next.entry - next.stop);
    setDrafts((d) => ({ ...d, [next.id]: next }));
  };
  const resetPlan = () => {
    if (!original) return;
    setDrafts((d) => {
      const next = { ...d };
      delete next[original.id];
      return next;
    });
  };
  const toggleReplay = () => {
    if (replay) {
      setFrozen(null);
      setReplaySnapshot(null);
      setPlaying(false);
      return;
    }
    if (!live.snapshot?.bars.length) {
      showToast("Cần dữ liệu lịch sử để mở replay");
      return;
    }
    const closed = live.snapshot.bars.filter((b) => b.closed);
    if (closed.length < 25) {
      showToast("Cần ít nhất 25 nến đã đóng để replay");
      return;
    }
    setFrozen({ ...structuredClone(live.snapshot), bars: closed });
    setReplaySnapshot(null);
    setComputedReplayIndex(null);
    setPinnedPlan(null);
    setTab("signals");
    setToast("");
    setSourceOpen(false);
    setReplayIndex(Math.max(25, closed.length - 120));
    setSelectedId(null);
    setSelectedEvent(null);
    setPlaying(false);
  };
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      if (target.matches("input,textarea,select") || target.isContentEditable)
        return;
      if (e.key === "Escape") {
        setSettings(false);
        setSourceOpen(false);
      }
      if (e.key === "r" && !e.ctrlKey && !e.metaKey) {
        e.preventDefault();
        toggleReplay();
      }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });
  useEffect(() => {
    if (!split || replay) return;
    const a = chart.current?.getChart(),
      b = second.current?.getChart();
    if (!a || !b) return;
    const group = createLinkGroup({
      crosshair: true,
      viewport: false,
      symbol: false,
      interval: false,
    });
    group.add(a);
    group.add(b);
    return () => group.destroy();
  }, [split, replay, chartRevision, symbol, timeframe]);
  async function loadOlder() {
    const state = older.current,
      current = live.snapshot;
    if (!current || state.busy || state.exhausted || replay) return;
    state.busy = true;
    const first = state.bars[0]?.time ?? current.bars[0]?.time;
    if (!first) {
      state.busy = false;
      return;
    }
    try {
      const page = await api<Snapshot>(
        `/chart?symbol=${symbol}&timeframe=${timeframe}&end=${first}${strategyQuery}`,
      );
      if (older.current !== state) return;
      if (
        page.source !== current.source ||
        page.status === "unavailable" ||
        page.status === "stale"
      ) {
        showToast("Không tải được lịch sử cùng nguồn");
        return;
      }
      const earlier = page.bars.filter((b) => b.time < first);
      state.bars = [...earlier, ...state.bars].slice(-5000);
      state.exhausted = earlier.length === 0 || state.bars.length >= 5000;
      setOlderRevision((r) => r + 1);
    } catch (e) {
      showToast((e as Error).message);
    } finally {
      state.busy = false;
    }
  }
  const combinedBars = (() => {
    void olderRevision;
    if (!snapshot) return [];
    if (replay) return snapshot.bars;
    const key = `${symbol}:${timeframe}:${strategy}`;
    if (older.current.key !== key) return snapshot.bars;
    return [
      ...older.current.bars.filter((b) => b.time < snapshot.bars[0]?.time),
      ...snapshot.bars,
    ];
  })();
  const primaryProps = {
    source: snapshot?.source ?? frozen?.source ?? "pending",
    symbol,
    timeframe,
    bars: combinedBars,
    analysis,
    layers,
    plan: selectedPlan,
    markerPlans: displayMarkerPlans,
    selectedEvent,
    theme,
    replay,
    onEvent: selectEvent,
    onEditPlan: editPlan,
    onLoadOlder: loadOlder,
    onReady: () => setChartRevision((r) => r + 1),
  };
  return (
    <div className={`app ${!panel ? "panel-hidden" : ""}`}>
      <WorkspaceHeader
        symbol={symbol}
        timeframe={timeframe}
        theme={theme}
        snapshot={snapshot}
        analysis={analysis}
        last={last}
        change={change}
        liveStatus={liveStatus}
        replay={replay}
        setPref={setPref}
        setSourceOpen={setSourceOpen}
        setSettings={setSettings}
      />
      <main className="workspace">
        <section className="chart-column">
          <div className="chart-toolbar">
            <div
              className="timeframes"
              role="group"
              aria-label="Khung thời gian"
            >
              {TIMEFRAMES.map((tf) => (
                <button
                  key={tf}
                  className={timeframe === tf ? "active" : ""}
                  onClick={() => setPref("timeframe", tf)}
                  data-testid={`timeframe-${tf}`}
                >
                  {tf.toUpperCase()}
                </button>
              ))}
            </div>
            <span className="toolbar-divider" />
            <button
              className="tool-button"
              onClick={() => chart.current?.indicators()}
              title="Thêm indicator"
            >
              <Activity size={15} />
              <span>Indicators</span>
            </button>
            <details className="layers-menu">
              <summary className="tool-button">
                <Layers3 size={15} />
                <span>Lớp phân tích</span>
                <ChevronDown size={11} />
              </summary>
              <div className="popover">
                {(
                  [
                    ["ranges", "Trading range"],
                    ["events", "Sự kiện Wyckoff"],
                    ["swings", "Swing đã xác nhận"],
                    ["plans", "Entry / SL / TP"],
                  ] as const
                ).map(([key, label]) => (
                  <label key={key}>
                    <input
                      type="checkbox"
                      checked={layers[key]}
                      onChange={() =>
                        setPref("layers", { ...layers, [key]: !layers[key] })
                      }
                    />
                    <span>{label}</span>
                    <Check size={12} />
                  </label>
                ))}
              </div>
            </details>
            <button
              className={`tool-button ${replay ? "active" : ""}`}
              onClick={toggleReplay}
              data-testid="toggle-replay"
            >
              <History size={14} />
              <span>Replay</span>
            </button>
            <div className="toolbar-spacer" />
            <select
              aria-label="Thuật toán"
              value={strategy}
              disabled={replay}
              onChange={(e) =>
                setPref("strategy", e.target.value as Preferences["strategy"])
              }
            >
              <option value="legacy">V1 · hiện tại</option>
              <option value="retest-v2">V2 · retest thử nghiệm</option>
            </select>
            <button
              className={`icon-button ${split ? "active" : ""}`}
              title="Hai chart đồng bộ crosshair"
              aria-label="Bố cục hai chart"
              disabled={replay}
              onClick={() => setPref("split", !split)}
            >
              <Columns2 size={15} />
            </button>
            <button
              className="icon-button"
              title="Về vùng giá mới nhất"
              aria-label="Về vùng giá mới nhất"
              onClick={() => chart.current?.fit()}
            >
              <Maximize2 size={15} />
            </button>
            <button
              className="icon-button"
              title="Lưu ảnh chart"
              aria-label="Lưu ảnh chart"
              onClick={() => chart.current?.capture()}
            >
              <Camera size={15} />
            </button>
            <button
              className="icon-button"
              title="Ẩn / hiện phân tích"
              aria-label="Ẩn hiện phân tích"
              onClick={() => setPref("panel", !panel)}
            >
              {panel ? (
                <PanelRightClose size={15} />
              ) : (
                <PanelRightOpen size={15} />
              )}
            </button>
          </div>
          {strategy === "retest-v2" && (
            <div className="replay-bar" role="status" data-testid="v2-notice">
              V2 thử nghiệm · Retest cùng xu hướng · Vào open nến kế tiếp · Chưa
              đạt kiểm định lợi nhuận đa khung
            </div>
          )}
          {replay && (
            <div className="replay-bar">
              <span className="replay-badge">
                <History size={13} />
                BAR REPLAY
              </span>
              <button
                className="icon-button"
                aria-label={playing ? "Tạm dừng replay" : "Phát replay"}
                onClick={() => setPlaying(!playing)}
                disabled={replayBusy}
              >
                {playing ? <Pause size={15} /> : <Play size={15} />}
              </button>
              <button
                className="icon-button"
                aria-label="Nến tiếp theo"
                onClick={() =>
                  setReplayIndex((i) => Math.min(frozen!.bars.length, i + 1))
                }
                disabled={replayBusy}
              >
                <SkipForward size={15} />
              </button>
              <select
                aria-label="Tốc độ replay"
                value={speed}
                onChange={(e) => setSpeed(Number(e.target.value))}
              >
                {[1, 2, 4].map((n) => (
                  <option key={n} value={n}>
                    {n}×
                  </option>
                ))}
              </select>
              <input
                aria-label="Vị trí replay"
                type="range"
                min="25"
                max={frozen!.bars.length}
                value={replayIndex}
                onChange={(e) => {
                  setPlaying(false);
                  setReplayIndex(Number(e.target.value));
                }}
              />
              <span className="mono tiny">
                {last ? date(last.time) : "Đang tính…"} · {replayIndex}/
                {frozen!.bars.length}
              </span>
              <button className="text-button" onClick={toggleReplay}>
                <Radio size={12} />
                Về live
              </button>
            </div>
          )}
          <div className="signal-context-bar" data-testid="current-plan-state">
            {!stateAvailable ? (
              <span>
                <i className="status-dot" />
                {snapshot?.status === "unavailable" || live.error
                  ? "Không có dữ liệu để đánh giá trạng thái"
                  : "Đang tải dữ liệu · chưa đánh giá trạng thái"}
              </span>
            ) : (
              <>
                <span>
                  <i
                    className={`status-dot ${replay || snapshot.status === "live" ? "green" : ""}`}
                  />
                  {replay
                    ? "Tại mốc replay"
                    : snapshot.status === "live"
                      ? "Hiện tại"
                      : "Trạng thái cuối · nguồn chậm"}
                  : <b>{currentOpen.length} đang mở</b> ·{" "}
                  <b>{currentPending.length} chờ vào</b>
                </span>
                {newestCurrent ? (
                  <button
                    className="text-button"
                    onClick={() => selectPlan(newestCurrent)}
                  >
                    Xem kế hoạch hiện tại
                  </button>
                ) : (
                  <span>Chưa có kế hoạch đủ điều kiện đang hoạt động</span>
                )}
                <span className="reference-policy">
                  Cửa sổ đã tải · mọi điểm số · các kịch bản độc lập
                </span>
              </>
            )}
          </div>
          <div className={`charts ${split && !replay ? "split" : ""}`}>
            <div className="primary-chart-wrap">
              <div className="chart-caption">
                <span
                  className={`small-asset ${symbol === "BTCUSDT" ? "bitcoin" : "gold"}`}
                >
                  {symbol === "BTCUSDT" ? "₿" : "Au"}
                </span>
                <b>
                  {symbol === "BTCUSDT"
                    ? "Bitcoin / TetherUS"
                    : "Gold / US Dollar"}
                </b>
                <span>
                  · {timeframe.toUpperCase()} ·{" "}
                  {sourceLabel[snapshot?.source ?? ""] ?? "Đang kết nối"}
                </span>
                <span className="ohlc mono">
                  O <b>{price(last?.open)}</b> H <b>{price(last?.high)}</b> L{" "}
                  <b>{price(last?.low)}</b> C{" "}
                  <b className={change >= 0 ? "bullish" : "bearish"}>
                    {price(last?.close)}
                  </b>
                </span>
              </div>
              <ChartPane ref={chart} {...primaryProps} />
              <div
                className="trade-legend"
                aria-label="Chú giải điểm vào thoát"
              >
                <span className="tone-entry">▲ B / S</span>
                <span className="tone-profit">◆ TP1</span>
                <span className="tone-loss">◆ SL</span>
                <span className="tone-warning">XL / XS · W · ?</span>
                <span data-testid="trade-marker-count">
                  {tradeMarkers(displayMarkerPlans).length} điểm tham chiếu
                </span>
              </div>
              <div className="chart-watermark">
                {symbol === "BTCUSDT" ? "BTCUSDT" : "XAUUSD"}
                <span>{timeframe.toUpperCase()} · WYCKOFF DESK</span>
              </div>
              {live.loading && !snapshot && (
                <div className="chart-loading">
                  <LoaderCircle className="spin" size={25} />
                  <b>Đang kết nối thị trường</b>
                  <span>Tải nến thật và phân tích cấu trúc…</span>
                </div>
              )}
              {(live.error || snapshot?.status === "unavailable") && (
                <div className="feed-error">
                  <WifiOff size={22} />
                  <b>Chưa kết nối được nguồn giá</b>
                  <p>{snapshot?.error ?? live.error}</p>
                  <button className="secondary-button" onClick={live.retry}>
                    <RefreshCw size={13} />
                    Thử lại
                  </button>
                </div>
              )}
              {snapshot?.status === "stale" && (
                <div className="stale-banner">
                  <WifiOff size={12} />
                  Dữ liệu lưu cục bộ · đang mất kết nối · gợi ý mới tạm dừng
                </div>
              )}
            </div>
            {split && !replay && (
              <SecondaryChart
                ref={second}
                symbol={symbol}
                strategy={strategy}
                timeframe={timeframe === "1h" ? "4h" : "1h"}
                theme={theme}
                layers={layers}
                onReady={() => setChartRevision((r) => r + 1)}
              />
            )}
          </div>
          <section className={`bottom-panel ${bottomOpen ? "" : "collapsed"}`}>
            <div className="bottom-tabs">
              <button
                className={tab === "signals" ? "active" : ""}
                onClick={() => {
                  setTab("signals");
                  setBottomOpen(true);
                }}
              >
                <Target size={14} />
                Tín hiệu<span className="count-badge">{plans.length}</span>
              </button>
              <button
                disabled={replay}
                className={tab === "research" ? "active" : ""}
                onClick={() => {
                  setTab("research");
                  setBottomOpen(true);
                }}
              >
                <FlaskConical size={14} />
                Strategy Lab
              </button>
              <button
                disabled={replay}
                className={tab === "history" ? "active" : ""}
                onClick={() => {
                  setTab("history");
                  setBottomOpen(true);
                }}
              >
                <BookOpen size={14} />
                Nhật ký
              </button>
              <button
                disabled={replay}
                className={tab === "alerts" ? "active" : ""}
                onClick={() => {
                  setTab("alerts");
                  setBottomOpen(true);
                }}
                data-testid="alerts-tab"
              >
                <Bell size={14} />
                Cảnh báo
                {alertCount > 0 && (
                  <span className="count-badge">{alertCount}</span>
                )}
              </button>
              <div className="toolbar-spacer" />
              {tab === "signals" && (
                <label className="score-filter">
                  <SlidersHorizontal size={12} />
                  <span>Điểm ≥</span>
                  <select
                    aria-label="Lọc điểm tín hiệu"
                    value={prefs.minScore}
                    onChange={(e) =>
                      setPref("minScore", Number(e.target.value))
                    }
                  >
                    {[0, 50, 60, 70, 80].map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              <button
                className="icon-button"
                aria-label="Thu gọn bảng"
                onClick={() => setBottomOpen(!bottomOpen)}
              >
                {bottomOpen ? <Minus size={15} /> : <Expand size={15} />}
              </button>
            </div>
            <div className="bottom-content">
              {tab === "signals" && (
                <SignalTable
                  plans={plans}
                  selected={selectedPlan?.id ?? null}
                  onSelect={selectPlan}
                />
              )}{" "}
              {tab === "research" && (
                <ResearchPanel
                  key={`${symbol}:${timeframe}:${strategy}`}
                  symbol={symbol}
                  strategy={strategy}
                  timeframe={timeframe}
                  minScore={prefs.minScore}
                  onToast={showToast}
                />
              )}{" "}
              {tab === "history" && (
                <SignalTable
                  plans={[...history].sort(
                    (a, b) => a.confirmed_at - b.confirmed_at,
                  )}
                  selected={selectedPlan?.id ?? null}
                  onSelect={selectPlan}
                  history
                />
              )}
              {tab === "alerts" && (
                <AlertsPanel
                  source={
                    snapshot?.source ??
                    (symbol === "BTCUSDT" ? "binance" : "deriv")
                  }
                  symbol={symbol}
                  lastPrice={last?.close ?? 0}
                  onToast={showToast}
                  onCount={onCount}
                />
              )}
            </div>
          </section>
        </section>
        {panel && (
          <AnalysisPanel
            snapshot={snapshot}
            plan={selectedPlan}
            event={event}
            contexts={contexts}
            replay={replay}
            capital={prefs.capital}
            riskPercent={prefs.riskPercent}
            onSelect={selectPlan}
            onReset={resetPlan}
            onToast={showToast}
            onClose={() => setPref("panel", false)}
            onFocus={focusTime}
          />
        )}
      </main>
      <footer className="statusbar">
        <div>
          <span className={`status-dot ${liveStatus ? "green" : ""}`} />
          <span>
            {replay
              ? "Replay · dữ liệu đã đóng băng"
              : liveStatus
                ? "Nguồn giá đang cập nhật"
                : "Đang kết nối lại"}
          </span>
          <span className="status-divider" />
          <span>{snapshot?.bars.length ?? 0} nến</span>
          <span className="status-divider" />
          <span>{analysis?.events.length ?? 0} sự kiện</span>
        </div>
        <div>
          <span>{analysis?.version ?? "wyckoff-rules/1.0.0"}</span>
          <span className="status-divider" />
          <Clock3 size={11} />
          <span className="mono">
            {clock.toLocaleTimeString("en-GB", {
              timeZone: "Asia/Ho_Chi_Minh",
            })}{" "}
            UTC+7
          </span>
          <span className="shortcut-hint">
            R <span>Replay</span>
          </span>
        </div>
      </footer>
      {toast && (
        <div className="toast" role="status">
          <Check size={15} />
          <span>{toast}</span>
          <button
            className="icon-button"
            aria-label="Đóng thông báo"
            onClick={() => setToast("")}
          >
            <X size={13} />
          </button>
        </div>
      )}
      <TerminalDialogs
        prefs={prefs}
        setPref={setPref}
        settings={settings}
        setSettings={setSettings}
        sourceOpen={sourceOpen}
        setSourceOpen={setSourceOpen}
        showToast={showToast}
        symbol={symbol}
        live={replay ? { ...live, snapshot } : live}
      />
    </div>
  );
}

interface CandlePage {
  key: string;
  bars: Snapshot["bars"];
  busy: boolean;
  exhausted: boolean;
}
