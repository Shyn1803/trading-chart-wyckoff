import { mountDrawingProperties, type Widget } from "openalgo-charts/widget";
import { getDrawingTool } from "openalgo-charts/draw";
import {
  applyUnifiedToolbarCssVars,
  attachGripDrag,
  TOOLBAR_POS_EVENT,
} from "./floatingToolbarPosition";
import {
  TV_ALERT_SVG,
  TV_BUCKET_SVG,
  TV_EYE_OFF_SVG,
  TV_EYE_SVG,
  TV_GRIP_SVG,
  TV_LINE_WIDTH_SVG,
  TV_LOCK_SVG,
  TV_MAGNET_SVG,
  TV_MORE_SVG,
  TV_PENCIL_SVG,
  TV_REDO_SVG,
  TV_REMOVE_SVG,
  TV_SETTINGS_SVG,
  TV_STAY_SVG,
  TV_TEMPLATES_SVG,
  TV_TEXT_COLOR_SVG,
  TV_TOOL_SYMBOLS,
  TV_UNDO_SVG,
  TV_UNLOCK_SVG,
} from "./tvIcons";

const FILL_TOOLS = new Set([
  "rectangle",
  "rotated-rectangle",
  "circle",
  "ellipse",
  "triangle",
  "parallel-channel",
  "flat-top-bottom",
  "regression-channel",
  "fib-retracement",
  "fib-extension",
  "long-position",
  "short-position",
  "price-range",
  "date-range",
]);

function replaceRailSymbols() {
  const sprite = document.getElementById("oac-rail-sprite");
  if (!sprite) return;
  for (const [toolId, markup] of Object.entries(TV_TOOL_SYMBOLS)) {
    const sym = sprite.querySelector(`symbol[id="oac-icon-${toolId}"]`);
    if (!sym || sym.getAttribute("data-tv-sym") === "1") continue;
    sym.setAttribute("viewBox", "0 0 28 28");
    sym.setAttribute("data-tv-sym", "1");
    sym.innerHTML = markup;
  }
}

function patchRailChromeButton(btn: Element) {
  const cls = btn.className;
  const label = (btn.getAttribute("aria-label") || (btn as HTMLElement).title || "").toLowerCase();
  const pressed = btn.getAttribute("aria-pressed") === "true";

  let svg: string | null = null;
  if (cls.includes("oac-rail__btn--magnet") || label.includes("magnet")) {
    svg = TV_MAGNET_SVG;
  } else if (label.includes("giữ công cụ") || label.includes("stay active")) {
    svg = TV_STAY_SVG;
  } else if (label.includes("khóa") || label.includes("lock")) {
    svg = pressed ? TV_LOCK_SVG : TV_UNLOCK_SVG;
  } else if (label.includes("ẩn bản vẽ") || label.includes("hide")) {
    svg = pressed ? TV_EYE_OFF_SVG : TV_EYE_SVG;
  } else if (cls.includes("oac-rail__btn--danger") || label.includes("xóa bản vẽ") || label.includes("delete")) {
    svg = TV_REMOVE_SVG;
  } else if (label.includes("hoàn tác") || label.includes("undo")) {
    svg = TV_UNDO_SVG;
  } else if (label.includes("làm lại") || label.includes("redo")) {
    svg = TV_REDO_SVG;
  }
  if (!svg) return;

  const glyph = btn.querySelector(".oac-glyph");
  if (!glyph) return;
  if (glyph.getAttribute("data-tv-key") === `${label}:${pressed}`) return;
  glyph.setAttribute("data-tv-key", `${label}:${pressed}`);
  glyph.setAttribute("data-tv-svg", "1");
  glyph.innerHTML = svg;
}

