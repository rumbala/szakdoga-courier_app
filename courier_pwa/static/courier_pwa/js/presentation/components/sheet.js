// Presentation: alsó, felhúzható panel (bottom sheet).
// Érintés: a fogantyú húzása felfelé kinyit, lefelé összecsuk; koppintásra vált.
import { h } from "../dom.js";

/**
 * @param {{peek: Node|Node[], body?: Node|Node[], expanded?: boolean, onToggle?: (expanded:boolean)=>void}} cfg
 * @returns {{el: HTMLElement, setExpanded: Function, isExpanded: Function}}
 */
export function createSheet({ peek, body, expanded = false, onToggle }) {
  let open = expanded;
  const handle = h("button", { type: "button", class: "sheet__handle", "aria-label": "Panel felhúzása vagy lehúzása", "aria-expanded": String(open) }, h("span", {}));
  const bodyEl = h("div", { class: "sheet__body" }, body || null);
  const el = h("section", { class: "sheet" }, handle, h("div", { class: "sheet__peek" }, peek), body ? bodyEl : null);

  function apply() {
    el.classList.toggle("sheet--expanded", open);
    handle.setAttribute("aria-expanded", String(open));
    onToggle?.(open);
  }
  function setExpanded(v) { open = !!v; apply(); }

  // Húzás kezelése (Pointer Events: egér és érintés egyaránt)
  let startY = null, moved = false;
  handle.addEventListener("pointerdown", (e) => { startY = e.clientY; moved = false; handle.setPointerCapture(e.pointerId); });
  handle.addEventListener("pointermove", (e) => {
    if (startY == null) return;
    const dy = e.clientY - startY;
    if (Math.abs(dy) > 24) { moved = true; setExpanded(dy < 0); startY = e.clientY; }
  });
  const end = () => { startY = null; };
  handle.addEventListener("pointerup", end);
  handle.addEventListener("pointercancel", end);
  handle.addEventListener("click", () => { if (!moved && body) setExpanded(!open); moved = false; });

  apply();
  return { el, setExpanded, isExpanded: () => open };
}
