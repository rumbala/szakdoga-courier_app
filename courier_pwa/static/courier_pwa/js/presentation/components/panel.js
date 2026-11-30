// Presentation: teljes képernyős oldalpanel fejléccel (a menüből elérhető képernyők közös kerete),
// valamint közös betöltő/hiba/üres állapotok.
import { h, clear } from "../dom.js";
import { userMessage } from "../../infrastructure/api/ApiError.js";

export function panelLayout({ title, onBack, children }) {
  return h("section", { class: "panel" },
    h("header", { class: "panel__header" },
      h("button", { type: "button", class: "icon-btn", "aria-label": "Vissza", onclick: onBack }, "‹"),
      h("h1", { class: "panel__title" }, title)),
    h("div", { class: "panel__body" }, children));
}

export const loadingState = () => h("div", { class: "state state--loading", role: "status" }, h("div", { class: "spinner" }), h("p", { class: "muted" }, "Betöltés…"));

export function errorState(error, onRetry) {
  return h("div", { class: "state state--error", role: "alert" },
    h("h2", {}, "Nem sikerült betölteni"),
    h("p", {}, userMessage(error)),
    onRetry ? h("button", { type: "button", class: "btn btn--secondary btn--small", onclick: onRetry }, "Újrapróbálás") : null);
}

export const emptyState = (text) => h("div", { class: "state" }, h("p", { class: "muted" }, text));

/**
 * Adatbetöltés kezelt állapotokkal: betöltés → siker (render) / hiba (újrapróbálással).
 * @param {HTMLElement} container
 * @param {() => Promise<*>} load
 * @param {(data:*) => Node} render
 */
export async function loadInto(container, load, render) {
  clear(container).appendChild(loadingState());
  try {
    const data = await load();
    clear(container).appendChild(render(data));
  } catch (error) {
    clear(container).appendChild(errorState(error, () => loadInto(container, load, render)));
  }
}
