import { Crosshair } from "lucide-react";
import { lifecycle } from "../lib/planLifecycle";
import { date, dateWithinSession, price } from "../lib/format";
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
              {date(plan.reference_outcome.warning_signal.confirmed_at)}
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
        {l.entryTime && (
          <li>
            <span>Vào tham chiếu</span>
            <b className="mono">
              {dateWithinSession(l.entryTime, plan.confirmed_at)}
            </b>
          </li>
        )}
        {l.exitTime && (
          <li>
            <span>Thoát tham chiếu</span>
            <b className="mono">
              {l.exitPrice === null ? "Chưa rõ giá" : price(l.exitPrice)} ·{" "}
              {dateWithinSession(l.exitTime, plan.confirmed_at)}
            </b>
          </li>
        )}
      </ol>
      {l.cancelledTime && (
        <div className="lifecycle-note">
          <span>Thời điểm hủy</span>
          <b className="mono">
            {dateWithinSession(l.cancelledTime, plan.confirmed_at)}
          </b>
        </div>
      )}
      {l.uncertainTime && (
        <div className="lifecycle-note">
          <span>Nến chưa rõ thứ tự</span>
          <b className="mono">
            {dateWithinSession(l.uncertainTime, plan.confirmed_at)}
          </b>
        </div>
      )}
      {(l.entryTime || l.exitTime || l.uncertainTime) && (
        <div className="lifecycle-actions">
          {l.entryTime && (
            <button
              className="text-button"
              onClick={() => onFocus(l.entryTime!)}
            >
              <Crosshair size={13} />
              Xem nến vào
            </button>
          )}
          {l.exitTime && (
            <button
              className="text-button"
              onClick={() => onFocus(l.exitTime!)}
            >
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
      )}
      <small>
        UTC+7 · Thời gian là đầu nến chứa điểm chạm, kết quả xác nhận sau khi
        nến đóng. Không phải giao dịch thực.
      </small>
    </div>
  );
}
