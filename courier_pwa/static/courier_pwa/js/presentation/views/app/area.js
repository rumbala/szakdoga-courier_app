// Presentation: szállítási terület (figma_loggedin-side-bar--delivery-area).
import { h, clear } from "../../dom.js";
import { panelLayout, loadInto } from "../../components/panel.js";
import { supportButton } from "../../components/support.js";
import { showToast } from "../../components/toast.js";
import { areaState } from "../../../application/areaState.js";
import { selectDeliveryArea } from "../../../infrastructure/api/courierApi.js";
import { userMessage } from "../../../infrastructure/api/ApiError.js";
import { FIELDS } from "../../../domain/contracts.js";

const occ = (o) => (FIELDS.occupancyLabels[o] ? `${FIELDS.occupancyLabels[o][0].toUpperCase()}${FIELDS.occupancyLabels[o].slice(1)} elfoglaltság` : "");

export function areaScreen(router) {
  const content = h("div", { class: "stack" });

  async function choose(area, rerender) {
    try {
      await selectDeliveryArea(area.id);
      await areaState.load(true);
      rerender();
      showToast("Terület kiválasztva.", { kind: "success" });
    } catch (err) { showToast(userMessage(err), { kind: "error", duration: 5000 }); }
  }

  function view(areas) {
    const active = areas.filter((a) => a.active);
    const current = areaState.selected();
    const rerender = () => { clear(content).appendChild(view(areaState.get().areas || [])); };
    return h("div", { class: "stack" },
      active.length
        ? h("ul", { class: "area-list" }, active.map((a) =>
            h("li", {}, h("button", { type: "button", class: `area-row${a.id === current?.id ? " area-row--selected" : ""}`,
              "aria-pressed": String(a.id === current?.id), disabled: active.length < 2, onclick: () => choose(a, rerender) },
              h("span", { class: "area-row__name" }, a.id === current?.id ? "› " : "", a.name), h("span", { class: "muted" }, occ(a.occupancy))))))
        : h("p", { class: "muted" }, "Nincs aktív szállítási területed."),
      h("div", { class: "card stack" },
        h("div", { class: "field" }, h("label", { class: "field__label", for: "vehicle" }, "Jármű típusa"),
          h("select", { class: "field__input", id: "vehicle", disabled: true },
            h("option", {}, FIELDS.vehicleTypes.find((v) => v.value === current?.vehicleType)?.label || current?.vehicleType || "—"))),
        h("p", { class: "muted" }, "A jármű típusát az ügyfélszolgálatnál tudja módosítani.")),
      supportButton());
  }

  loadInto(content, async () => { await areaState.load(true); const s = areaState.get(); if (s.error) throw s.error; return s.areas || []; }, view);
  return panelLayout({ title: "Házhozszállítás területe", onBack: () => router.navigate("/"), children: content });
}
