// Presentation: statisztikák (figma_...statistics, ...statistics-unique). Az időszakot a kliens számolja ki
// (a "hét első napja" beállítás szerint), a backend a from/to dátumokat kapja.
import { h, clear } from "../../dom.js";
import { panelLayout, loadInto } from "../../components/panel.js";
import { getStatistics } from "../../../infrastructure/api/courierApi.js";
import { getSettings } from "../../../infrastructure/storage/settingsStore.js";
import { formatMoney, formatNumber, formatDate, toIsoDate } from "../../../application/format.js";

const PERIODS = [["day", "Napi"], ["week", "Heti"], ["month", "Havi"], ["custom", "Egyéni"]];
const WEEK_START = { monday: 1, sunday: 0, saturday: 6 };

/** A kiválasztott időszak [from, to] dátumai. */
export function rangeFor(period, now = new Date(), weekStart = getSettings().weekStart) {
  const d = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  if (period === "week") {
    const diff = (d.getDay() - (WEEK_START[weekStart] ?? 1) + 7) % 7;
    const from = new Date(d); from.setDate(d.getDate() - diff);
    const to = new Date(from); to.setDate(from.getDate() + 6);
    return [from, to];
  }
  if (period === "month") return [new Date(d.getFullYear(), d.getMonth(), 1), new Date(d.getFullYear(), d.getMonth() + 1, 0)];
  return [d, d];
}

const statCard = (label, value, unit = "") => h("div", { class: "card stat" }, `${label} `, h("strong", { class: "accent" }, value), unit ? ` ${unit}` : "");

export function statisticsScreen(router) {
  let period = "day";
  const tabs = h("div", { class: "tabs tabs--wrap", role: "tablist" });
  const custom = h("div", { class: "card stack", hidden: true });
  const result = h("div", { class: "stack" });
  const title = h("div", { class: "card stat" });

  const today = toIsoDate(new Date());
  const fromInput = h("input", { type: "date", class: "field__input", id: "st-from", value: today });
  const toInput = h("input", { type: "date", class: "field__input", id: "st-to", value: today });
  const formError = h("p", { class: "form-error", role: "alert" });
  custom.append(h("h2", { class: "panel__section-title" }, "Válassz időszakot!"),
    h("div", { class: "field" }, h("label", { class: "field__label", for: "st-from" }, "Mettől"), fromInput),
    h("div", { class: "field" }, h("label", { class: "field__label", for: "st-to" }, "Meddig"), toInput),
    formError,
    h("button", { type: "button", class: "btn btn--primary", onclick: () => search() }, "Keresés"));

  function search() {
    let from, to;
    if (period === "custom") {
      from = fromInput.value; to = toInput.value;
      if (!from || !to) { formError.textContent = "Add meg mindkét dátumot."; return; }
      if (from > to) { formError.textContent = "A kezdő dátum nem lehet a záró dátum után."; return; }
      formError.textContent = "";
    } else {
      const [f, t] = rangeFor(period);
      from = toIsoDate(f); to = toIsoDate(t);
    }
    clear(title);
    title.append(period === "day" ? "Mai nap: " : "Időszak: ", h("strong", {}, from === to ? formatDate(from) : `${formatDate(from)} – ${formatDate(to)}`));
    loadInto(result, () => getStatistics({ period, from, to }), (s) => h("div", { class: "stack" },
      statCard("Sikeres kiszállítások", formatNumber(s.successfulDeliveries)),
      statCard("Megtett távolság", formatNumber(s.distanceKm), "km"),
      statCard("Becsült kifizetések", formatMoney(s.estimatedPayments, s.currency))));
  }

  function renderTabs() {
    clear(tabs);
    for (const [key, label] of PERIODS) {
      tabs.appendChild(h("button", { type: "button", role: "tab", "aria-selected": String(key === period), class: `tab${key === period ? " tab--active" : ""}`,
        onclick: () => { period = key; renderTabs(); custom.hidden = key !== "custom"; if (key !== "custom") search(); else { clear(title); clear(result); } } }, label));
    }
  }
  renderTabs();
  search();
  return panelLayout({ title: "Statisztikák", onBack: () => router.navigate("/"), children: [tabs, custom, title, result] });
}
