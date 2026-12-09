import { forwardRef, useEffect, useImperativeHandle, useRef } from "react";
import { createWidget, type Widget } from "openalgo-charts/widget";
import {
  darkTheme,
  type Bar,
  type PriceLine,
  type Chart,
} from "openalgo-charts";
import "openalgo-charts/indicators";
import { WyckoffOverlay } from "./WyckoffOverlay";
import { TradeOverlay } from "./TradeOverlay";
import { PlanWindow } from "./PlanWindow";
import { planEnded } from "../lib/planLifecycle";
import { chartTheme, overlayPalette } from "./theme";
import type { Analysis, Candle, Layers, Plan, SymbolCode } from "../lib/types";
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
  replay: boolean;
  onEvent: (id: string) => void;
  onEditPlan: (field: string, value: number) => void;
  onLoadOlder: () => void;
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

export const ChartPane = forwardRef<ChartHandle, Props>(
  function ChartPane(props, ref) {
    const host = useRef<HTMLDivElement>(null),
      widget = useRef<Widget | null>(null),
      overlay = useRef<WyckoffOverlay | null>(null);
    const trades = useRef<TradeOverlay | null>(null);
    const bracket = useRef<PlanWindow | null>(null);
    const latest = useRef(props);
    latest.current = props;
    const previousBars = useRef<Candle[]>([]),
      lines = useRef<PriceLine[]>([]),
      initialized = useRef(false);
    const linePlanId = useRef<string | null>(null);
    useImperativeHandle(
      ref,
      () => ({
        indicators: () => widget.current?.openIndicatorPicker(),
        settings: () => widget.current?.openSettings(),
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
          ctx.fillStyle =
            latest.current.theme === "dark" ? "#0c1118" : "#f6f8fa";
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
        theme: darkTheme,
        topbar: false,
        statusline: false,
        bottombar: !props.compact,
        panels: false,
        typingNavigation: false,
        branding: false,
        persist: props.replay
          ? false
          : `wyckoff:${props.source}:${props.symbol}:${props.timeframe}:${props.compact ? "secondary" : "primary"}`,
        storage: localStorage,
        timezone: "Asia/Ho_Chi_Minh",
        priceFormatter: price,
        lookbackBars: 1000,
        mobile: "auto",
        priceScale: { marginTop: 0.12, marginBottom: 0.15 },
        ariaLabel: `Biểu đồ ${props.symbol} ${props.timeframe}`,
      });
      widget.current = w;
      initialized.current = false;
      previousBars.current = [];
      const layer = new WyckoffOverlay(null, latest.current.layers, null, null);
      overlay.current = layer;
      w.chart.addPrimitive(layer);
      const tradeLayer = new TradeOverlay();
      trades.current = tradeLayer;
      w.chart.addPrimitive(tradeLayer);
      const planWindow = new PlanWindow(w.chart);
      bracket.current = planWindow;
      w.chart.addPrimitive(planWindow);
      w.chart.setNavigationOptions({ mousePan: "both", panEnabled: true });
      const offClick = w.chart.on("click", (e) => {
        if (e.id?.startsWith("trade:")) {
          const plan = latest.current.analysis?.plans.find(
            (p) => p.id === e.id!.slice(6),
          );
          if (plan) latest.current.onEvent(plan.event_id);
          return;
        }
        if (e.id?.includes(":") && !e.id.startsWith("plan-line:"))
          latest.current.onEvent(e.id);
      });
      const offDrag = w.chart.subscribeDrag((id, value) => {
        if (id.startsWith("plan-line:"))
          latest.current.onEditPlan(id.slice(10), value);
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
        w.setTheme(chartTheme(latest.current.theme));
        w.chart.setNavigationOptions({ mousePan: "both", panEnabled: true });
        if (!w.chart.indicators().length) {
          w.chart.addIndicator("ema", { period: 20 });
        }
        latest.current.onReady?.();
      });
      return () => {
        offClick();
        offDrag();
        offPan();
        w.destroy();
        widget.current = null;
        overlay.current = null;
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
      w.setTheme(chartTheme(props.theme));
    }, [props.theme, props.symbol, props.timeframe]);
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
          to: now.length + (host.current!.clientWidth < 600 ? 8 : 18),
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
        const stateLabel = p.manual
          ? "Chỉnh tay"
          : !p.eligible
            ? "Theo dõi"
            : [
                  "target_hit",
                  "invalidated",
                  "ambiguous",
                  "ambiguous_entry",
                  "expired",
                  "cancelled",
                ].includes(p.status)
              ? "Lịch sử"
              : "Tham chiếu";
        const levels = [
          {
            field: "entry",
            value: p.entry,
            color: palette.entry,
            label: "ENTRY",
          },
          {
            field: "stop",
            value: p.stop,
            color: palette.loss,
            label: "CẮT SL",
          },
          ...p.targets.map((value, i) => ({
            field: `target${i}`,
            value,
            color: palette.profit,
            label: i === 0 ? "CHỐT TP1" : `TP${i + 1}`,
          })),
        ];
        for (const [index, level] of levels.entries()) {
          const existing = lines.current[index];
          if (existing) {
            existing.setPrice(level.value);
            existing.setOptions({
              label: price(level.value),
              leftLabel: index > 2 ? "Mở rộng" : stateLabel,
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
            leftLabel: index > 2 ? "Mở rộng" : stateLabel,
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
      />
    );
  },
);
