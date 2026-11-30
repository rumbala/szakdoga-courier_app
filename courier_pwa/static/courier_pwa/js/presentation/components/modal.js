// Presentation: megerősítő / információs ablakok.
import { h } from "../dom.js";

/**
 * Általános modal. Visszatér: { close }.
 * @param {{title: string, body?: Node|string|Array, actions: Array<{label:string, kind?:string, onClick?:Function, keepOpen?:boolean}>, dismissible?: boolean}} cfg
 */
export function openModal({ title, body, actions = [], dismissible = true }) {
  const previouslyFocused = document.activeElement;
  const close = () => {
    backdrop.remove();
    document.removeEventListener("keydown", onKey);
    previouslyFocused?.focus?.();
  };
  const onKey = (e) => { if (e.key === "Escape" && dismissible) close(); };

  const buttons = actions.map((a) =>
    h("button", {
      type: "button",
      class: `btn ${a.kind === "secondary" ? "btn--secondary" : a.kind === "danger" ? "btn--danger" : "btn--primary"}`,
      onclick: async () => {
        if (!a.keepOpen) close();
        await a.onClick?.();
      },
    }, a.label));

  const dialog = h("div", { class: "modal", role: "dialog", "aria-modal": "true", "aria-labelledby": "modal-title" },
    h("h2", { id: "modal-title" }, title),
    body ? h("div", { class: "modal__body" }, body) : null,
    h("div", { class: "stack modal__actions" }, buttons));
  const backdrop = h("div", { class: "modal-backdrop", onclick: (e) => { if (dismissible && e.target === backdrop) close(); } }, dialog);
  document.body.appendChild(backdrop);
  document.addEventListener("keydown", onKey);
  dialog.querySelector("button")?.focus();
  return { close };
}

/** Igen/Nem megerősítés. Promise<boolean>. */
export function confirmDialog({ title, message, confirmLabel = "Igen", cancelLabel = "Mégse", danger = false }) {
  return new Promise((resolve) => {
    openModal({
      title,
      body: message ? h("p", {}, message) : null,
      dismissible: true,
      actions: [
        { label: confirmLabel, kind: danger ? "danger" : "primary", onClick: () => resolve(true) },
        { label: cancelLabel, kind: "secondary", onClick: () => resolve(false) },
      ],
    });
  });
}
