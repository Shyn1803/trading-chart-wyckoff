import { forwardRef, useEffect, useImperativeHandle, useRef } from "react";
import {
  createWidget,
  DEFAULT_RANGES,
  mountSettingsDialog,
  type Widget,
} from "openalgo-charts/widget";
import {
  intervalToSeconds,
  type Bar,
  type PriceLine,
  type Chart,
} from "openalgo-charts";
import "openalgo-charts/indicators";
import "./drawingTools";
import { chartLabel } from "./chartLabels";
import { attachCanvasBackground, chartStorage, gridDefaults } from "./canvasSettings";
import { attachTimeAxis, timeAxisHeight } from "./timeAxis";
import { WyckoffOverlay } from "./WyckoffOverlay";
import { TradeOverlay } from "./TradeOverlay";
import { CandleOverlay } from "./CandleOverlay";
import { PlanWindow } from "./PlanWindow";
import { manualPositionLevels } from "./positionLevels";
import { chartTargets, planEnded } from "../lib/planLifecycle";
import { chartTheme, overlayPalette, type ChartBackground } from "./theme";
import type { Analysis, Candle, Layers, Plan, SymbolCode } from "../lib/types";
import { isGoldStrategy } from "../lib/types";
import { price } from "../lib/format";

export interface ChartHandle {
  indicators: () => void;
  settings: () => void;
  fit: () => void;
  capture: () => void;
  focus: (time: number) => boolean;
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
  onPriceCountdownChange: (value: boolean) => void;
  onEvent: (id: string) => void;
  onPlan?: (plan: Plan) => void;
  onEditPlan: (field: string, value: number) => void;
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
    const bracket = useRef<PlanWindow | null>(null);
    const latest = useRef(props);
    latest.current = props;
    const previousBars = useRef<Candle[]>([]),
      lines = useRef<PriceLine[]>([]),
      initialized = useRef(false);
    const linePlanId = useRef<string | null>(null);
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
          const value = event.price;
          if (event.paneIndex !== widget.current?.chart.primaryPaneIndex() ||
            value === null || !Number.isFinite(value) ||
            !["empty", "series", "primitive"].includes(event.target.kind)) return [objects];
          const formatted = price(value);
          return [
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
      const candleLayer = new CandleOverlay();
      candles.current = candleLayer;
      w.chart.addPrimitive(candleLayer);
      const tradeLayer = new TradeOverlay();
      trades.current = tradeLayer;
      w.chart.addPrimitive(tradeLayer);
      const planWindow = new PlanWindow(w.chart);
      bracket.current = planWindow;
      w.chart.addPrimitive(planWindow);
      w.chart.addPrimitive(manualPositionLevels(w.draw, props.timeframe), { anchor: "primary-pane" });
      const offClick = w.chart.on("click", (e) => {
        if (e.id?.startsWith("trade:")) {
          const plan = (latest.current.markerPlans ?? latest.current.analysis?.plans)?.find(
            (p) => p.id === e.id!.slice(6),
          );
          if (plan) latest.current.onPlan?.(plan);
          return;
        }
        if (e.id?.includes(":") && !e.id.startsWith("plan-line:") && !e.id.startsWith("draw:"))
          latest.current.onEvent(e.id);
      });
      const offDrag = w.chart.subscribeDrag((id, value) => {
        if (id.startsWith("plan-line:"))
          latest.current.onEditPlan(id.slice(10), value);
      });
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
        if (!w.chart.indicators().length) {
          w.chart.addIndicator("ema", { period: 20 });
        }
        latest.current.onReady?.();
      });
      return () => {
        offTimeAxis();
        offCanvas?.();
        offClick();
        offDrag();
        offHover();
        offPan();
        w.destroy();
        widget.current = null;
        overlay.current = null;
        candles.current = null;
        trades.current = null;
        bracket.current = null;
        lines.current = [];
        linePlanId.current = null;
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
          countdownEnd === null ? 0 : countdownEnd * 1000 - Date.now();
        let expected = props.priceCountdown && remaining > 0;
        const setCountdown = (enabled: boolean) => {
          expected = enabled;
          if (!!w.chart.axisChromeOptions().barCountdown !== enabled) {
            w.chart.setAxisChromeOptions({ barCountdown: enabled });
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
            (countdownEnd === null || Date.now() >= countdownEnd * 1000)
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
      overlay.current?.update(
        props.analysis,
        props.layers,
        props.plan,
        props.selectedEvent,
        props.theme,
      );
      const actionPlans = (
        props.markerPlans ??
        props.analysis?.plans ??
        []
      ).filter((p) => p.id !== props.plan?.id);
      if (props.plan) actionPlans.push(props.plan);
      trades.current?.update(
        props.layers.plans ? actionPlans : [],
        props.plan,
        props.theme,
        props.bars[0]?.time ?? Infinity,
        props.bars.at(-1)?.time ?? -Infinity,
      );
      bracket.current?.update(
        props.layers.plans ? props.plan : null,
        props.theme,
        props.bars[0]?.time ?? Infinity,
        props.bars.at(-1)?.time ?? -Infinity,
      );
      const ended = props.plan
        ? planEnded(props.plan, props.bars.at(-1)?.time ?? -Infinity)
        : false;
      if (
        !props.plan ||
        !props.layers.plans ||
        linePlanId.current !== props.plan.id ||
        ended
      ) {
        for (const line of lines.current) w.chart.removePrimitive(line);
        lines.current = [];
        linePlanId.current = null;
      }
      if (props.plan && props.layers.plans && !ended) {
        const p = props.plan;
        const palette = overlayPalette(props.theme);
        const compact = isGoldStrategy(p.strategy);
        const stateLabel = p.manual ? "SIM" : p.eligible ? "REF" : "W";
        const levels = [
          {
            field: "entry",
            value: p.entry,
            color: palette.entry,
            label: compact ? "ENTRY" : "E",
          },
          {
            field: "stop",
            value: p.stop,
            color: palette.loss,
            label: "SL",
          },
          ...chartTargets(p).map((value, index) => ({
            field: `target${index}`,
            value,
            color: palette.profit,
            label: `TP${index + 1}`,
          })),
        ];
        for (const [index, level] of levels.entries()) {
          const leftLabel = compact
            ? undefined
            : index > 2
              ? "EXT"
              : stateLabel;
          const existing = lines.current[index];
          if (existing) {
            existing.setPrice(level.value);
            existing.setOptions({
              label: price(level.value),
              leftLabel,
              color: level.color,
            });
            continue;
          }
          const line = w.chart.addPriceLine({
            id: `plan-line:${level.field}`,
            price: level.value,
            color: level.color,
            label: price(level.value),
            badge: level.label,
            leftLabel,
            lineStyle: "dashed",
            extentFromRight: 0.37,
            cursor: "ns-resize",
            closeButton: false,
          });
          lines.current.push(line);
        }
        linePlanId.current = p.id;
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
    return (
      <div
        ref={host}
        className="chart-canvas"
        data-testid={props.compact ? "secondary-chart" : "primary-chart"}
        onPointerLeave={() => bracket.current?.setHover(null)}
      />
    );
  },
);
