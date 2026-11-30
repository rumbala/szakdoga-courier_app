// Presentation: gyorshivatkozások az online főképernyőről: előző feladat, mai kiszállítások, zónatérkép.
// A végpontok KITALÁLTAK/TERVEZETTEK; hiány esetén kezelt hibaállapot jelenik meg.
import { h } from "../../dom.js";
import { panelLayout, loadInto, errorState } from "../../components/panel.js";
import { getMap } from "../../mapHost.js";
import { getPreviousTask, getTodayCount, getZones } from "../../../infrastructure/api/courierApi.js";
import { formatMoney, formatDate, formatNumber } from "../../../application/format.js";

const TYPE_LABEL = { PICKUP: "Felvétel", DELIVERY: "Kiszállítás" };

export function previousTaskScreen(router) {
  const content = h("div", {});
  loadInto(content, getPreviousTask, (t) => !t
    ? h("p", { class: "muted state" }, "Még nincs korábbi feladatod.")
    : h("div", { class: "card stack" },
        h("strong", {}, TYPE_LABEL[t.type] || t.type || "Feladat"),
        t.from ? h("div", {}, "Honnan: ", t.from) : null,
        t.to ? h("div", {}, "Hová: ", t.to) : null,
        t.completedAt ? h("div", { class: "muted" }, formatDate(t.completedAt)) : null,
        t.fee != null ? h("div", {}, "Díj: ", h("strong", {}, formatMoney(t.fee))) : null));
  return panelLayout({ title: "Előző feladatom", onBack: () => router.navigate("/"), children: content });
}

export function todayScreen(router) {
  const content = h("div", {});
  loadInto(content, getTodayCount, (n) => h("div", { class: "card stat stat--big" }, "Mai kiszállítások száma ", h("strong", { class: "accent" }, formatNumber(n))));
  return panelLayout({ title: "Mai kiszállítások", onBack: () => router.navigate("/"), children: content });
}

/** Zónatérkép: térképes képernyő saját vissza gombbal. */
export function zonesScreen(router) {
  const map = getMap();
  map.clearTask();
  const status = h("div", { class: "zones__status" });
  const el = h("div", { class: "zones" },
    h("button", { type: "button", class: "menu-btn menu-btn--back", "aria-label": "Vissza", onclick: () => router.navigate("/") }, "‹"), status);
  getZones().then((geo) => {
    if (!geo || !(geo.features || []).length) status.appendChild(h("div", { class: "card" }, "Nincsenek megjeleníthető zónák."));
    else map.showZones(geo);
  }).catch((err) => status.appendChild(h("div", { class: "card" }, errorState(err))));
  return { el, destroy: () => map.clearZones() };
}