export function patchRailTradingViewIcons(hostEl: HTMLElement): () => void {
  replaceRailSymbols();

  let busy = false;
  let obs: MutationObserver | null = null;
  const syncAll = () => {
    if (busy) return;
    busy = true;
    try {
      replaceRailSymbols();
      const rail = hostEl.querySelector(".oac-rail");
      if (!rail) return;
      rail.querySelectorAll(".oac-rail__tool use").forEach((use) => {
        const href = use.getAttribute("href") ?? "";
        const id = href.replace(/^#oac-icon-/, "");
        const svgEl = use.closest("svg");
        if (svgEl && TV_TOOL_SYMBOLS[id] && svgEl.getAttribute("data-tv-svg") !== "1") {
          svgEl.setAttribute("data-tv-svg", "1");
        }
      });
      rail.querySelectorAll(".oac-rail__btn--chrome").forEach(patchRailChromeButton);
    } finally {
      obs?.takeRecords();
      busy = false;
    }
  };

  syncAll();

  const rail = hostEl.querySelector(".oac-rail");
  if (!rail) return () => {};

  obs = new MutationObserver(() => {
    if (!busy) syncAll();
  });
  obs.observe(rail, {
    childList: true,
    subtree: true,
    attributes: true,
    attributeFilter: ["aria-pressed", "aria-label", "class", "href"],
  });

  return () => obs?.disconnect();
}

export function enhanceDrawingFloatingToolbar(
  widget: Widget,
  hostEl: HTMLElement,
  getAlertHandler: () => ((price: number) => void) | undefined,
  getDecimals: () => number,
): () => void {
  const drawbar = hostEl.querySelector(".oac-drawbar") as HTMLElement | null;
  if (!drawbar) return () => {};

  let busy = false;
  let obs: MutationObserver | null = null;
  let detachGrip: (() => void) | null = null;
  let templatePop: HTMLDivElement | null = null;

  const closeTemplatePop = () => {
    templatePop?.remove();
    templatePop = null;
  };

  const getPrimaryDrawingPrice = (): number | null => {
    const ids = widget.draw.selection();
    for (const id of ids) {
      const d = widget.draw.get(id);
      const pt = d?.points?.[0];
      if (pt && Number.isFinite(pt.price)) return pt.price;
    }
    return null;
  };

  const resetSelectedStyles = () => {
    const ids = widget.draw.selection();
    const patches = ids.flatMap((id) => {
      const d = widget.draw.get(id);
      if (!d) return [];
      const tool = getDrawingTool(d.tool);
      const def = tool?.defaultStyle;
      return def ? [{ id, patch: { style: { ...def } } }] : [];
    });
    if (patches.length > 0) {
      widget.draw.updateMany(patches);
      widget.context.toast("Đã áp dụng bản mẫu mặc định", "info");
    }
  };

  const setupElements = () => {
    if (drawbar.dataset.tvEnhanced === "1") return;
    drawbar.dataset.tvEnhanced = "1";

    // 1. 6-dot drag grip
    const grip = document.createElement("div");
    grip.className = "tv-drawbar-grip";
    grip.setAttribute("data-testid", "drawbar-drag-grip");
    grip.setAttribute("title", "Kéo thanh công cụ (nhấp đúp để căn giữa)");
    grip.setAttribute("aria-hidden", "true");
    grip.innerHTML = TV_GRIP_SVG;
    drawbar.insertBefore(grip, drawbar.firstChild);
    detachGrip = attachGripDrag(
      grip,
      drawbar,
      () => hostEl,
      (left, top) => {
        drawbar.dataset.tvPositioned = "1";
        drawbar.style.setProperty("--wyckoff-bar-left", `${left}px`);
        drawbar.style.setProperty("--wyckoff-bar-top", `${top}px`);
      },
    );

    // 2. Bản mẫu button
    const tplBtn = document.createElement("button");
    tplBtn.type = "button";
    tplBtn.className = "oac-btn tv-drawbar-btn";
    tplBtn.setAttribute("title", "Bản mẫu");
    tplBtn.setAttribute("aria-label", "Bản mẫu");
    tplBtn.dataset.tvAction = "templates";
    tplBtn.innerHTML = TV_TEMPLATES_SVG;
    tplBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      if (templatePop) {
        closeTemplatePop();
        return;
      }
      const pop = document.createElement("div");
      pop.className = "tv-drawbar-menu";
      const item = document.createElement("button");
      item.type = "button";
      item.textContent = "Áp dụng bản mẫu mặc định";
      item.addEventListener("click", () => {
        resetSelectedStyles();
        closeTemplatePop();
      });
      pop.appendChild(item);
      drawbar.appendChild(pop);
      templatePop = pop;
    });
    drawbar.insertBefore(tplBtn, grip.nextSibling);

    // 3. Cài đặt (properties modal) & Thêm Cảnh báo before Lock
    const lockBtn = drawbar.querySelector('[data-drawbar="lock"]');
    const settingsBtn = document.createElement("button");
    settingsBtn.type = "button";
    settingsBtn.className = "oac-btn tv-drawbar-btn";
    settingsBtn.setAttribute("title", "Cài đặt");
    settingsBtn.setAttribute("aria-label", "Cài đặt");
    settingsBtn.setAttribute("data-testid", "drawbar-settings-btn");
    settingsBtn.dataset.tvAction = "settings";
    settingsBtn.innerHTML = TV_SETTINGS_SVG;
    settingsBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      closeTemplatePop();
      const ids = widget.draw.selection();
      if (ids.length) mountDrawingProperties(widget.context, undefined, { ids });
    });

    const alertBtn = document.createElement("button");
    alertBtn.type = "button";
    alertBtn.className = "oac-btn tv-drawbar-btn";
    alertBtn.setAttribute("title", "Thêm Cảnh báo");
    alertBtn.setAttribute("aria-label", "Thêm Cảnh báo");
    alertBtn.setAttribute("data-testid", "drawbar-alert-btn");
    alertBtn.dataset.tvAction = "alert";
    alertBtn.innerHTML = TV_ALERT_SVG;
    alertBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      closeTemplatePop();
      const fn = getAlertHandler();
      const px = getPrimaryDrawingPrice();
      if (fn && px !== null) {
        fn(Number(px.toFixed(getDecimals())));
      }
    });

    if (lockBtn) {
      drawbar.insertBefore(settingsBtn, lockBtn);
      drawbar.insertBefore(alertBtn, lockBtn);
    } else {
      drawbar.append(settingsBtn, alertBtn);
    }
  };

  const syncVisuals = () => {
    if (busy) return;
    busy = true;
    try {
      setupElements();

      const ids = widget.draw.selection();
      const tools = ids.map((id) => widget.draw.get(id)?.tool).filter(Boolean) as string[];
      const firstTool = tools[0] ?? "";
      const isText = firstTool === "text";
      const isFill = FILL_TOOLS.has(firstTool);

      // Color button -> TradingView Pencil/Bucket/T + Color/Rainbow underline
      const colorBtn = drawbar.querySelector('[data-drawbar="color"]') as HTMLElement | null;
      if (colorBtn) {
        const bg = colorBtn.style.backgroundColor || colorBtn.style.background || "";
        const isMixed = colorBtn.classList.contains("is-mixed");
        colorBtn.classList.add("tv-drawbar-color-btn");
        const iconMarkup = isText ? TV_TEXT_COLOR_SVG : isFill ? TV_BUCKET_SVG : TV_PENCIL_SVG;
        const barStyle = isMixed || !bg ? "" : `background:${bg}`;
        const key = `${isText ? "t" : isFill ? "b" : "p"}:${barStyle}`;
        if (colorBtn.dataset.tvColorKey !== key) {
          colorBtn.dataset.tvColorKey = key;
          colorBtn.innerHTML = `<span class="tv-color-glyph">${iconMarkup}</span><span class="tv-color-bar" style="${barStyle}"></span>`;
        }
      }

      // Width button -> solid line SVG + "1px"
      const widthBtn = drawbar.querySelector('[data-drawbar="width"]') as HTMLElement | null;
      if (widthBtn && !widthBtn.hidden) {
        const raw = (widthBtn.textContent || "").trim();
        const compact = raw.replace(/\s+/g, "");
        if (widthBtn.dataset.tvWidthText !== compact) {
          widthBtn.dataset.tvWidthText = compact;
          widthBtn.classList.add("tv-drawbar-width-btn");
          widthBtn.innerHTML = `${TV_LINE_WIDTH_SVG}<span>${compact || "1px"}</span>`;
        }
      }

      // Alert button visibility
      const alertBtn = drawbar.querySelector('[data-tv-action="alert"]') as HTMLElement | null;
      if (alertBtn) {
        const canAlert = Boolean(getAlertHandler()) && getPrimaryDrawingPrice() !== null;
        alertBtn.hidden = !canAlert;
      }

      // Lock / Delete / More buttons -> exact TradingView SVGs
      const lockBtn = drawbar.querySelector('[data-drawbar="lock"]') as HTMLElement | null;
      if (lockBtn) {
        const isLocked = lockBtn.getAttribute("aria-pressed") === "true";
        const k = isLocked ? "1" : "0";
        if (lockBtn.dataset.tvLock !== k) {
          lockBtn.dataset.tvLock = k;
          lockBtn.innerHTML = isLocked ? TV_LOCK_SVG : TV_UNLOCK_SVG;
        }
      }

      const delBtn = drawbar.querySelector('[data-drawbar="delete"]') as HTMLElement | null;
      if (delBtn && delBtn.dataset.tvDone !== "1") {
        delBtn.dataset.tvDone = "1";
        delBtn.innerHTML = TV_REMOVE_SVG;
      }

      const moreBtn = drawbar.querySelector('[data-drawbar="more"]') as HTMLElement | null;
      if (moreBtn && moreBtn.dataset.tvDone !== "1") {
        moreBtn.dataset.tvDone = "1";
        moreBtn.innerHTML = TV_MORE_SVG;
      }

      if (!drawbar.hidden) {
        applyUnifiedToolbarCssVars(hostEl, drawbar);
      }
    } finally {
      obs?.takeRecords();
      busy = false;
    }
  };

  syncVisuals();

  obs = new MutationObserver(() => {
    if (!busy) syncVisuals();
  });
  obs.observe(drawbar, {
    childList: true,
    subtree: true,
    attributes: true,
    attributeFilter: ["hidden", "style", "aria-pressed", "class"],
  });

  const onPosEvent = () => {
    if (!drawbar.hidden) applyUnifiedToolbarCssVars(hostEl, drawbar);
  };
  const onResize = () => onPosEvent();
  const onDocDown = (e: MouseEvent) => {
    if (templatePop && !drawbar.contains(e.target as Node)) closeTemplatePop();
  };

  window.addEventListener(TOOLBAR_POS_EVENT, onPosEvent);
  window.addEventListener("resize", onResize);
  document.addEventListener("mousedown", onDocDown);

  return () => {
    obs?.disconnect();
    detachGrip?.();
    closeTemplatePop();
    window.removeEventListener(TOOLBAR_POS_EVENT, onPosEvent);
    window.removeEventListener("resize", onResize);
    document.removeEventListener("mousedown", onDocDown);
  };
}
