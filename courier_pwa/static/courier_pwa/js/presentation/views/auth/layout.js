// Presentation: a kijelentkezett képernyők közös kerete (fejléc + vissza gomb + tartalom).
import { h } from "../../dom.js";

export function authLayout({ title, onBack, children }) {
  return h("section", { class: "auth" },
    h("header", { class: "auth__header" },
      onBack ? h("button", { type: "button", class: "icon-btn", "aria-label": "Vissza", onclick: onBack }, "‹") : null,
      h("h1", { class: "auth__title" }, title)),
    h("div", { class: "auth__body" }, children));
}

/** Hibasor egy űrlap alá. */
export function formError() {
  const el = h("p", { class: "form-error", role: "alert" });
  return { el, set: (msg) => { el.textContent = msg || ""; } };
}

/** Gomb "folyamatban" állapota, amíg a művelet fut. */
export async function withBusy(button, fn) {
  const label = button.textContent;
  button.disabled = true;
  button.textContent = "Kérjük, várj…";
  try { return await fn(); } finally { button.disabled = false; button.textContent = label; }
}
