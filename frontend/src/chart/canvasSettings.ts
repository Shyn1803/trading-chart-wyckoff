import type { StorageLike } from "openalgo-charts/widget";
import { chartBackgrounds, isChartBackground, type ChartBackground } from "./theme";

export const gridDefaults = { vertLines: false, horzLines: false };

// Older layouts saved both enabled flags even when the user never opened settings.
export const chartStorage: StorageLike = {
  getItem(key) {
    const raw = localStorage.getItem(key);
    if (!raw || !key.endsWith(":state")) return raw;
    try {
      const state = JSON.parse(raw);
      const grid = state?.chart?.grid;
      if (!state?.gridDefaultsApplied && grid?.vertLines === true && grid.horzLines === true &&
        !("vertLines" in (state.chart.canvas?.grid ?? {})) &&
        !("horzLines" in (state.chart.canvas?.grid ?? {}))) {
        Object.assign(grid, gridDefaults);
        return JSON.stringify(state);
      }
    } catch {
      // The widget handles unreadable layouts.
    }
    return raw;
  },
  setItem(key, value) {
    if (key.endsWith(":state")) {
      const state = JSON.parse(value);
      localStorage.setItem(key, JSON.stringify({ ...state, gridDefaultsApplied: true }));
    } else localStorage.setItem(key, value);
  },
  removeItem: (key) => localStorage.removeItem(key),
};

// Extend the widget's Canvas tab with the app-owned background preference.
export function attachCanvasBackground(
  root: HTMLElement,
  current: () => ChartBackground,
  currentColor: () => string,
  save: (value: ChartBackground) => void,
) {
  const layer = root.querySelector(".oac-layer");
  if (!layer) return () => {};
  const drafts = new WeakMap<Element, HTMLDivElement>();
  const sync = () => {
    const dialog = layer.querySelector(".oac-settings");
    const pane = dialog?.querySelector(".oac-settings__pane");
    if (!dialog || !pane || !dialog.querySelector('[data-tab="appearance"][aria-selected="true"]')) return;

    let row = drafts.get(dialog);
    if (!row) {
      row = document.createElement("div");
      row.className = "setting-row canvas-background";
      row.append("Nền biểu đồ");
      const input = document.createElement("select");
      input.setAttribute("aria-label", "Nền biểu đồ");
      for (const [value, name] of Object.entries(chartBackgrounds)) input.add(new Option(name, value));
      input.add(new Option("Màu tùy chỉnh", "custom"));
      const color = document.createElement("input");
      color.type = "color";
      color.setAttribute("aria-label", "Màu nền tùy chỉnh");
      const background = current();
      color.value = currentColor();
      input.value = background.startsWith("#") ? "custom" : background;
      const syncPicker = () => { color.hidden = input.value !== "custom"; };
      input.addEventListener("change", syncPicker);
      syncPicker();
      const controls = document.createElement("span");
      controls.append(input, color);
      row.append(controls);
      drafts.set(dialog, row);
      dialog.querySelector(".oac-dialog__actions .oac-btn--primary")?.addEventListener("click", () => {
        const value = input.value === "custom" ? color.value : input.value;
        if (isChartBackground(value)) save(value);
      }, { capture: true });
      dialog.querySelector(".oac-dialog__lead button")?.addEventListener("click", () => {
        if (row?.isConnected) {
          input.value = "default";
          syncPicker();
        }
      }, { capture: true });
    }
    if (row.parentElement !== pane) {
      const watermark = pane.querySelector('[data-key="watermark.visible"]')?.closest(".oac-form__group");
      const heading = watermark?.previousElementSibling;
      const grid = pane.querySelector('[data-key="canvas.grid.vertLines"]')?.closest(".oac-form__group");
      const crosshair = grid?.nextElementSibling?.nextElementSibling;
      if (watermark && heading && crosshair) crosshair.after(heading, watermark);
      pane.prepend(row);
    }
  };
  const observer = new MutationObserver(sync);
  observer.observe(layer, { childList: true, subtree: true });
  sync();
  return () => observer.disconnect();
}
