import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from "react";
import {
  createWidget,
  DEFAULT_RANGES,
  historyPress,
  mountSettingsDialog,
  type ChartHistoryCommand,
  type Widget,
} from "openalgo-charts/widget";
import {
  intervalToSeconds,
  type Bar,
  type Chart,
} from "openalgo-charts";
import "openalgo-charts/indicators";
import "./drawingTools";
import { chartLabel } from "./chartLabels";
import { attachCanvasBackground, chartStorage, gridDefaults } from "./canvasSettings";
import { attachTimeAxis, timeAxisHeight } from "./timeAxis";
import { WyckoffOverlay } from "./WyckoffOverlay";
import { ForecastOverlay } from "./ForecastOverlay";
import { TradeOverlay } from "./TradeOverlay";
import { CandleOverlay } from "./CandleOverlay";
import {
  DEFAULT_PLAN_DISPLAY,
  PlanWindow,
  type PlanDisplaySettings,
} from "./PlanWindow";
import { PositionFloatingBar, PositionSettingsModal } from "./PositionSettingsModal";
import { manualPositionLevels } from "./positionLevels";
import { computeUnifiedToolbarCoords } from "./floatingToolbarPosition";
import { enhanceDrawingFloatingToolbar, patchRailTradingViewIcons } from "./tvToolbars";
import { applyPlanEdit, applyPlanLevels, planEnded } from "../lib/planLifecycle";
import { chartTheme, type ChartBackground } from "./theme";
import { TIMEFRAMES, getInstrument, type Analysis, type Candle, type Layers, type Plan, type SymbolCode } from "../lib/types";
import { price } from "../lib/format";

const PLAN_DISPLAY_KEY = "wyckoff:plan-display";

function loadPlanDisplay(): PlanDisplaySettings {
  try {
    const raw = JSON.parse(localStorage.getItem(PLAN_DISPLAY_KEY) ?? "null");
    if (!raw || typeof raw !== "object") return { ...DEFAULT_PLAN_DISPLAY };
    const tfs = Array.isArray(raw.visibleTimeframes)
      ? raw.visibleTimeframes.filter((x: unknown): x is string => typeof x === "string" && TIMEFRAMES.includes(x))
      : DEFAULT_PLAN_DISPLAY.visibleTimeframes;
    return {
      accountSize: typeof raw.accountSize === "number" && Number.isFinite(raw.accountSize) ? Math.max(0, raw.accountSize) : DEFAULT_PLAN_DISPLAY.accountSize,
      lotSize: typeof raw.lotSize === "number" && Number.isFinite(raw.lotSize) ? Math.max(0.01, raw.lotSize) : DEFAULT_PLAN_DISPLAY.lotSize,
      riskPercent: typeof raw.riskPercent === "number" && Number.isFinite(raw.riskPercent) ? Math.max(0, raw.riskPercent) : DEFAULT_PLAN_DISPLAY.riskPercent,
      leverage: typeof raw.leverage === "number" && Number.isFinite(raw.leverage) ? Math.max(1, Math.round(raw.leverage)) : DEFAULT_PLAN_DISPLAY.leverage,
      qtyPrecision: typeof raw.qtyPrecision === "number" && [0, 1, 2, 3, 4, 5].includes(raw.qtyPrecision) ? raw.qtyPrecision : DEFAULT_PLAN_DISPLAY.qtyPrecision,
      extendBars:
        typeof raw.extendBars === "number" && Number.isFinite(raw.extendBars)
          ? Math.max(3, Math.min(40, Math.round(raw.extendBars)))
          : DEFAULT_PLAN_DISPLAY.extendBars,
      lineColor: typeof raw.lineColor === "string" ? raw.lineColor : DEFAULT_PLAN_DISPLAY.lineColor,
      showLines: typeof raw.showLines === "boolean" ? raw.showLines : DEFAULT_PLAN_DISPLAY.showLines,
      rewardColor: typeof raw.rewardColor === "string" ? raw.rewardColor : DEFAULT_PLAN_DISPLAY.rewardColor,
      riskColor: typeof raw.riskColor === "string" ? raw.riskColor : DEFAULT_PLAN_DISPLAY.riskColor,
      fillOpacity:
        typeof raw.fillOpacity === "number" && Number.isFinite(raw.fillOpacity)
          ? Math.max(0.05, Math.min(0.6, raw.fillOpacity))
          : DEFAULT_PLAN_DISPLAY.fillOpacity,
      textColor: typeof raw.textColor === "string" ? raw.textColor : DEFAULT_PLAN_DISPLAY.textColor,
      fontSize: typeof raw.fontSize === "number" && [10, 11, 12, 13, 14].includes(raw.fontSize) ? raw.fontSize : DEFAULT_PLAN_DISPLAY.fontSize,
      showAxisPrices: typeof raw.showAxisPrices === "boolean" ? raw.showAxisPrices : DEFAULT_PLAN_DISPLAY.showAxisPrices,
      statsMode: raw.statsMode === "short" ? "short" : "full",
      compactStats: typeof raw.compactStats === "boolean" ? raw.compactStats : DEFAULT_PLAN_DISPLAY.compactStats,
      alwaysShowStats: typeof raw.alwaysShowStats === "boolean" ? raw.alwaysShowStats : DEFAULT_PLAN_DISPLAY.alwaysShowStats,
      visibleTimeframes: tfs.length ? tfs : [...TIMEFRAMES],
    };
  } catch {
    return { ...DEFAULT_PLAN_DISPLAY };
  }
}

