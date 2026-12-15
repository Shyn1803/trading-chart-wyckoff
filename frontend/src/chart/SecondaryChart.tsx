import { CandlestickChart, LoaderCircle } from "lucide-react";
import { ChartPane, type ChartHandle } from "./ChartPane";
import { useMarket } from "./useMarket";
import { biasLabel } from "../lib/format";
import type { SymbolCode, Layers, Strategy } from "../lib/types";
import { forwardRef } from "react";
import type { ChartBackground } from "./theme";
export const SecondaryChart = forwardRef<
  ChartHandle,
  {
    symbol: SymbolCode;
    strategy: Strategy;
    timeframe: string;
    theme: "dark" | "light";
    background: ChartBackground;
    onBackgroundChange: (value: ChartBackground) => void;
    layers: Layers;
    priceCountdown: boolean;
    onPriceCountdownChange: (value: boolean) => void;
    onReady: () => void;
  }
>(function SecondaryChart(
  {
    symbol,
    timeframe,
    strategy,
    theme,
    background,
    onBackgroundChange,
    layers,
    priceCountdown,
    onPriceCountdownChange,
    onReady,
  },
  ref,
) {
  const { snapshot, loading } = useMarket(symbol, timeframe, strategy);
  return (
    <div className="secondary-chart-wrap">
      <div className="secondary-caption">
        <CandlestickChart size={13} />
        <b>{timeframe.toUpperCase()}</b>
        <span className="muted">
          {snapshot
            ? biasLabel[snapshot.analysis.summary.bias]
            : "Đang kết nối…"}
        </span>
      </div>
      <ChartPane
        ref={ref}
        symbol={symbol}
        source={snapshot?.source ?? "pending"}
        timeframe={timeframe}
        bars={snapshot?.bars ?? []}
        analysis={snapshot?.analysis ?? null}
        layers={{ ...layers, plans: false }}
        plan={null}
        selectedEvent={null}
        theme={theme}
        background={background}
        onBackgroundChange={onBackgroundChange}
        replay={false}
        priceCountdown={priceCountdown}
        countdownLive={snapshot?.status === "live"}
        clockOffset={
          snapshot?.server_time && snapshot.received_at && Math.abs(snapshot.server_time - snapshot.received_at) > 15 && Math.abs(snapshot.server_time - snapshot.received_at) <= 300
            ? snapshot.server_time - snapshot.received_at
            : 0
        }
        onPriceCountdownChange={onPriceCountdownChange}
        onEvent={() => {}}
        onEditPlan={() => {}}
        onLoadOlder={() => {}}
        onReady={onReady}
        compact
      />
      {loading && (
        <div className="chart-loading">
          <LoaderCircle size={20} className="spin" />
        </div>
      )}
    </div>
  );
});
