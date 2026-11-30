// Presentation: "csúsztasd a megerősítéshez" vezérlő (figma_loggedin-offline-state: "Online megyek").
// Billentyűzettel is használható: a fogantyún Enter/Szóköz megerősít.
import { h } from "../dom.js";

export function slideToConfirm({ label, onConfirm }) {
  const thumb = h("button", { type: "button", class: "slider__thumb", "aria-label": `${label} – húzd jobbra vagy nyomd meg` }, "→");
  const text = h("span", { class: "slider__label" }, label);
  const el = h("div", { class: "slider", role: "group" }, text, thumb);

  let startX = null, base = 0, busy = false;
  const max = () => el.clientWidth - thumb.offsetWidth - 8;

  async function confirm() {
    if (busy) return;
    busy = true;
    el.classList.add("slider--busy");
    try { await onConfirm(); } finally { busy = false; el.classList.remove("slider--busy"); reset(); }
  }
  function reset() { thumb.style.transform = ""; }

  thumb.addEventListener("pointerdown", (e) => { if (busy) return; startX = e.clientX; thumb.setPointerCapture(e.pointerId); thumb.classList.add("is-dragging"); });
  thumb.addEventListener("pointermove", (e) => {
    if (startX == null) return;
    base = Math.min(Math.max(0, e.clientX - startX), max());
    thumb.style.transform = `translateX(${base}px)`;
  });
  const release = () => {
    if (startX == null) return;
    startX = null; thumb.classList.remove("is-dragging");
    if (base >= max() * 0.85) confirm(); else reset();
    base = 0;
  };
  thumb.addEventListener("pointerup", release);
  thumb.addEventListener("pointercancel", () => { startX = null; reset(); });
  thumb.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); confirm(); } });
  return el;
}
