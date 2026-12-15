const STORAGE_KEY = "wyckoff:floating-toolbar-pos";
export const TOOLBAR_POS_EVENT = "wyckoff:toolbar-pos-changed";

export interface SavedToolbarPos {
  x: number;
  y: number;
}

export function loadFloatingToolbarPos(): SavedToolbarPos | null {
  try {
    const raw = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "null");
    if (
      raw &&
      typeof raw === "object" &&
      typeof raw.x === "number" &&
      Number.isFinite(raw.x) &&
      typeof raw.y === "number" &&
      Number.isFinite(raw.y)
    ) {
      return { x: raw.x, y: raw.y };
    }
  } catch {}
  return null;
}

export function saveFloatingToolbarPos(pos: SavedToolbarPos | null) {
  try {
    if (pos) localStorage.setItem(STORAGE_KEY, JSON.stringify(pos));
    else localStorage.removeItem(STORAGE_KEY);
  } catch {}
  window.dispatchEvent(new CustomEvent(TOOLBAR_POS_EVENT));
}

function railOffset(hostEl: HTMLElement): number {
  const rail = hostEl.querySelector(".oac-rail") as HTMLElement | null;
  if (!rail || rail.classList.contains("is-collapsed")) return 8;
  return Math.max(8, rail.getBoundingClientRect().width + 6);
}

/** Computes unified (left, top) relative to barEl's offsetParent (or hostEl). */
export function computeUnifiedToolbarCoords(
  hostEl: HTMLElement,
  barEl: HTMLElement,
  overridePos?: SavedToolbarPos | null,
): { left: number; top: number; hostX: number; hostY: number } {
  const hostRect = hostEl.getBoundingClientRect();
  const parentEl = (barEl.offsetParent as HTMLElement | null) ?? hostEl;
  const parentRect = parentEl.getBoundingClientRect();
  const barW = barEl.offsetWidth || 320;
  const barH = barEl.offsetHeight || 36;
  const minLeft = railOffset(hostEl);
  const maxX = Math.max(minLeft, hostRect.width - barW - 8);
  const maxY = Math.max(8, hostRect.height - barH - 8);

  const saved = overridePos === undefined ? loadFloatingToolbarPos() : overridePos;
  const rawX = saved ? saved.x : minLeft + (hostRect.width - minLeft - barW) / 2;
  const rawY = saved ? saved.y : 14;
  const hostX = Math.round(Math.max(8, Math.min(Math.max(8, hostRect.width - barW - 8), rawX)));
  const hostY = Math.round(Math.max(8, Math.min(maxY, rawY)));
  const clampedDefaultX = Math.round(Math.max(minLeft, Math.min(maxX, hostX)));
  const finalX = saved ? hostX : clampedDefaultX;

  return {
    left: Math.round(hostRect.left - parentRect.left + finalX),
    top: Math.round(hostRect.top - parentRect.top + hostY),
    hostX: finalX,
    hostY,
  };
}

export function applyUnifiedToolbarCssVars(hostEl: HTMLElement, barEl: HTMLElement) {
  const { left, top } = computeUnifiedToolbarCoords(hostEl, barEl);
  const nextLeft = `${left}px`;
  const nextTop = `${top}px`;
  if (barEl.dataset.tvPositioned !== "1") barEl.dataset.tvPositioned = "1";
  if (barEl.style.getPropertyValue("--wyckoff-bar-left") !== nextLeft) {
    barEl.style.setProperty("--wyckoff-bar-left", nextLeft);
  }
  if (barEl.style.getPropertyValue("--wyckoff-bar-top") !== nextTop) {
    barEl.style.setProperty("--wyckoff-bar-top", nextTop);
  }
}

export function attachGripDrag(
  gripEl: HTMLElement,
  barEl: HTMLElement,
  getHostEl: () => HTMLElement | null,
  applyPos: (left: number, top: number) => void,
): () => void {
  let drag: { startX: number; startY: number; origHostX: number; origHostY: number } | null = null;

  const onDown = (e: PointerEvent) => {
    if (e.button !== 0) return;
    const hostEl = getHostEl();
    if (!hostEl) return;
    e.preventDefault();
    e.stopPropagation();
    const cur = computeUnifiedToolbarCoords(hostEl, barEl);
    drag = {
      startX: e.clientX,
      startY: e.clientY,
      origHostX: cur.hostX,
      origHostY: cur.hostY,
    };
    gripEl.style.cursor = "grabbing";
    try {
      gripEl.setPointerCapture(e.pointerId);
    } catch {}
  };

  const onMove = (e: PointerEvent) => {
    if (!drag) return;
    const hostEl = getHostEl();
    if (!hostEl) return;
    const hostRect = hostEl.getBoundingClientRect();
    const barW = barEl.offsetWidth || 320;
    const barH = barEl.offsetHeight || 36;
    const nextX = Math.max(8, Math.min(hostRect.width - barW - 8, drag.origHostX + (e.clientX - drag.startX)));
    const nextY = Math.max(8, Math.min(hostRect.height - barH - 8, drag.origHostY + (e.clientY - drag.startY)));
    const coords = computeUnifiedToolbarCoords(hostEl, barEl, { x: nextX, y: nextY });
    applyPos(coords.left, coords.top);
  };

  const onUp = (e: PointerEvent) => {
    if (!drag) return;
    const hostEl = getHostEl();
    gripEl.style.cursor = "grab";
    try {
      if (gripEl.hasPointerCapture(e.pointerId)) gripEl.releasePointerCapture(e.pointerId);
    } catch {}
    if (hostEl) {
      const hostRect = hostEl.getBoundingClientRect();
      const barW = barEl.offsetWidth || 320;
      const barH = barEl.offsetHeight || 36;
      const nextX = Math.max(8, Math.min(hostRect.width - barW - 8, drag.origHostX + (e.clientX - drag.startX)));
      const nextY = Math.max(8, Math.min(hostRect.height - barH - 8, drag.origHostY + (e.clientY - drag.startY)));
      saveFloatingToolbarPos({ x: Math.round(nextX), y: Math.round(nextY) });
    }
    drag = null;
  };

  const onDblClick = (e: MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    saveFloatingToolbarPos(null);
    const hostEl = getHostEl();
    if (hostEl) {
      const coords = computeUnifiedToolbarCoords(hostEl, barEl, null);
      applyPos(coords.left, coords.top);
    }
  };

  gripEl.addEventListener("pointerdown", onDown);
  gripEl.addEventListener("pointermove", onMove);
  gripEl.addEventListener("pointerup", onUp);
  gripEl.addEventListener("pointercancel", onUp);
  gripEl.addEventListener("dblclick", onDblClick);

  return () => {
    gripEl.removeEventListener("pointerdown", onDown);
    gripEl.removeEventListener("pointermove", onMove);
    gripEl.removeEventListener("pointerup", onUp);
    gripEl.removeEventListener("pointercancel", onUp);
    gripEl.removeEventListener("dblclick", onDblClick);
  };
}
