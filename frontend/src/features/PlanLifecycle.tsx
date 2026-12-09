import { Crosshair } from "lucide-react";
import { lifecycle } from "../lib/planLifecycle";
import { date, price } from "../lib/format";
import type { Plan } from "../lib/types";

export function PlanLifecycle({
  plan,
  onFocus,
}: {
  plan: Plan;
  onFocus: (time: number) => void;
}) {
  const l = lifecycle(plan);
  return (
    <div
      className={`plan-lifecycle tone-${l.tone}`}
      data-testid="plan-lifecycle"
    >
      <strong>{l.title}</strong>
      <p>{l.action}</p>
      {!plan.manual &&
        plan.eligible &&
        plan.reference_outcome?.warning_signal && (
          <div className="structure-warning">
            <b>W · {plan.reference_outcome.warning_signal.kind}</b>
            <span>{plan.reference_outcome.warning_signal.reason}</span>
            <small>
              Xác nhận{" "}
              {date(plan.reference_outcome.warning_signal.confirmed_at)} · quy
              tắc thử nghiệm
            </small>
            <button
              className="text-button"
              onClick={() =>
                onFocus(plan.reference_outcome!.warning_signal!.time)
              }
            >
              <Crosshair size={13} />
              Xem nến cảnh báo
            </button>
          </div>
        )}
      <ol className="lifecycle-timeline">
        <li>
          <span>Xác nhận setup</span>
          <b className="mono">{date(plan.confirmed_at)}</b>
        </li>
        <li>
          <span>{l.entryTime ? "Vào tham chiếu" : "Entry chưa xác nhận"}</span>
          <b className="mono">
            {l.entryTime ? `${price(plan.entry)} · ${date(l.entryTime)}` : "—"}
          </b>
        </li>
        <li>
          <span>
            {plan.status === "cancelled" ? "Hủy kịch bản" : "Thoát tham chiếu"}
          </span>
          <b className="mono">
            {l.exitTime
              ? `${l.exitPrice === null ? "Chưa rõ giá" : price(l.exitPrice)} · ${date(l.exitTime)}`
              : "Chưa có"}
          </b>
        </li>
      </ol>
      {l.cancelledTime && (
        <div className="lifecycle-note">
          <span>Thời điểm hủy</span>
          <b className="mono">{date(l.cancelledTime)}</b>
        </div>
      )}
      {l.uncertainTime && (
        <div className="lifecycle-note">
          <span>Nến chưa rõ thứ tự</span>
          <b className="mono">{date(l.uncertainTime)}</b>
        </div>
      )}
      <div className="lifecycle-actions">
        {l.entryTime && (
          <button className="text-button" onClick={() => onFocus(l.entryTime!)}>
            <Crosshair size={13} />
            Xem nến vào
          </button>
        )}
        {l.exitTime && (
          <button className="text-button" onClick={() => onFocus(l.exitTime!)}>
            <Crosshair size={13} />
            Xem nến thoát
          </button>
        )}
        {l.uncertainTime && (
          <button
            className="text-button"
            onClick={() => onFocus(l.uncertainTime!)}
          >
            <Crosshair size={13} />
            Xem nến chưa rõ
          </button>
        )}
      </div>
      <small>
        UTC+7 · Thời gian là đầu nến chứa điểm chạm, kết quả xác nhận sau khi
        nến đóng. Không phải giao dịch thực.
      </small>
    </div>
  );
}
