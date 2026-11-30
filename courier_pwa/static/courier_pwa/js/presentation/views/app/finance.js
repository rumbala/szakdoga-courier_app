// Presentation: pénzügyek. A két Figma-változat összevonva: felül a kiemelt jelenlegi kereset
// (figma_...finance), alatta a kifizetési időszakok kártyái napi részletekkel (figma_...finance-2).
import { h, clear } from "../../dom.js";
import { panelLayout, loadInto, loadingState, errorState, emptyState } from "../../components/panel.js";
import { getFinance, getPayoutDetail } from "../../../infrastructure/api/courierApi.js";
import { formatMoney, formatDate } from "../../../application/format.js";

function payoutCard(p, currency) {
  const detail = h("div", { class: "payout__detail" });
  const toggle = h("button", { type: "button", class: "payout__head", "aria-expanded": "false" },
    h("div", {}, h("div", { class: "muted" }, "Kifizetés napja"), h("strong", {}, formatDate(p.payoutDate))),
    h("span", { "aria-hidden": "true" }, "›"));
  let loaded = false;
  toggle.addEventListener("click", async () => {
    const open = toggle.getAttribute("aria-expanded") === "true";
    toggle.setAttribute("aria-expanded", String(!open));
    detail.hidden = open;
    if (open || loaded) return;
    clear(detail).appendChild(loadingState());
    try {
      const days = await getPayoutDetail(p.id);
      loaded = true;
      clear(detail).append(...(days.length ? days.map((d) =>
        h("div", { class: "payout__day" }, h("span", {}, formatDate(d.date), h("span", { class: "muted" }, ` · ${d.deliveryCount} kiszállítás`)), h("strong", {}, formatMoney(d.amount, currency)))) : [emptyState("Nincs napi bontás.")]));
    } catch (err) {
      clear(detail).appendChild(errorState(err, () => toggle.click()));
      toggle.setAttribute("aria-expanded", "false");
    }
  });
  detail.hidden = true;
  return h("article", { class: "card payout" }, toggle,
    h("div", { class: "payout__summary" },
      h("div", {}, h("span", { class: "muted" }, "Időszak: "), `${formatDate(p.periodStart)} – ${formatDate(p.periodEnd)}`),
      h("div", {}, h("span", { class: "muted" }, "Kiszállítások: "), `${p.deliveryCount} db`),
      h("div", { class: "payout__amount" }, formatMoney(p.amount, currency))),
    detail);
}

export function financeScreen(router) {
  const content = h("div", { class: "stack" });
  loadInto(content, getFinance, (f) => h("div", { class: "stack" },
    h("section", { class: "card earnings" },
      h("div", { class: "muted" }, "Jelenlegi kereset:"),
      h("div", { class: "earnings__amount" }, formatMoney(f.currentEarnings, f.currency)),
      f.asOf ? h("div", {}, formatDate(f.asOf)) : null),
    h("h2", { class: "panel__section-title" }, "Kifizetések"),
    f.payouts.length ? f.payouts.map((p) => payoutCard(p, f.currency)) : emptyState("Még nincs lezárt kifizetési időszak.")));
  return panelLayout({ title: "Pénzügyek", onBack: () => router.navigate("/"), children: content });
}
