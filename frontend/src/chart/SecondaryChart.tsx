import { CandlestickChart, LoaderCircle } from "lucide-react";
import { ChartPane, type ChartHandle } from "./ChartPane";
import { useMarket } from "./useMarket";
import { biasLabel } from "../lib/format";
import type { SymbolCode, Layers } from "../lib/types";
import { forwardRef } from "react";
export const SecondaryChart = forwardRef<
  ChartHandle,
  {
    symbol: SymbolCode;
    strategy: "legacy" | "retest-v2";
    timeframe: string;
    theme: "dark" | "light";
    layers: Layers;
    onReady: () => void;
  }
>(function SecondaryChart(
  { symbol, timeframe, strategy, theme, layers, onReady },
  ref,
) {
  const { snapshot, loading } = useMarket(symbol, timeframe, strategy);
  return (
    <div className="secondary-chart-wrap">
      <div className="secondary-caption">
        <CandlestickChart size={13} />
        <b>
          {symbol} · {timeframe.toUpperCase()}
        </b>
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
        replay={false}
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
