import { WorkspaceHeader } from "./WorkspaceHeader";
import { TerminalDialogs } from "./TerminalDialogs";
import { SecondaryChart } from "../chart/SecondaryChart";
import { loadPreferences, type Preferences } from "./preferences";
import { installAudioUnlock } from "../lib/notifications";
import { useAlertNotifications } from "../features/useAlertNotifications";
import { useEntryNotifications } from "../features/useEntryNotifications";
import { useCallback, useEffect, useRef, useState, type CSSProperties } from "react";
import {
  Activity,
  Bell,
  BellRing,
  BookOpen,
  Camera,
  CandlestickChart,
  Check,
  ChevronDown,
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
import { applyPlanEdit } from "../lib/planLifecycle";
import { api, readStorage, writeStorage } from "../lib/api";
import { date } from "../lib/format";
import {
  getInstrument,
  TIMEFRAMES,
  type Analysis,
  type Context,
  type Plan,
  type Snapshot,
} from "../lib/types";

type Tab = "signals" | "candles" | "research" | "history" | "alerts";

export default function App() {
  const [prefs, setPrefs] = useState<Preferences>(loadPreferences);
  const { symbol, timeframe, theme, split, panel, layers } = prefs;
  const gold = true;
  const strategy = "gold-breakout";
  const strategyQuery = `&strategy=${strategy}`;
  const setPref = <K extends keyof Preferences>(
    key: K,
    value: Preferences[K],
  ) => setPrefs((p) => ({ ...p, [key]: value }));
  const live = useMarket(symbol, timeframe, strategy);
  const [tab, setTab] = useState<Tab>("signals"),
    [bottomOpen, setBottomOpen] = useState(true);
  const [signalExportHost, setSignalExportHost] = useState<HTMLSpanElement | null>(null);
  const [panelHeight, setPanelHeight] = useState<number | null>(null);
  const [resizingPanel, setResizingPanel] = useState(false);
  const resizeStart = useRef<{ y: number; height: number } | null>(null);
  const layersMenu = useRef<HTMLDetailsElement>(null);
  const [alertDraft, setAlertDraft] = useState<{ symbol: typeof symbol; price: number } | null>(null);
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
  const [toast, setToast] = useState<{
      message: string;
      tone?: "info" | "buy" | "short";
      plan?: Plan;
    } | null>(null),
    [settings, setSettings] = useState(false),
    [sourceOpen, setSourceOpen] = useState(false);
  const [alertCount, setAlertCount] = useState(0),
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
  const showToast = useCallback(
    (s: string) => setToast(s ? { message: s, tone: "info" } : null),
    [],
  );
  const onCount = useCallback((n: number) => setAlertCount(n), []);
  useAlertNotifications(showToast, onCount, replay, prefs.soundAlerts);
  useEffect(() => installAudioUnlock(), []);
  useEffect(() => {
    writeStorage("wyckoff:preferences", prefs);
    document.documentElement.dataset.theme = theme;
  }, [prefs, theme]);
  useEffect(() => writeStorage("wyckoff:drafts", drafts), [drafts]);
  useEffect(() => {
    const dismissOutside = (event: PointerEvent) => {
      const menu = layersMenu.current;
      if (menu?.open && !event.composedPath().includes(menu)) menu.open = false;
    };
    const dismissOnEscape = (event: KeyboardEvent) => {
      const menu = layersMenu.current;
      if (!menu?.open || event.defaultPrevented || event.key !== "Escape") return;
      event.preventDefault();
      menu.open = false;
      menu.querySelector<HTMLElement>("summary")?.focus();
    };
    document.addEventListener("pointerdown", dismissOutside, true);
    document.addEventListener("keydown", dismissOnEscape);
    return () => {
      document.removeEventListener("pointerdown", dismissOutside, true);
      document.removeEventListener("keydown", dismissOnEscape);
    };
  }, []);
  useEffect(() => {
    const compact = window.matchMedia("(max-width: 920px)");
    const closeMenuOnDesktop = () => {
      if (!compact.matches)
        document.getElementById("chart-tools")?.hidePopover();
    };
    compact.addEventListener("change", closeMenuOnDesktop);
    return () => compact.removeEventListener("change", closeMenuOnDesktop);
  }, []);
  useEffect(() => {
    if (!toast) return;
    const ms = toast.plan ? 9000 : 5000;
    const id = setTimeout(() => setToast(null), ms);
    return () => clearTimeout(id);
  }, [toast]);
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
    (p) => p.score >= (gold ? 60 : prefs.minScore),
  );
  const original = selectedId
    ? (analysis?.plans.find((p) => p.id === selectedId) ??
      analysis?.patterns?.find((p) => p.id === selectedId) ??
      (!replay &&
      pinnedPlan?.id === selectedId &&
      pinnedPlan.symbol === symbol &&
      pinnedPlan.timeframe === timeframe &&
      pinnedPlan.source === snapshot?.source &&
      (pinnedPlan.strategy ?? "legacy") === strategy
        ? pinnedPlan
        : null))
    : null;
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
  const clearSelection = () => {
    focusedSelection.current = "";
    setSelectedId(null);
    setSelectedEvent(null);
    setPinnedPlan(null);
  };
  const selectPlan = (p: Plan, move = true) => {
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
    if (move) chart.current?.focus(p.time);
  };
  const togglePlan = (p: Plan) => {
    if (p.id === selectedId) clearSelection();
    else selectPlan(p);
  };
  const onEntryNotification = useCallback((plan: Plan, message: string) => {
    setToast({
      message,
      tone: plan.direction === "BUY" ? "buy" : "short",
      plan,
    });
  }, []);
  useEntryNotifications({
    plans,
    snapshotKey:
      snapshot && snapshot.source !== "pending"
        ? `${symbol}:${timeframe}:${snapshot.source}`
        : "",
    latestBarTime: last?.time ?? null,
    paused: replay,
    enabled: prefs.entryAlerts,
    soundEnabled: prefs.soundAlerts,
    onEntry: onEntryNotification,
  });
  // Bấm trên chart: mở đúng tab để bảng cuộn tới dòng, không kéo chart đi chỗ khác.
  const revealRow = (p: Plan) => {
    if (snapshot) focusedSelection.current = `${snapshot.source}:${snapshot.symbol}:${snapshot.timeframe}:${p.id}`;
    setTab(p.strategy === "candle-pattern" ? "candles" : "signals");
    setBottomOpen(true);
  };
  const pickPlanOnChart = (p: Plan) => {
    if (p.id === selectedId) return clearSelection();
    revealRow(p);
    selectPlan(p, false);
  };
  const selectEvent = (id: string) => {
    setPinnedPlan(null);
    setSelectedEvent(id);
    const p = plans.find((p) => p.event_id === id) ?? analysis?.patterns?.find((p) => p.id === id);
    if (p) revealRow(p);
    setSelectedId(p?.id ?? null);
  };
  const currentOpen = (analysis?.plans ?? []).filter(
    (p) => p.eligible && p.status === "tracking",
  );
  const currentPending = (analysis?.plans ?? []).filter(
    (p) => p.eligible && p.status === "confirmed",
  );
  const newestCurrent = currentOpen.at(-1) ?? currentPending.at(-1);
  const currentPlanCounts = [
    currentOpen.length ? `${currentOpen.length} đang mở` : "",
    currentPending.length ? `${currentPending.length} chờ vào` : "",
  ]
    .filter(Boolean)
    .join(" · ");
  const planSummary = replay
    ? `Replay · ${currentPlanCounts}`
    : snapshot?.status === "live"
      ? currentPlanCounts
      : `Theo dữ liệu gần nhất · ${currentPlanCounts}`;
  const planSummaryAction = replay
    ? "Xem kế hoạch tại mốc replay"
    : snapshot?.status === "live"
      ? "Xem kế hoạch hiện tại"
      : "Xem kế hoạch gần nhất";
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
  const restorePlan = useCallback((planId: string, draft: Plan | null) => {
    setDrafts((d) => {
      const next = { ...d };
      if (draft) next[planId] = draft;
      else delete next[planId];
      return next;
    });
  }, []);
  const editPlan = (field: string, value: number) => {
    if (!selectedPlan) return;
    const next = applyPlanEdit(selectedPlan, field, value);
    if (!next) return;
    setDrafts((d) => ({ ...d, [next.id]: next }));
  };
  const resetPlan = () => {
    if (!original) return;
    const pid = original.id;
    const prevDraft = drafts[pid] ?? null;
    restorePlan(pid, null);
    if (prevDraft) {
      chart.current?.pushHistory({
        label: "Đặt lại vị thế",
        undo: () => restorePlan(pid, prevDraft),
        redo: () => restorePlan(pid, null),
      });
    }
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
    setToast(null);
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
      if (target.closest('dialog[open], [aria-modal="true"]')) return;
      if ((e.metaKey || e.ctrlKey) && !e.altKey && !e.defaultPrevented) {
        const k = e.key.toLowerCase();
        if (k === "z" && !e.shiftKey) {
          if (chart.current?.undo() || second.current?.undo()) e.preventDefault();
          return;
        }
        if ((k === "z" && e.shiftKey) || (k === "y" && !e.shiftKey)) {
          if (chart.current?.redo() || second.current?.redo()) e.preventDefault();
          return;
        }
      }
      if (e.key === "Escape" && !e.defaultPrevented) {
        if (!settings && !sourceOpen) clearSelection();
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
    background: prefs.chartBackground,
    onBackgroundChange: (value: Preferences["chartBackground"]) => setPref("chartBackground", value),
    replay,
    priceCountdown: prefs.priceCountdown,
    countdownLive: snapshot?.status === "live",
    clockOffset:
      snapshot?.server_time && snapshot.received_at && Math.abs(snapshot.server_time - snapshot.received_at) > 15 && Math.abs(snapshot.server_time - snapshot.received_at) <= 300
        ? snapshot.server_time - snapshot.received_at
        : 0,
    onPriceCountdownChange: (value: boolean) =>
      setPref("priceCountdown", value),
    onEvent: selectEvent,
    onPlan: pickPlanOnChart,
    onEditPlan: editPlan,
    onRestorePlan: restorePlan,
    onLoadOlder: loadOlder,
    onAlertAtPrice: (price: number) => {
      setAlertDraft({ symbol, price });
      setTab("alerts");
      setBottomOpen(true);
    },
    onReady: () => setChartRevision((r) => r + 1),
  };
  return (
    <div className={`app ${!panel ? "panel-hidden" : ""}`}>
      <WorkspaceHeader
        symbol={symbol}
        theme={theme}
        entryAlerts={prefs.entryAlerts}
        soundAlerts={prefs.soundAlerts}
        snapshot={snapshot}
        last={last}
        change={change}
        liveStatus={liveStatus}
        replay={replay}
        setPref={setPref}
        showToast={showToast}
        setSourceOpen={setSourceOpen}
        setSettings={setSettings}
      >
        <button
          className="toolbar-menu-trigger"
          type="button"
          popoverTarget="chart-tools"
          aria-label="Mở công cụ biểu đồ"
        >
          {timeframe} <ChevronDown size={12} />
        </button>
        <nav
          className="chart-toolbar"
          id="chart-tools"
          popover="auto"
          aria-label="Công cụ biểu đồ"
          onClick={(event) => {
            if (
              event.target instanceof Element &&
              event.target.closest("button") &&
              event.currentTarget.matches(":popover-open")
            )
              event.currentTarget.hidePopover();
          }}
        >
          <div className="timeframes" role="group" aria-label="Khung thời gian">
            {TIMEFRAMES.map((tf) => (
              <button
                key={tf}
                className={timeframe === tf ? "active" : ""}
                aria-pressed={timeframe === tf}
                onClick={() => setPref("timeframe", tf)}
                data-testid={`timeframe-${tf}`}
              >
                {tf.toUpperCase()}
              </button>
            ))}
          </div>
          <span className="toolbar-divider" aria-hidden="true" />
          <div
            className="toolbar-tools"
            role="group"
            aria-label="Phân tích biểu đồ"
          >
            <button
              className="tool-button"
              onClick={() => chart.current?.indicators()}
              title="Thêm indicator"
            >
              <Activity size={15} />
              <span>Chỉ báo</span>
            </button>
            <details className="layers-menu" ref={layersMenu}>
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
                    ["plans", "Vùng lệnh và dấu giao dịch"],
                    ["candles", "Mô hình nến (đạt gần đủ)"],
                    ["allCandles", "Hiện mọi mô hình nến"],
                    ["zones", "Vùng hỗ trợ / kháng cự"],
                    ["trendlines", "Trendline"],
                    ["forecasts", "Dự báo SMC (S/D · FVG · OTE)"],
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
              aria-pressed={replay}
              aria-label="Replay"
              title="Replay (R)"
            >
              <History size={14} />
              <span>Replay</span>
            </button>
          </div>
          <div
            className="toolbar-actions"
            role="group"
            aria-label="Bố cục và ảnh"
          >
            <button
              className={`icon-button ${split ? "active" : ""}`}
              title="Hai chart đồng bộ crosshair"
              aria-label="Bố cục hai chart"
              aria-pressed={split && !replay}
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
              aria-pressed={panel}
              onClick={() => setPref("panel", !panel)}
            >
              {panel ? (
                <PanelRightClose size={15} />
              ) : (
                <PanelRightOpen size={15} />
              )}
            </button>
          </div>
        </nav>
      </WorkspaceHeader>
      <main className="workspace">
        <section className="chart-column">
          {replay && (
            <div className="replay-bar">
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
              <span
                className="replay-position mono tiny"
                data-testid="replay-position"
              >
                {last ? date(last.time) : "Đang tải dữ liệu replay"} ·{" "}
                {replayIndex}/{frozen!.bars.length}
              </span>
              <button className="text-button" onClick={toggleReplay}>
                <Radio size={12} />
                Về live
              </button>
            </div>
          )}
          <div className={`charts ${split && !replay ? "split" : ""}`}>
            <div className="primary-chart-wrap">
              <ChartPane ref={chart} {...primaryProps} />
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
                background={prefs.chartBackground}
                onBackgroundChange={primaryProps.onBackgroundChange}
                ref={second}
                symbol={symbol}
                strategy={strategy}
                timeframe={timeframe === "1h" ? "4h" : "1h"}
                theme={theme}
                layers={layers}
                priceCountdown={prefs.priceCountdown}
                onPriceCountdownChange={(value) =>
                  setPref("priceCountdown", value)
                }
                onReady={() => setChartRevision((r) => r + 1)}
              />
            )}
          </div>
          <section
            className={`bottom-panel${bottomOpen ? "" : " collapsed"}${resizingPanel ? " resizing" : ""}`}
            style={panelHeight === null ? undefined : { "--bottom-panel-height": `${panelHeight}px` } as CSSProperties}
          >
            <div
              className="bottom-panel-resize"
              role="separator"
              aria-orientation="horizontal"
              aria-label="Đổi chiều cao bảng"
              tabIndex={0}
              onPointerDown={(event) => {
                if (event.button !== 0) return;
                event.currentTarget.setPointerCapture(event.pointerId);
                resizeStart.current = {
                  y: event.clientY,
                  height: event.currentTarget.parentElement!.clientHeight,
                };
                setResizingPanel(true);
              }}
              onPointerMove={(event) => {
                const start = resizeStart.current;
                if (!start || !event.currentTarget.hasPointerCapture(event.pointerId)) return;
                const delta = start.y - event.clientY;
                if (!bottomOpen && delta < 6) return;
                const max = Math.max(108, event.currentTarget.parentElement!.parentElement!.clientHeight - 238);
                setPanelHeight(Math.max(108, Math.min(max, start.height + delta)));
                setBottomOpen(true);
              }}
              onLostPointerCapture={() => {
                resizeStart.current = null;
                setResizingPanel(false);
              }}
              onKeyDown={(event) => {
                if (event.key !== "ArrowUp" && event.key !== "ArrowDown") return;
                event.preventDefault();
                const section = event.currentTarget.parentElement!;
                const max = Math.max(108, section.parentElement!.clientHeight - 238);
                const delta = event.key === "ArrowUp" ? 24 : -24;
                if (!bottomOpen && delta < 0) return;
                setPanelHeight(Math.max(108, Math.min(max, section.clientHeight + delta)));
                setBottomOpen(true);
              }}
            />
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
              {gold && (
                <button
                  className={tab === "candles" ? "active" : ""}
                  data-testid="candles-tab"
                  onClick={() => {
                    setTab("candles");
                    setBottomOpen(true);
                  }}
                >
                  <CandlestickChart size={14} />
                  Mô hình nến<span className="count-badge">{analysis?.patterns?.length ?? 0}</span>
                </button>
              )}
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
              {tab === "signals" && !gold && (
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
              {tab === "signals" && bottomOpen && <span className="signal-export-slot" ref={setSignalExportHost} />}
              <button
                className="icon-button"
                aria-label={bottomOpen ? "Thu gọn bảng" : "Mở rộng bảng"}
                aria-expanded={bottomOpen}
                onClick={() => setBottomOpen(!bottomOpen)}
              >
                {bottomOpen ? <Minus size={15} /> : <Expand size={15} />}
              </button>
            </div>
            <div className="bottom-content">
              {tab === "signals" && stateAvailable && (
                <SignalTable
                  plans={plans}
                  spreadAdjusted={gold}
                  livePrice={last?.close}
                  exportHost={signalExportHost}
                  selected={selectedPlan?.id ?? null}
                  onSelect={togglePlan}
                  summary={
                    stateAvailable && newestCurrent ? (
                      <button
                        type="button"
                        className="text-button signal-summary"
                        data-testid="current-plan-state"
                        aria-label={`${planSummary}. ${planSummaryAction}`}
                        title="Tính cả tín hiệu bị ẩn bởi bộ lọc"
                        onClick={() => selectPlan(newestCurrent)}
                      >
                        {planSummary}
                      </button>
                    ) : null
                  }
                />
              )}
              {tab === "candles" && gold && stateAvailable && (
                <SignalTable
                  plans={analysis?.patterns ?? []}
                  selected={selectedPlan?.id ?? null}
                  onSelect={togglePlan}
                />
              )}
              {tab === "research" && (
                <ResearchPanel
                  key={`${symbol}:${timeframe}:${strategy}`}
                  symbol={symbol}
                  strategy={strategy}
                  timeframe={timeframe}
                  minScore={gold ? 60 : prefs.minScore}
                  onToast={showToast}
                />
              )}{" "}
              {tab === "history" && (
                <SignalTable
                  spreadAdjusted={gold}
                  plans={[...history].sort(
                    (a, b) => a.confirmed_at - b.confirmed_at,
                  )}
                  selected={selectedPlan?.id ?? null}
                  onSelect={togglePlan}
                  history
                />
              )}
              {tab === "alerts" && (
                <AlertsPanel
                  prefill={alertDraft?.symbol === symbol ? alertDraft : null}
                  onPrefillConsumed={() => setAlertDraft(null)}
                  source={
                    snapshot?.source ?? getInstrument(symbol).backendSource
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
            riskPercent={gold ? 1 : prefs.riskPercent}
            onSelect={selectPlan}
            onReset={resetPlan}
            onToast={showToast}
            onClose={() => setPref("panel", false)}
            onFocus={focusTime}
          />
        )}
      </main>
      {toast && (
        <div
          className={`toast ${toast.tone && toast.tone !== "info" ? `toast-${toast.tone}` : ""}`}
          role="status"
          data-testid="app-toast"
        >
          {toast.plan ? <BellRing size={15} /> : <Check size={15} />}
          <span>{toast.message}</span>
          {toast.plan && (
            <button
              type="button"
              className="toast-action"
              onClick={() => {
                if (toast.plan) selectPlan(toast.plan);
                setToast(null);
              }}
            >
              Xem lệnh
            </button>
          )}
          <button
            className="icon-button"
            aria-label="Đóng thông báo"
            onClick={() => setToast(null)}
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
        onChartSettings={() => chart.current?.settings()}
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
