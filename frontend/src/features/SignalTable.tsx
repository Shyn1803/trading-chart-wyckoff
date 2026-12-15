import { Check, Crosshair, Download, ListFilter, X } from "lucide-react";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { getInstrument, type Plan } from "../lib/types";
import { date, dateWithinSession, price } from "../lib/format";
import { lifecycle } from "../lib/planLifecycle";
import { PatternDialog } from "./PatternDialog";

function statusTone(plan: Plan, state: ReturnType<typeof lifecycle>) {
  if (plan.manual || plan.status === "manual") return "manual";
  if (plan.eligible && plan.status === "confirmed") return "warning";
  if (plan.eligible && plan.status === "tracking" && plan.reference_outcome?.warning_signal) return "warning";
  return plan.status === "expired" ? "neutral" : state.tone;
}

type SignalEntry = { plan: Plan; state: ReturnType<typeof lifecycle> };
type ColumnValue = (entry: SignalEntry) => string | number | undefined;
type ColumnFilter = { from: string; to?: string };
const choiceColumns = ["setup", "status"] as const;
type ChoiceColumn = (typeof choiceColumns)[number];
type FilterColumn = { label: string; value: ColumnValue; numeric?: boolean; choice?: ChoiceColumn };
const emptyFilter: ColumnFilter = { from: "" };
const emptySelections: Record<ChoiceColumn, ReadonlySet<string>> = { setup: new Set(), status: new Set() };

const entryTime = ({ plan, state }: SignalEntry) =>
  state.entryTime ? dateWithinSession(state.entryTime, plan.confirmed_at) : "Chưa vào";
const exitTime = ({ plan, state }: SignalEntry) => {
  if (state.exitTime) {
    const dec = getInstrument(plan.symbol).decimals;
    const value = state.exitPrice === null ? "Chưa rõ giá" : price(state.exitPrice, dec);
    return `${value} · ${dateWithinSession(state.exitTime, plan.confirmed_at)}`;
  }
  const time = state.cancelledTime ?? state.uncertainTime;
  return time ? dateWithinSession(time, plan.confirmed_at) : "—";
};

function rawR({ plan, state }: SignalEntry, livePrice?: number): { value: number; live: boolean } | undefined {
  if (plan.strategy === "candle-pattern" || state.entryTime === null) {
    return undefined;
  }
  const closed = state.exitTime !== null && state.exitPrice !== null;
  const targetPrice = closed ? state.exitPrice! : livePrice;
  if (targetPrice === undefined || !Number.isFinite(targetPrice)) {
    return undefined;
  }
  const entryPrice = plan.reference_outcome?.entry_price ?? plan.entry;
  const risk = Math.abs(entryPrice - plan.stop);
  if (!Number.isFinite(risk) || risk <= 0) return undefined;
  const sign = plan.direction === "BUY" ? 1 : -1;
  return { value: ((targetPrice - entryPrice) * sign) / risk, live: !closed };
}

function formatR(value: number) {
  return `${value > 0 ? "+" : ""}${value.toFixed(2)}R`;
}

function matchesFilter(value: string | number | undefined, column: FilterColumn, filter: ColumnFilter) {
  if (!filter.from.trim() && !filter.to?.trim()) return true;
  if (column.numeric) {
    return typeof value === "number" &&
      (!filter.from || value >= Number(filter.from)) &&
      (!filter.to || value <= Number(filter.to));
  }
  return String(value ?? "").toLocaleLowerCase("vi").includes(filter.from.trim().toLocaleLowerCase("vi"));
}

