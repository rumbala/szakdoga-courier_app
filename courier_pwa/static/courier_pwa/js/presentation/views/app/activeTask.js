// Presentation: folyamatban lévő feladat panelje a főképernyőn (PICKUP: figma_pickup-task-inprogresss,
// DELIVERY: figma_delivery-task-inprogress). Az adatok a helyben tárolt elfogadási válaszból jönnek,
// ezért offline is megjelennek (olvasási módban).
import { h, clear } from "../../dom.js";
import { createSheet } from "../../components/sheet.js";
import { supportButton } from "../../components/support.js";
import { taskState } from "../../../application/taskState.js";
import { TaskType } from "../../../domain/taskTypes.js";
import { completeActive } from "../../taskActions.js";
import { getSettings } from "../../../infrastructure/storage/settingsStore.js";
import { isOnline, onConnectivityChange } from "../../../infrastructure/network/connectivity.js";
import { navigationUrl } from "../../../application/navigationLink.js";

export function activeTaskSheet(task, router) {
  const isPickup = task.type === TaskType.PICKUP;
  let tab = isPickup ? "items" : "info"; // PICKUP: a Figma szerint a tételek vannak elöl
  const content = h("div", { class: "task__content" });
  const action = h("button", { type: "button", class: "btn btn--primary", onclick: () => completeActive(router) }, isPickup ? "Felvétel kész" : "Leadás kész");
  const hint = h("p", { class: "task__hint", role: "status" });
  const tabs = h("div", { class: "tabs", role: "tablist" });

  const target = isPickup ? task.pickup : task.dropoff;
  const navBtn = target?.latitude != null
    ? h("button", { type: "button", class: "btn btn--secondary", onclick: () => window.open(navigationUrl(target), "_blank", "noopener") }, "🧭 Navigáció")
    : null;

  function infoTab() {
    const rows = [];
    if (isPickup) {
      rows.push(h("div", { class: "card task__card" }, h("strong", {}, "📍 ", task.restaurant?.name || task.pickup?.name || "Étterem"), h("div", { class: "muted" }, task.restaurant?.address || task.pickup?.address || "")));
    } else {
      rows.push(h("div", { class: "card task__card" }, h("strong", {}, "👤 ", task.customer?.name || "Vásárló"), h("div", { class: "muted" }, task.customer?.address || task.dropoff?.address || "")));
    }
    if (task.orderCode) rows.push(h("div", { class: "card task__code" }, "# ", h("strong", {}, task.orderCode)));
    rows.push(h("div", { class: "muted" }, `Tételek száma: ${task.items.length}`));
    if (!isPickup && task.customer?.phone) {
      rows.push(h("a", { class: "btn btn--secondary", href: `tel:${task.customer.phone.replace(/\s+/g, "")}` }, "📞 ", task.customer.phone));
    }
    return rows;
  }

  function itemsTab() {
    const { checked } = taskState.get();
    const remaining = task.items.filter((i) => !checked.includes(i.id)).length;
    const list = h("ul", { class: "checklist" }, task.items.map((i) =>
      h("li", {}, h("label", { class: "check" },
        h("input", { type: "checkbox", checked: checked.includes(i.id), onchange: () => taskState.toggleItem(i.id) }),
        h("span", {}, i.quantity > 1 ? `${i.quantity} × ${i.name}` : i.name)))));
    const summary = remaining
      ? (isPickup ? `Még ${remaining} tételt vegyél fel!` : `Még ${remaining} tételt kell leadnod!`)
      : "Minden tétel pipálva.";
    return [list, h("p", { class: "checklist__summary", role: "status" }, summary)];
  }

  function renderTabs() {
    clear(tabs);
    for (const [key, label] of [["info", "Információ"], ["items", "Tételek"]]) {
      tabs.appendChild(h("button", { type: "button", role: "tab", class: `tab${tab === key ? " tab--active" : ""}`, "aria-selected": String(tab === key),
        onclick: () => { tab = key; renderAll(); } }, label));
    }
  }

  function renderActionState() {
    const s = taskState.get();
    const unchecked = task.items.filter((i) => !s.checked.includes(i.id)).length;
    let reason = "";
    if (!isOnline()) reason = "Nincs kapcsolat: a művelet most nem végezhető el.";
    else if (getSettings().requireItemCheck && unchecked > 0) reason = "Előbb pipáld ki az összes tételt.";
    action.disabled = s.busy || !!reason;
    hint.textContent = reason;
  }

  function renderAll() {
    renderTabs();
    clear(content);
    content.append(...(tab === "info" ? infoTab() : itemsTab()));
    renderActionState();
  }

  const title = isPickup ? "Felvétel folyamatban" : "Szállítás folyamatban";
  const sheet = createSheet({
    peek: [h("h2", { class: "task__title" }, title), tabs, content, hint, action],
    body: h("div", { class: "stack task__more" }, navBtn, supportButton()),
    expanded: false,
  });
  sheet.el.classList.add("sheet--task");
  renderAll();

  // Csak az állapotváltozás-érzékeny részeket frissítjük (a fül és a panel állapota megmarad).
  let lastChecked = taskState.get().checked.join(",");
  const unsubTask = taskState.subscribe((s) => {
    const sig = s.checked.join(",");
    if (sig !== lastChecked) { lastChecked = sig; if (tab === "items") { clear(content); content.append(...itemsTab()); } }
    renderActionState();
  });
  const unsubNet = onConnectivityChange(renderActionState);

  return { el: sheet.el, destroy() { unsubTask(); unsubNet(); } };
}