export interface ChartHandle {
  indicators: () => void;
  settings: () => void;
  fit: () => void;
  capture: () => void;
  focus: (time: number) => boolean;
  undo: () => boolean;
  redo: () => boolean;
  pushHistory: (command: ChartHistoryCommand) => void;
  getChart: () => Chart | null;
}
interface Props {
  source: string;
  symbol: SymbolCode;
  timeframe: string;
  bars: Candle[];
  analysis: Analysis | null;
  layers: Layers;
  plan: Plan | null;
  markerPlans?: Plan[];
  selectedEvent: string | null;
  theme: "dark" | "light";
  background: ChartBackground;
  onBackgroundChange?: (value: ChartBackground) => void;
  replay: boolean;
  priceCountdown: boolean;
  countdownLive: boolean;
  clockOffset?: number;
  onPriceCountdownChange: (value: boolean) => void;
  onEvent: (id: string) => void;
  onPlan?: (plan: Plan) => void;
  onEditPlan: (field: string, value: number) => void;
  onRestorePlan?: (planId: string, draft: Plan | null) => void;
  onLoadOlder: () => void;
  onAlertAtPrice?: (price: number) => void;
  onReady?: () => void;
  compact?: boolean;
}
const toBar = (b: Candle): Bar => ({
  time: b.time,
  open: b.open,
  high: b.high,
  low: b.low,
  close: b.close,
  ...(b.volume !== null ? { volume: b.volume } : {}),
});
const rangeLabels: Record<string, string> = {
  "1D": "1 ngày",
  "5D": "5 ngày",
  "1M": "1 tháng",
  ALL: "Đã tải",
};
export const ChartPane = forwardRef<ChartHandle, Props>(
  function ChartPane(props, ref) {
    const host = useRef<HTMLDivElement>(null),
      widget = useRef<Widget | null>(null),
      overlay = useRef<WyckoffOverlay | null>(null);
    const trades = useRef<TradeOverlay | null>(null);
    const candles = useRef<CandleOverlay | null>(null);
    const forecastsLayer = useRef<ForecastOverlay | null>(null);
    const bracket = useRef<PlanWindow | null>(null);
    const clockOffsetRef = useRef(props.clockOffset ?? 0);
    clockOffsetRef.current = props.clockOffset ?? 0;
    const latest = useRef(props);
    latest.current = props;
    const previousBars = useRef<Candle[]>([]),
      initialized = useRef(false);
    const [planDisplay, setPlanDisplay] = useState<PlanDisplaySettings>(loadPlanDisplay);
    const [displayOpen, setDisplayOpen] = useState(false);
    const [boxEditing, setBoxEditing] = useState(false);
    const [boxLocked, setBoxLocked] = useState(false);
    const toolbarRef = useRef<HTMLDivElement>(null);
    const toggleBoxLock = () => {
      setBoxLocked((prev) => {
        const next = !prev;
        bracket.current?.setLocked(next);
        return next;
      });
    };
    const resetPlanWidth = (pid: string) => {
      const prev = bracket.current?.getCustomTimes(pid) ?? null;
      bracket.current?.resetCustomTimes(pid);
      widget.current?.context.history?.push({
        label: "Đặt lại độ dài hộp",
        undo: () => bracket.current?.setCustomTimes(pid, prev),
        redo: () => bracket.current?.resetCustomTimes(pid),
      });
    };
    const resetPlanDefaults = (pid: string) => {
      const prevTimes = bracket.current?.getCustomTimes(pid) ?? null;
      const prevDisplay = displayRef.current;
      const defaults: PlanDisplaySettings = { ...DEFAULT_PLAN_DISPLAY, visibleTimeframes: [...TIMEFRAMES] };
      bracket.current?.resetCustomTimes(pid);
      updatePlanDisplay(defaults, false);
      widget.current?.context.history?.push({
        label: "Đặt lại hiển thị vị thế",
        undo: () => {
          bracket.current?.setCustomTimes(pid, prevTimes);
          setPlanDisplay(prevDisplay);
          try { localStorage.setItem(PLAN_DISPLAY_KEY, JSON.stringify(prevDisplay)); } catch {}
          bracket.current?.setDisplay(prevDisplay);
        },
        redo: () => {
          bracket.current?.resetCustomTimes(pid);
          setPlanDisplay(defaults);
          try { localStorage.setItem(PLAN_DISPLAY_KEY, JSON.stringify(defaults)); } catch {}
          bracket.current?.setDisplay(defaults);
        },
      });
    };
    const displayRef = useRef(planDisplay);
    displayRef.current = planDisplay;
    const updatePlanDisplay = (patch: Partial<PlanDisplaySettings>, record = true) => {
      const prev = displayRef.current;
      const next = { ...prev, ...patch };
      const apply = (val: PlanDisplaySettings) => {
        setPlanDisplay(val);
        try {
          localStorage.setItem(PLAN_DISPLAY_KEY, JSON.stringify(val));
        } catch {}
        bracket.current?.setDisplay(val);
      };
      apply(next);
      if (record) {
        widget.current?.context.history?.push({
          label: "Hiển thị vị thế",
          undo: () => apply(prev),
          redo: () => apply(next),
        });
      }
    };
    const lastBar = props.bars.at(-1);
    const countdownEnd =
      props.countdownLive && !props.replay && lastBar && !lastBar.closed
        ? lastBar.time + intervalToSeconds(props.timeframe)
        : null;
    useImperativeHandle(
      ref,
      () => ({
        indicators: () => widget.current?.openIndicatorPicker(),
        settings: () => {
          const w = widget.current;
          if (w) mountSettingsDialog(w.context, undefined, { tab: "appearance" });
        },
        fit: () => {
          const w = widget.current;
          if (w) {
            w.chart.setAutoScale(true);
            const n = w.series.getData().length;
            w.chart.setVisibleLogicalRange({
              from: Math.max(0, n - 130),
              to: n + 16,
            });
          }
        },
        capture: () => {
          const root = host.current;
          if (!root) return;
          const canvases = [...root.querySelectorAll("canvas")];
          const rect = root.getBoundingClientRect();
          const canvas = document.createElement("canvas");
          canvas.width = rect.width * 2;
          canvas.height = rect.height * 2;
          const ctx = canvas.getContext("2d")!;
          ctx.scale(2, 2);
          ctx.fillStyle = chartTheme(latest.current.theme, latest.current.background).background;
          ctx.fillRect(0, 0, rect.width, rect.height);
          for (const c of canvases) {
            const r = c.getBoundingClientRect();
            if (r.width && r.height)
              ctx.drawImage(c, r.x - rect.x, r.y - rect.y, r.width, r.height);
          }
          const a = document.createElement("a");
          a.download = `wyckoff-${latest.current.symbol}-${latest.current.timeframe}.png`;
          a.href = canvas.toDataURL();
          a.click();
        },
        focus: (time) => {
          const w = widget.current;
          if (!w) return false;
          const bars = w.series.getData();
          const index = bars.findIndex((b) => b.time === time);
          if (index >= 0) {
            w.chart.setAutoScale(true);
            w.chart.setVisibleLogicalRange({
              from: Math.max(0, index - 65),
              to: index + 35,
            });
            return true;
          }
          return false;
        },
        undo: () => {
          const w = widget.current;
          return w ? historyPress(w.context, "undo") : false;
        },
        redo: () => {
          const w = widget.current;
          return w ? historyPress(w.context, "redo") : false;
        },
        pushHistory: (command) => {
          widget.current?.context.history?.push(command);
        },
        getChart: () => widget.current?.chart ?? null,
      }),
      [],
    );
    useEffect(() => {
      const w = createWidget(host.current!, {
        symbol: props.symbol,
        exchange: props.source.toUpperCase(),
        interval: props.timeframe,
        theme: chartTheme(props.theme, props.background),
        topbar: false,
        statusline: false,
        bottombar: !props.compact,
        timeAxisHeight,
        grid: gridDefaults,
        timeScale: { rightOffset: 10 },
        ranges: DEFAULT_RANGES.filter((range) => range.id in rangeLabels).map(
          (range) => ({
            ...range,
            label: rangeLabels[range.id],
            interval: props.timeframe,
          }),
        ),
        translate: chartLabel,
        rail: { favorites: ["long-position", "short-position"] },
        navigation: { mousePan: "both", panEnabled: true },
        contextMenuItems: (event) => {
          const objects = {
            id: "chart-objects",
            label: "Danh sách đối tượng…",
            run: () => widget.current?.openObjects(),
          };
          const plan = latest.current.plan;
          const plot = widget.current?.chart.plotRect(0);
          const hitId = event.target.kind === "primitive" ? (event.target.id ?? "") : "";
          const onPlanBox =
            Boolean(plan && latest.current.layers.plans) &&
            (hitId.startsWith("plan-box:") ||
              hitId.startsWith("plan-line:") ||
              Boolean(
                plot &&
                  bracket.current?.containsPoint(
                    event.point.x - plot.left,
                    event.point.y - plot.top,
                  ),
              ));
          const planMenuItems = onPlanBox && plan
            ? [
                {
                  id: "plan-settings",
                  label: "Cài đặt vị thế…",
                  icon: "settings",
                  run: () => {
                    bracket.current?.toggleEditing(true);
                    setDisplayOpen(true);
                  },
                },
                ...(bracket.current?.getCustomTimes(plan.id)
                  ? [
                      {
                        id: "plan-reset-width",
                        label: "Đặt lại độ dài hộp",
                        run: () => resetPlanWidth(plan.id),
                      },
                    ]
                  : []),
                { kind: "separator" as const },
              ]
            : [];
          const value = event.price;
          if (event.paneIndex !== widget.current?.chart.primaryPaneIndex() ||
            value === null || !Number.isFinite(value) ||
            !["empty", "series", "primitive"].includes(event.target.kind)) {
            return [...planMenuItems, objects];
          }
          const formatted = price(value);
          return [
            ...planMenuItems,
            {
              id: "copy-chart-price",
              label: `Sao chép giá ${formatted}`,
              icon: "copy",
              run: async () => {
                try {
                  await navigator.clipboard.writeText(String(Number(value.toFixed(2))));
                  widget.current?.context.toast(`Đã sao chép giá ${formatted}`, "info");
                } catch {
                  widget.current?.context.toast("Không sao chép được giá", "error");
                }
              },
            },
            ...(!latest.current.replay && latest.current.source !== "pending" &&
              latest.current.onAlertAtPrice && value >= 0.01 ? [{
                id: "server-price-alert",
                label: `Theo dõi giá ${formatted} qua máy chủ`,
                icon: "bell",
                run: () => latest.current.onAlertAtPrice?.(Number(value.toFixed(2))),
              }] : []),
            objects,
          ];
        },
        axisChrome: { barCountdown: false },
        panels: false,
        typingNavigation: false,
        branding: false,
        persist: props.replay
          ? false
          : `wyckoff:${props.source}:${props.symbol}:${props.timeframe}:${props.compact ? "secondary" : "primary"}`,
        storage: chartStorage,
        timezone: "Asia/Ho_Chi_Minh",
        priceFormatter: price,
        lookbackBars: 1000,
        mobile: "auto",
        priceScale: { marginTop: 0.12, marginBottom: 0.15 },
        ariaLabel: `Biểu đồ ${props.symbol} ${props.timeframe}`,
      });
      widget.current = w;
      const unpatchRail = patchRailTradingViewIcons(host.current!);
      const unpatchDrawbar = enhanceDrawingFloatingToolbar(
        w,
        host.current!,
        () => (!latest.current.replay && latest.current.source !== "pending" ? latest.current.onAlertAtPrice : undefined),
        () => getInstrument(latest.current.symbol).decimals,
      );
      const offTimeAxis = attachTimeAxis(w.context.root, w.chart, props.timeframe);
      Object.assign(w.context.settingsDefaults ?? {}, {
        "canvas.grid.vertLines": false,
        "canvas.grid.horzLines": false,
      });
      const offCanvas = props.onBackgroundChange && attachCanvasBackground(
        w.context.root,
        () => latest.current.background,
        () => w.chart.theme().background,
        (value) => latest.current.onBackgroundChange?.(value),
      );
      initialized.current = false;
      previousBars.current = [];
      const layer = new WyckoffOverlay(null, latest.current.layers, null, null);
      overlay.current = layer;
      w.chart.addPrimitive(layer);
      const forecastLayer = new ForecastOverlay();
      forecastsLayer.current = forecastLayer;
      w.chart.addPrimitive(forecastLayer);
      const candleLayer = new CandleOverlay();
      candles.current = candleLayer;
      w.chart.addPrimitive(candleLayer);
      const tradeLayer = new TradeOverlay();
      trades.current = tradeLayer;
      w.chart.addPrimitive(tradeLayer);
      const planWindow = new PlanWindow(w.chart);
      planWindow.setDisplay(displayRef.current);
      planWindow.setAnchorListeners(
        (rect, editing) => {
          const el = toolbarRef.current;
          if (!el) return;
          if (!rect || !editing) {
            el.style.transform = "translate3d(-9999px, -9999px, 0)";
            return;
          }
          if (host.current) {
            const coords = computeUnifiedToolbarCoords(host.current, el);
            el.style.transform = `translate3d(${coords.left}px, ${coords.top}px, 0)`;
          }
        },
        (editing) => setBoxEditing(editing),
      );
      bracket.current = planWindow;
      w.chart.addPrimitive(planWindow);
      w.chart.addPrimitive(manualPositionLevels(w.draw, props.timeframe), { anchor: "primary-pane" });
      const offClick = w.chart.on("click", (e) => {
        if (e.id === "plan-box:edit") {
          planWindow.toggleEditing();
          return;
        }
        if (e.id?.startsWith("trade:")) {
          const plan = (latest.current.markerPlans ?? latest.current.analysis?.plans)?.find(
            (p) => p.id === e.id!.slice(6),
          );
          if (plan) latest.current.onPlan?.(plan);
          return;
        }
        if (!e.id && planWindow) {
          planWindow.toggleEditing(false);
        }
        if (e.id?.includes(":") && !e.id.startsWith("plan-line:") && !e.id.startsWith("draw:"))
          latest.current.onEvent(e.id);
      });
      type DragSnap =
        | { kind: "plan"; planId: string; field: string; beforePlan: Plan; beforeDraft: Plan | null }
        | { kind: "times"; planId: string; beforeTimes: { start?: number; end?: number } | null };
      let dragSnap: DragSnap | null = null;
      const applyDragStep = (id: string, value: number, time: number) => {
        if (id.startsWith("plan-line:"))
          latest.current.onEditPlan(id.slice(10), value);
        else if (id === "plan-box:width")
          planWindow.setRightTime(time);
        else if (id === "plan-box:start")
          planWindow.setLeftTime(time);
      };
      const offDrag = w.chart.subscribeDrag(
        (id, value, time) => {
          if (!dragSnap && latest.current.plan) {
            const p = latest.current.plan;
            if (id.startsWith("plan-line:")) {
              dragSnap = {
                kind: "plan",
                planId: p.id,
                field: id.slice(10),
                beforePlan: p,
                beforeDraft: p.manual ? p : null,
              };
            } else if (id === "plan-box:width" || id === "plan-box:start") {
              dragSnap = {
                kind: "times",
                planId: p.id,
                beforeTimes: planWindow.getCustomTimes(p.id),
              };
            }
          }
          applyDragStep(id, value, time);
        },
        (id, value, time) => {
          applyDragStep(id, value, time);
          const snap = dragSnap;
          dragSnap = null;
          if (!snap) return;
          if (snap.kind === "plan") {
            const after = applyPlanEdit(snap.beforePlan, snap.field, value);
            if (after) {
              w.context.history?.push({
                label: "Chỉnh sửa vị thế",
                undo: () => latest.current.onRestorePlan?.(snap.planId, snap.beforeDraft),
                redo: () => latest.current.onRestorePlan?.(snap.planId, after),
              });
            }
          } else {
            const afterTimes = planWindow.getCustomTimes(snap.planId);
            if (
              afterTimes?.start !== snap.beforeTimes?.start ||
              afterTimes?.end !== snap.beforeTimes?.end
            ) {
              w.context.history?.push({
                label: "Độ rộng vị thế",
                undo: () => planWindow.setCustomTimes(snap.planId, snap.beforeTimes),
                redo: () => planWindow.setCustomTimes(snap.planId, afterTimes),
              });
            }
          }
        },
      );
      const offHover = w.chart.on("crosshair:move", (event) => {
        if (event.source === "linked") return;
        const plot = event.paneIndex === 0 ? w.chart.plotRect(0) : null;
        const point =
          event.point && plot && event.pointerType !== "touch"
            ? {
                x: event.point.x - plot.left,
                y: event.point.y - plot.top,
              }
            : null;
        planWindow.setHover(point);
        layer.setHover(point);
        forecastLayer.setHover(point);
        candleLayer.setHover(point);
        tradeLayer.setHover(point);
      });
      const offPan = w.chart.on("pan", () => {
        if (
          !latest.current.replay &&
          w.chart.timeScale.getVisibleLogicalRange().from < 35
        )
          latest.current.onLoadOlder();
      });
      w.ready.then(() => {
        if (w.isDestroyed) return;
        w.setTheme(chartTheme(latest.current.theme, latest.current.background));
        const indicators = w.chart.indicators();
        if (!indicators.some((indicator) =>
          indicator.indicatorId === "ema" && indicator.settings().length === 20
        )) {
          const oldDefault = indicators.find((indicator) =>
            indicator.indicatorId === "ema" && indicator.settings().period === 20
          );
          if (!oldDefault?.setSettings({ length: 20 }))
            w.chart.addIndicator("ema", { length: 20 });
        }
        latest.current.onReady?.();
      });
      return () => {
        unpatchRail();
        unpatchDrawbar();
        offTimeAxis();
        offCanvas?.();
        offClick();
        offDrag();
        offHover();
        offPan();
        w.destroy();
        widget.current = null;
        overlay.current = null;
        forecastsLayer.current = null;
        candles.current = null;
        trades.current = null;
        bracket.current = null;
      };
    }, [
      props.symbol,
      props.timeframe,
      props.compact,
      props.source,
      props.replay,
    ]);
    useEffect(() => {
      const w = widget.current;
      if (!w) return;
      let cancelled = false;
      let expiry: ReturnType<typeof setTimeout> | undefined;
      let offLayout: (() => void) | undefined;
      void w.ready.then(() => {
        if (cancelled || w.isDestroyed) return;
        const remaining =
          countdownEnd === null ? 0 : countdownEnd * 1000 - (Date.now() + clockOffsetRef.current * 1000);
        let expected = props.priceCountdown && remaining > 0;
        const setCountdown = (enabled: boolean) => {
          expected = enabled;
          if (!!w.chart.axisChromeOptions().barCountdown !== enabled || enabled) {
            w.chart.setAxisChromeOptions({
              barCountdown: enabled,
              clock: () => Date.now() / 1000 + clockOffsetRef.current,
            });
          }
        };
        setCountdown(expected);
        offLayout = w.chart.on("layout:change", ({ setter }) => {
          if (setter !== "setAxisChromeOptions") return;
          const enabled = w.chart.axisChromeOptions().barCountdown === true;
          if (enabled === expected) return;
          latest.current.onPriceCountdownChange(enabled);
          if (
            enabled &&
            (countdownEnd === null || Date.now() + clockOffsetRef.current * 1000 >= countdownEnd * 1000)
          ) {
            setCountdown(false);
          } else {
            expected = enabled;
          }
        });
        if (remaining > 0) {
          expiry = setTimeout(() => {
            if (!w.isDestroyed) setCountdown(false);
          }, remaining);
        }
      });
      return () => {
        cancelled = true;
        clearTimeout(expiry);
        offLayout?.();
      };
    }, [
      countdownEnd,
      props.priceCountdown,
      props.symbol,
      props.timeframe,
      props.source,
      props.replay,
      props.compact,
    ]);
    useEffect(() => {
      const w = widget.current;
      if (!w) return;
      w.setTheme(chartTheme(props.theme, props.background));
    }, [props.theme, props.background]);
    useEffect(() => {
      const w = widget.current;
      if (!w) return;
      if (!props.bars.length) {
        w.series.setData([]);
        previousBars.current = [];
        initialized.current = false;
        return;
      }
      const previous = previousBars.current,
        now = props.bars;
      if (
        !initialized.current &&
        now.some((bar) => bar.volume !== null) &&
        !w.chart
          .indicators()
          .some((indicator) => indicator.indicatorId === "volume")
      ) {
        const volume = w.chart.addIndicator("volume");
        w.chart.setPaneWeight(volume.paneIndex, 0.2);
      }
      const incremental =
        !props.replay &&
        previous.length > 0 &&
        previous[0].time === now[0].time &&
        now.length >= previous.length;
      if (incremental) {
        for (const b of now.slice(Math.max(0, previous.length - 3)))
          w.series.update(toBar(b), {
            confirmation: b.closed ? "confirmed" : "forming",
          });
      } else {
        const range = w.chart.timeScale.getVisibleLogicalRange();
        w.series.setData(now.map(toBar));
        if (
          initialized.current &&
          !props.replay &&
          previous.length &&
          now[0].time < previous[0].time
        ) {
          const added = now.findIndex((b) => b.time === previous[0].time);
          w.chart.setVisibleLogicalRange({
            from: range.from + added,
            to: range.to + added,
          });
        }
      }
      if (!initialized.current || props.replay) {
        w.chart.setVisibleLogicalRange({
          from: Math.max(
            0,
            now.length -
              (host.current!.clientWidth < 600 ? 55 : props.compact ? 85 : 125),
          ),
          to: now.length - 1 + (host.current!.clientWidth < 600 ? 6 : 10),
        });
        initialized.current = true;
      }
      previousBars.current = now;
    }, [
      props.bars,
      props.replay,
      props.compact,
      props.symbol,
      props.timeframe,
      props.source,
    ]);
    useEffect(() => {
      const w = widget.current;
      if (!w) return;
      candles.current?.update(
        props.layers.candles ? (props.analysis?.patterns ?? []) : [],
        props.selectedEvent,
        props.theme,
        props.layers.allCandles,
      );
      const actionPlans = (
        props.markerPlans ??
        props.analysis?.plans ??
        []
      ).filter((p) => p.id !== props.plan?.id);
      if (props.plan) actionPlans.push(props.plan);
      overlay.current?.update(
        props.analysis,
        props.layers,
        props.plan,
        props.selectedEvent,
        props.theme,
        actionPlans,
      );
      trades.current?.update(
        props.layers.plans ? actionPlans : [],
        props.plan,
        props.theme,
        props.bars[0]?.time ?? Infinity,
        props.bars.at(-1)?.time ?? -Infinity,
      );
      forecastsLayer.current?.update(
        props.layers.forecasts ? (props.analysis?.forecasts ?? []) : [],
        props.theme,
        props.bars.at(-1)?.time ?? -Infinity,
      );
      bracket.current?.update(
        props.layers.plans ? props.plan : null,
        props.theme,
        props.bars[0]?.time ?? Infinity,
        props.bars.at(-1)?.time ?? -Infinity,
        props.timeframe,
        props.bars.at(-1)?.close ?? null,
      );
      if (
        !props.plan ||
        !props.layers.plans ||
        planEnded(props.plan, props.bars.at(-1)?.time ?? -Infinity)
      ) {
        setDisplayOpen(false);
        setBoxEditing(false);
      }
    }, [
      props.analysis,
      props.layers,
      props.plan,
      props.selectedEvent,
      props.symbol,
      props.timeframe,
      props.source,
      props.theme,
      props.markerPlans,
      props.bars,
    ]);
    const openEditablePlan =
      props.plan &&
      props.layers.plans &&
      !planEnded(props.plan, props.bars.at(-1)?.time ?? -Infinity)
        ? props.plan
        : null;
    return (
      <>
        <div
          ref={host}
          className="chart-canvas"
          data-testid={props.compact ? "secondary-chart" : "primary-chart"}
          onPointerLeave={() => bracket.current?.setHover(null)}
          onDoubleClick={(e) => {
            if (!openEditablePlan || !host.current || !widget.current) return;
            const plot = widget.current.chart.plotRect(0);
            const r = host.current.getBoundingClientRect();
            const px = e.clientX - r.left - (plot?.left ?? 0);
            const py = e.clientY - r.top - (plot?.top ?? 0);
            if (bracket.current?.containsPoint(px, py)) {
              bracket.current.toggleEditing(true);
              setDisplayOpen(true);
            }
          }}
        />
        {openEditablePlan && boxEditing && !displayOpen && (
          <PositionFloatingBar
            toolbarRef={toolbarRef}
            hostRef={host}
            display={planDisplay}
            locked={boxLocked}
            canResetWidth={Boolean(bracket.current?.getCustomTimes(openEditablePlan.id))}
            onChangeDisplay={(patch) => updatePlanDisplay(patch)}
            onToggleLock={toggleBoxLock}
            onAddAlert={
              !props.replay && props.source !== "pending" && props.onAlertAtPrice
                ? () => {
                    const dec = getInstrument(latest.current.symbol).decimals;
                    latest.current.onAlertAtPrice?.(Number(openEditablePlan.entry.toFixed(dec)));
                  }
                : undefined
            }
            onOpenSettings={() => setDisplayOpen(true)}
            onResetWidth={() => resetPlanWidth(openEditablePlan.id)}
            onResetDefaults={() => resetPlanDefaults(openEditablePlan.id)}
            onReset={() => {
              const pid = openEditablePlan.id;
              const prevTimes = bracket.current?.getCustomTimes(pid) ?? null;
              const prevDraft = openEditablePlan.manual ? openEditablePlan : null;
              bracket.current?.resetCustomTimes(pid);
              latest.current.onRestorePlan?.(pid, null);
              widget.current?.context.history?.push({
                label: "Đặt lại vị thế",
                undo: () => {
                  bracket.current?.setCustomTimes(pid, prevTimes);
                  latest.current.onRestorePlan?.(pid, prevDraft);
                },
                redo: () => {
                  bracket.current?.resetCustomTimes(pid);
                  latest.current.onRestorePlan?.(pid, null);
                },
              });
            }}
          />
        )}
        {displayOpen && openEditablePlan && (
          <PositionSettingsModal
            plan={openEditablePlan}
            symbol={props.symbol}
            display={planDisplay}
            onClose={() => setDisplayOpen(false)}
            onResetDefaults={() => resetPlanDefaults(openEditablePlan.id)}
            onApply={(nextDisplay, lv) => {
              const pid = openEditablePlan.id;
              const prevDisplay = displayRef.current;
              const prevDraft = openEditablePlan.manual ? openEditablePlan : null;
              const prevTimes = bracket.current?.getCustomTimes(pid) ?? null;
              const extendChanged = nextDisplay.extendBars !== prevDisplay.extendBars;
              const nextTimes = extendChanged && prevTimes?.start != null ? { start: prevTimes.start } : null;
              const levelChanged =
                Math.abs(lv.entry - openEditablePlan.entry) > 1e-9 ||
                Math.abs(lv.stop - openEditablePlan.stop) > 1e-9 ||
                Math.abs(lv.target0 - openEditablePlan.targets[0]) > 1e-9;
              const updated = levelChanged ? applyPlanLevels(openEditablePlan, lv) : null;
              const priceChanged = Boolean(updated);
              const afterDraft = updated ?? prevDraft;
              const applyBoth = (
                disp: PlanDisplaySettings,
                planState: Plan | null,
                timesState: { start?: number; end?: number } | null,
              ) => {
                if (extendChanged) {
                  if (timesState) bracket.current?.setCustomTimes(pid, timesState);
                  else bracket.current?.resetCustomTimes(pid);
                }
                setPlanDisplay(disp);
                try { localStorage.setItem(PLAN_DISPLAY_KEY, JSON.stringify(disp)); } catch {}
                bracket.current?.setDisplay(disp);
                if (priceChanged) latest.current.onRestorePlan?.(pid, planState);
              };
              applyBoth(nextDisplay, afterDraft, nextTimes);
              widget.current?.context.history?.push({
                label: "Cài đặt vị thế",
                undo: () => applyBoth(prevDisplay, prevDraft, prevTimes),
                redo: () => applyBoth(nextDisplay, afterDraft, nextTimes),
              });
            }}
          />
        )}
      </>
    );
  },
);
