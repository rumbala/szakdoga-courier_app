// Presentation: oldalmenü (figma_loggedin-side-bar).
import { h } from "../dom.js";
import { availability } from "../../application/availability.js";
import { profileState } from "../../application/profileState.js";
import { showSupportModal } from "./support.js";

const ITEMS = [
  { label: "Szállítási beállítások", path: "/area" },
  { label: "Pénzügyek", path: "/finance" },
  { label: "Statisztikák", path: "/statistics" },
  { label: "Beállítások", path: "/settings" },
  { label: "Ügyfélszolgálat", action: showSupportModal },
];

export function createDrawer({ router }) {
  const nameEl = h("span", { class: "drawer__name" });
  const statusEl = h("span", { class: "drawer__status" });
  const profileBtn = h("button", { type: "button", class: "drawer__profile", onclick: () => go("/profile") }, nameEl, statusEl);

  const nav = h("nav", { class: "drawer__nav", "aria-label": "Főmenü" },
    ITEMS.map((it) => h("button", { type: "button", class: "drawer__item", onclick: () => { close(); it.action ? it.action() : go(it.path); } }, it.label)));

  const closeBtn = h("button", { type: "button", class: "icon-btn drawer__close", "aria-label": "Menü bezárása", onclick: () => close() }, "×");
  const panel = h("aside", { class: "drawer__panel", id: "drawer-panel", "aria-label": "Oldalmenü" }, closeBtn, profileBtn, nav);
  const backdrop = h("div", { class: "drawer__backdrop", onclick: () => close() });
  const el = h("div", { class: "drawer", hidden: true }, backdrop, panel);

  function go(path) { close(); router.navigate(path); }
  function refresh() {
    nameEl.textContent = profileState.displayName() || "Futár";
    statusEl.textContent = availability.online ? "Online" : "Offline";
    statusEl.classList.toggle("is-online", availability.online);
  }
  function open() { refresh(); el.hidden = false; requestAnimationFrame(() => el.classList.add("drawer--open")); panel.querySelector("button")?.focus(); }
  function close() { el.classList.remove("drawer--open"); setTimeout(() => { el.hidden = true; }, 200); }

  availability.subscribe(refresh);
  profileState.subscribe(refresh);
  refresh();
  return { el, open, close };
}
