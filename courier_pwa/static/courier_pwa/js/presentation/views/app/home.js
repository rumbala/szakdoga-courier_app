// Presentation: főképernyő. Állapotai: aktív feladat | elérhető (online) | nem elérhető (offline).
//  figma_loggedin-offline-state, figma_loggedin-online-state, figma_quit-popup
import { h, clear } from "../../dom.js";
import { getMap } from "../../mapHost.js";
import { createSheet } from "../../components/sheet.js";
import { slideToConfirm } from "../../components/slider.js";
import { confirmDialog } from "../../components/modal.js";
import { showToast } from "../../components/toast.js";
import { activeTaskSheet } from "./activeTask.js";
import { availability } from "../../../application/availability.js";
import { areaState } from "../../../application/areaState.js";
import { taskState } from "../../../application/taskState.js";
import { userMessage } from "../../../infrastructure/api/ApiError.js";
import { FIELDS } from "../../../domain/contracts.js";
import { decodePolyline } from "../../../infrastructure/map/polyline.js";
import { POLYLINE_PRECISION } from "../../../domain/contracts.js";

const occupancyLabel = (o) => FIELDS.occupancyLabels[o] || o || "—";

async function goOnline() {
  try { await availability.set(true); } catch (err) { showToast(userMessage(err), { kind: "error", duration: 5000 }); }
}

async function goOffline() {
  const ok = await confirmDialog({ title: "Biztos kilépsz?", message: "Offline módban nem kapsz új feladatot.", confirmLabel: "Kilépés", cancelLabel: "Vissza" });
  if (!ok) return;
  try { await availability.set(false); } catch (err) { showToast(userMessage(err), { kind: "error", duration: 5000 }); }
}

function areaBlock() {
  const s = areaState.get();
  const area = areaState.selected();
  if (s.loading && !area) return [h("h2", { class: "home__city" }, "Betöltés…")];
  if (!area) {
    return [
      h("h2", { class: "home__city" }, "—"),
      h("p", { class: "muted" }, s.error ? userMessage(s.error) : "A szállítási terület adatai nem érhetők el."),
      h("button", { type: "button", class: "btn btn--link", onclick: () => areaState.load(true) }, "Újrapróbálás"),
    ];
  }
  const bonus = area.bonusUntil ? `Bónusz innen: ${area.bonusUntil}` : area.bonusLabel;
  return [
    h("h2", { class: "home__city" }, area.name),
    h("p", {}, "Terület elfoglaltsága: ", h("strong", {}, occupancyLabel(area.occupancy))),
    bonus ? h("p", { class: "pill pill--success" }, bonus) : null,
  ];
}

function offlineSheet() {
  return createSheet({
    peek: [
      ...areaBlock(),
      h("p", { class: "home__motivation" }, "Légy pari, és tölsd tele az üres bendőket!"),
      slideToConfirm({ label: "Online megyek", onConfirm: goOnline }),
    ],
  }).el;
}

function onlineSheet(router) {
  const link = (label, path) => h("button", { type: "button", class: "link-row", onclick: () => router.navigate(path) }, label, h("span", { "aria-hidden": "true" }, "›"));
  return createSheet({
    peek: areaBlock(),
    body: h("div", { class: "stack" },
      h("button", { type: "button", class: "btn btn--primary", onclick: goOffline }, "Offline megyek"),
      h("nav", { class: "link-list", "aria-label": "Gyorshivatkozások" },
        link("Előző feladatom", "/previous"), link("Mai kiszállítási szám", "/today"), link("Zónatérkép", "/zones"))),
  }).el;
}

export function homeScreen(router) {
  const map = getMap();
  map.clearZones();
  const root = h("div", { class: "home" });
  let child = null; // { destroy }
  let lastSig = null;

  function render() {
    const t = taskState.get(), online = availability.online;
    const sig = `${t.active?.id ?? ""}|${online}|${areaState.get().version}`;
    if (sig === lastSig) return;
    lastSig = sig;
    child?.destroy?.(); child = null;
    clear(root);

    if (t.active) {
      const route = t.active.routeGeometry ? decodePolyline(t.active.routeGeometry, POLYLINE_PRECISION) : [];
      map.showTask({ pickup: t.active.pickup, dropoff: t.active.dropoff, route });
      child = activeTaskSheet(t.active, router);
      root.appendChild(child.el);
    } else {
      map.clearTask();
      root.appendChild(online ? onlineSheet(router) : offlineSheet());
    }
  }

  const unsubs = [availability.subscribe(render), taskState.subscribe(render), areaState.subscribe(render)];
  areaState.load();
  render();
  return { el: root, destroy() { unsubs.forEach((u) => u()); child?.destroy?.(); } };
}