export function SignalTable({
  plans,
  selected,
  onSelect,
  history = false,
  spreadAdjusted = false,
  livePrice,
  exportHost,
  summary,
}: {
  plans: Plan[];
  selected: string | null;
  onSelect: (p: Plan) => void;
  history?: boolean;
  spreadAdjusted?: boolean;
  livePrice?: number;
  exportHost?: HTMLElement | null;
  summary?: ReactNode;
}) {
  const [filters, setFilters] = useState<Record<string, ColumnFilter>>({});
  const [selections, setSelections] = useState(emptySelections);
  const [shownPattern, setShownPattern] = useState<Plan | null>(null);
  const body = useRef<HTMLTableSectionElement>(null);
  const columns = {
    confirmed: { label: "Xác nhận (UTC+7)", value: ({ plan }) => date(plan.confirmed_at) },
    setup: { label: "Setup", value: ({ plan }) => plan.setup, choice: "setup" },
    entry: { label: "Entry", value: ({ plan }) => plan.entry, numeric: true },
    stop: { label: "Stop Loss", value: ({ plan }) => plan.stop, numeric: true },
    target: { label: "TP1", value: ({ plan }) => plan.targets[0], numeric: true },
    ratio: { label: spreadAdjusted ? "R:R sau spread" : "R:R", value: ({ plan }) => spreadAdjusted ? plan.net_rr : plan.rr, numeric: true },
    score: { label: "Điểm", value: ({ plan }) => plan.score, numeric: true },
    status: { label: "Trạng thái", value: ({ state }) => state.title, choice: "status" },
    entryTime: { label: "Vào tham chiếu", value: entryTime },
    exitTime: { label: "Kết thúc", value: exitTime },
    resultR: { label: "Lời/Lỗ (R)", value: (entry) => rawR(entry, livePrice)?.value, numeric: true },
  } satisfies Record<string, FilterColumn>;
  type Column = keyof typeof columns;
  const [openColumn, setOpenColumn] = useState<Column | null>(null);
  const popoverId = useId();
  const filterPopover = useRef<HTMLDivElement>(null);
  const filterTrigger = useRef<HTMLButtonElement | null>(null);
  useEffect(() => {
    if (openColumn) filterPopover.current?.querySelector<HTMLElement>('input, [aria-pressed="true"]')?.focus();
  }, [openColumn]);
  const activeFilters = (Object.keys(filters) as Column[]).filter((key) => filters[key].from.trim() || filters[key].to?.trim());
  const entries = plans.map((plan) => ({ plan, state: lifecycle(plan) }));
  const filtered = entries.filter((entry) =>
    choiceColumns.every((key) => !selections[key].size || selections[key].has(columns[key].value(entry))) &&
    activeFilters.every((key) => matchesFilter(columns[key].value(entry), columns[key], filters[key])),
  );
  const hasActiveFilters = activeFilters.length > 0 || choiceColumns.some((key) => selections[key].size > 0);
  const activeColumn = openColumn;
  const column: FilterColumn | undefined = activeColumn ? columns[activeColumn] : undefined;
  const currentFilter = activeColumn ? filters[activeColumn] ?? emptyFilter : emptyFilter;
  const choice = column?.choice;
  const choiceCounts = new Map<string, number>();
  if (choice) {
    for (const entry of entries) {
      const value = columns[choice].value(entry);
      choiceCounts.set(value, (choiceCounts.get(value) ?? 0) + 1);
    }
    for (const value of selections[choice]) {
      if (!choiceCounts.has(value)) choiceCounts.set(value, 0);
    }
  }
  const choiceOptions = [["", entries.length] as const, ...[...choiceCounts].sort(([a], [b]) => a.localeCompare(b, "vi"))];

  const showR = plans.some((p) => p.strategy !== "candle-pattern");
  const closedRs = showR
    ? filtered
        .map((entry) => rawR(entry, livePrice))
        .filter((v): v is { value: number; live: boolean } => v !== undefined && !v.live)
        .map((v) => v.value)
    : [];
  const totalRawR = closedRs.reduce((sum, v) => sum + v, 0);
  const winCount = closedRs.filter((v) => v > 0).length;
  const lossCount = closedRs.filter((v) => v < 0).length;
  const winRate = closedRs.length ? (winCount / closedRs.length) * 100 : 0;

  const newest = [...filtered].reverse();
  const selectedIndex = newest.findIndex(({ plan }) => plan.id === selected);
  // Dòng đang chọn có thể nằm ngoài 80 dòng mới nhất.
  const shown = newest.slice(0, Math.max(80, selectedIndex + 1));
  const hiddenByFilter = selectedIndex < 0 && entries.some(({ plan }) => plan.id === selected);

  useEffect(() => {
    if (!hiddenByFilter) return;
    setFilters({});
    setSelections(emptySelections);
    // Chỉ bỏ lọc khi đổi lựa chọn, không phải khi người dùng đang gõ bộ lọc.
  }, [selected]);

  useEffect(() => {
    const row = selected
      ? [...(body.current?.rows ?? [])].find((item) => item.dataset.planId === selected)
      : undefined;
    const scroller = row?.closest(".bottom-content");
    if (!row || !scroller) return;
    const offset = row.getBoundingClientRect().top - scroller.getBoundingClientRect().top;
    scroller.scrollTo({ top: scroller.scrollTop + offset - (scroller.clientHeight - row.offsetHeight) / 2 });
  }, [selected, hiddenByFilter]);

  function toggleChoice(key: ChoiceColumn, value: string) {
    setSelections((previous) => {
      const next = new Set(previous[key]);
      if (!value) next.clear();
      else if (next.has(value)) next.delete(value);
      else next.add(value);
      return { ...previous, [key]: next };
    });
  }

  function closeFilter() {
    filterPopover.current?.hidePopover();
    filterTrigger.current?.focus();
  }

  function updateFilter(field: keyof ColumnFilter, value: string) {
    if (activeColumn) setFilters({ ...filters, [activeColumn]: { ...currentFilter, [field]: value } });
  }

  function header(key: Column) {
    const { label, choice }: FilterColumn = columns[key];
    const filtered = choice ? selections[choice].size > 0 : activeFilters.includes(key);
    return (
      <th scope="col">
        <span className="signal-column-title">
          {label}
          {!history && (
            <button
              type="button"
              className={`column-filter-button${filtered ? " is-filtered" : ""}`}
              aria-label={`Lọc ${label}`}
              aria-expanded={openColumn === key}
              aria-controls={popoverId}
              title={`Lọc ${label}`}
              onClick={(e) => {
                const popup = filterPopover.current;
                if (!popup) return;
                if (openColumn === key && popup.matches(":popover-open")) {
                  popup.hidePopover();
                  return;
                }
                const rect = e.currentTarget.getBoundingClientRect();
                filterTrigger.current = e.currentTarget;
                popup.style.left = `${Math.max(8, Math.min(window.innerWidth - 238, rect.right - 230))}px`;
                const below = window.innerHeight - rect.bottom;
                const above = rect.top >= below;
                popup.style.top = above ? "auto" : `${rect.bottom + 5}px`;
                popup.style.bottom = above ? `${window.innerHeight - rect.top + 5}px` : "auto";
                popup.style.maxHeight = `${Math.max(96, (above ? rect.top : below) - 12)}px`;
                setOpenColumn(key);
                if (!popup.matches(":popover-open")) popup.showPopover();
              }}
            >
              <ListFilter size={12} aria-hidden="true" />
            </button>
          )}
        </span>
      </th>
    );
  }

  function download() {
    const rows = [
      [
        "symbol",
        "source",
        "timeframe",
        "setup",
        "direction",
        "entry",
        "sl",
        "tp1",
        "rr",
        "score",
        "status",
        "confirmed_at",
        "reference_entry_at",
        "reference_exit_at",
        "reference_exit_price",
        "reference_outcome",
        "cancelled_at",
        "uncertain_bar_at",
        "exit_reason",
        "exit_event_ids",
        "exit_decision_at",
        "net_rr",
        "r_raw",
        "volume_available",
        "volume_confirmed",
      ],
      ...filtered.map((entry) => {
        const { plan: p, state } = entry;
        const rVal = rawR(entry, livePrice);
        return [
        p.symbol,
        p.source,
        p.timeframe,
        p.setup,
        p.direction,
        p.entry,
        p.stop,
        p.targets[0],
        p.rr,
        p.score,
        p.status,
        new Date(p.confirmed_at * 1000).toISOString(),
        state.entryTime
          ? new Date(state.entryTime * 1000).toISOString()
          : "",
        state.exitTime
          ? new Date(state.exitTime * 1000).toISOString()
          : "",
        state.exitPrice ?? "",
        p.eligible && !p.manual ? (p.reference_outcome?.outcome ?? "") : "",
        state.cancelledTime
          ? new Date(state.cancelledTime * 1000).toISOString()
          : "",
        state.uncertainTime
          ? new Date(state.uncertainTime * 1000).toISOString()
          : "",
        !p.manual && p.eligible
          ? (p.reference_outcome?.exit_signal?.reason ?? "")
          : "",
        !p.manual && p.eligible
          ? (p.reference_outcome?.exit_signal?.confirming_ids.join("|") ?? "")
          : "",
        !p.manual && p.eligible && p.reference_outcome?.exit_signal
          ? new Date(
              p.reference_outcome.exit_signal.confirmed_at * 1000,
            ).toISOString()
          : "",
        p.net_rr ?? "",
        rVal === undefined ? "" : Number(rVal.value.toFixed(4)),
        p.volume_available ?? "",
        p.volume_confirmed ?? "",
      ];
      }),
    ];
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob(
        [
          rows
            .map((r) =>
              r
                .map((v) => {
                  const s = String(v);
                  return /[",\n\r]/.test(s)
                    ? `"${s.replaceAll('"', '""')}"`
                    : s;
                })
                .join(","),
            )
            .join("\n"),
        ],
        {
          type: "text/csv;charset=utf-8",
        },
      ),
    );
    a.download = "wyckoff-signals.csv";
    a.click();
    URL.revokeObjectURL(a.href);
  }
  return (
    <div className="signal-table">
      {exportHost && plans.length > 0 && createPortal(
        <button
          type="button"
          className="text-button export-signals"
          aria-label="Xuất CSV"
          title="Xuất CSV"
          onClick={download}
          disabled={!filtered.length}
        >
          <Download size={14} aria-hidden="true" />
          <span>Xuất CSV</span>
        </button>,
        exportHost,
      )}
      {(summary || hasActiveFilters || (showR && filtered.length > 0)) && (
        <div className="table-caption">
          <div className="table-caption-left">
            {summary}
            {showR && filtered.length > 0 && (
              <span className="signal-r-summary" data-testid="signal-total-r">
                Tổng R raw:{" "}
                <strong className={`mono ${totalRawR > 0 ? "bullish" : totalRawR < 0 ? "bearish" : "muted"}`}>
                  {formatR(totalRawR)}
                </strong>
                <span className="muted">
                  {" "}· {closedRs.length} lệnh đóng
                  {closedRs.length > 0 && ` (${winCount} thắng / ${lossCount} thua · ${winRate.toFixed(1)}%)`}
                </span>
              </span>
            )}
          </div>
          {hasActiveFilters && (
            <button type="button" className="text-button" onClick={() => {
              setFilters({});
              setSelections(emptySelections);
            }}>
              <X size={13} /> Xóa bộ lọc
            </button>
          )}
        </div>
      )}
      {!history && <div
        id={popoverId}
        ref={filterPopover}
        className="column-filter-popover"
        popover="auto"
        onKeyDown={(event) => {
          if (event.key !== "Escape") return;
          event.preventDefault();
          event.stopPropagation();
          closeFilter();
        }}
        onToggle={(event) => {
          if (!event.currentTarget.matches(":popover-open")) setOpenColumn(null);
        }}
      >
        {column && (
          <>
            <strong>{column.label}</strong>
            {choice ? (
              <div className="signal-filter-options" role="group" aria-label={choice === "setup" ? "Lọc theo Setup" : "Lọc theo trạng thái"}>
                {choiceOptions.map(([value, count]) => {
                  const checked = value ? selections[choice].has(value) : selections[choice].size === 0;
                  return (
                    <button
                      key={value}
                      type="button"
                      aria-pressed={checked}
                      onClick={() => toggleChoice(choice, value)}
                    >
                      <span>{value || (choice === "setup" ? "Tất cả setup" : "Tất cả trạng thái")}</span>
                      <small>{count}</small>
                      {checked && <Check size={13} aria-hidden="true" />}
                    </button>
                  );
                })}
              </div>
            ) : column.numeric ? (
              <div className="column-filter-range">
                <input type="number" step="any" aria-label="Tối thiểu" placeholder="Từ" value={currentFilter.from} onChange={(e) => updateFilter("from", e.target.value)} />
                <input type="number" step="any" aria-label="Tối đa" placeholder="Đến" value={currentFilter.to ?? ""} onChange={(e) => updateFilter("to", e.target.value)} />
              </div>
            ) : (
              <input type="search" aria-label={`Tìm ${column.label}`} placeholder="Tìm trong cột" value={currentFilter.from} onChange={(e) => updateFilter("from", e.target.value)} />
            )}
            {!choice && <button type="button" className="text-button" onClick={() => {
              if (activeColumn) setFilters({ ...filters, [activeColumn]: emptyFilter });
              closeFilter();
            }}>
              Xóa lọc cột
            </button>}
          </>
        )}
      </div>}
      {plans.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {header("confirmed")}
                {history && <th>Thị trường</th>}
                {header("setup")}
                <th scope="col">Hướng</th>
                {header("entry")}
                {header("stop")}
                {header("target")}
                {header("ratio")}
                {!spreadAdjusted && header("score")}
                {header("status")}
                {showR && header("resultR")}
                {header("entryTime")}
                {header("exitTime")}
                <th />
              </tr>
            </thead>
            <tbody ref={body}>
              {shown
                .map((entry) => {
                  const { plan: p, state } = entry;
                  const dec = getInstrument(p.symbol).decimals;
                  const rInfo = rawR(entry, livePrice);
                  const rVal = rInfo?.value;
                  const rLive = rInfo?.live ?? false;
                  const netR = p.reference_outcome?.r;
                  return (
                    <tr
                      key={p.id}
                      data-plan-id={p.id}
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          onSelect(p);
                        }
                      }}
                      onClick={() => onSelect(p)}
                      className={p.id === selected ? "selected-row" : ""}
                      data-testid="signal-row"
                    >
                      <td className="mono muted">{date(p.confirmed_at)}</td>
                      {history && (
                        <td>
                          {p.symbol}{" "}
                          <small className="muted">{p.timeframe}</small>
                        </td>
                      )}
                      <td>
                        {p.candle_patterns ? (
                          <button
                            type="button"
                            className="pattern-name"
                            title="Xem hình mô hình nến"
                            onKeyDown={(e) => e.stopPropagation()}
                            onClick={(e) => {
                              e.stopPropagation();
                              setShownPattern(p);
                            }}
                          >
                            <b>{p.setup}</b>
                            <small>{p.candle_patterns[0].english}</small>
                          </button>
                        ) : (
                          <b>{p.setup}</b>
                        )}
                      </td>
                      <td>
                        <span
                          className={`table-direction ${p.direction === "BUY" ? "bullish" : "bearish"}`}
                        >
                          {p.direction}
                        </span>
                      </td>
                      <td className="mono">{price(p.entry, dec)}</td>
                      <td className="mono bearish">{price(p.stop, dec)}</td>
                      <td className="mono bullish">{price(p.targets[0], dec)}</td>
                      <td className="mono">
                        {spreadAdjusted
                          ? p.net_rr === undefined
                            ? "—"
                            : `1:${p.net_rr.toFixed(2)}`
                          : `1:${p.rr.toFixed(1)}`}
                      </td>
                      {!spreadAdjusted && (
                        <td><span className="table-score mono">{p.strategy === "candle-pattern" ? "—" : p.score}</span></td>
                      )}
                      <td>
                        <span
                          className="table-status"
                          data-tone={statusTone(p, state)}
                        >
                          {state.title}
                        </span>
                      </td>
                      {showR && (
                        <td
                          className={`mono signal-r-cell ${
                            rVal === undefined ? "muted" : rVal > 0 ? "bullish" : rVal < 0 ? "bearish" : "muted"
                          }`}
                          title={
                            rVal !== undefined && netR !== undefined
                              ? `${rLive ? "R tạm tính live" : "R raw"}: ${formatR(rVal)} · R sau spread: ${formatR(netR)}`
                              : undefined
                          }
                        >
                          {rVal === undefined ? "—" : rLive ? `${formatR(rVal)} (live)` : formatR(rVal)}
                        </td>
                      )}
                      <td className="mono">
                        {entryTime({ plan: p, state })}
                      </td>
                      <td className={`mono tone-${state.tone}`}>
                        {exitTime({ plan: p, state })}
                      </td>
                      <td>
                        <Crosshair size={12} />
                      </td>
                    </tr>
                  );
                })}
            </tbody>
            {showR && closedRs.length > 0 && (
              <tfoot>
                <tr className="signal-total-row">
                  <td colSpan={8 + (history ? 1 : 0) + (spreadAdjusted ? 0 : 1)}>
                    <b>Tổng cộng ({closedRs.length} lệnh đóng · {winCount} thắng / {lossCount} thua · {winRate.toFixed(1)}%)</b>
                  </td>
                  <td className={`mono signal-r-cell ${totalRawR > 0 ? "bullish" : totalRawR < 0 ? "bearish" : "muted"}`}>
                    <b>{formatR(totalRawR)}</b>
                  </td>
                  <td colSpan={3} />
                </tr>
              </tfoot>
            )}
          </table>
        </div>
      )}
      <PatternDialog plan={shownPattern} onClose={() => setShownPattern(null)} />
      {!filtered.length && (
        <div className="empty-inline">
          {hasActiveFilters
            ? "Không có tín hiệu khớp bộ lọc."
            : history
            ? "Chưa có kế hoạch trong nhật ký."
            : spreadAdjusted
              ? "Chưa có tín hiệu trong dữ liệu đã tải."
              : "Chưa có tín hiệu phù hợp với bộ lọc."}
        </div>
      )}
    </div>
  );
}
