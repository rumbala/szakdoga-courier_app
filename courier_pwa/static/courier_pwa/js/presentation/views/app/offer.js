// Presentation: felkínált feladat (PICKUP: figma_loggedin-newtask, DELIVERY: figma_delivery-task).
// Az ajánlaton vevőnév nincs: felvételi és leadási pont (a térképen jelölve), díjak és idők.
import { h } from "../../dom.js";
import { getMap } from "../../mapHost.js";
import { taskState } from "../../../application/taskState.js";
import { TaskType } from "../../../domain/taskTypes.js";
import { formatMoney } from "../../../application/format.js";
import { acceptOffer, rejectOffer } from "../../taskActions.js";
import { supportButton } from "../../components/support.js";
import { isOnline, onConnectivityChange } from "../../../infrastructure/network/connectivity.js";

export function offerScreen(router) {
  const offer = taskState.get().offered;
  if (!offer) { queueMicrotask(() => router.navigate("/")); return h("div", {}); }

  const isPickup = offer.type !== TaskType.DELIVERY;
  getMap().showTask({ pickup: offer.pickup, dropoff: offer.dropoff });

  const rows = [];
  if (isPickup) {
    rows.push(h("p", { class: "offer__headline" }, "Új felvétel: ", h("strong", { class: "accent" }, offer.pickupEtaMinutes != null ? `${offer.pickupEtaMinutes} perc múlva` : "—")));
  } else {
    rows.push(h("p", { class: "offer__headline" }, "Kiszállítás ", h("strong", { class: "accent" }, offer.deliveryEtaMinutes != null ? `${offer.deliveryEtaMinutes} percen belül` : "hamarosan")));
  }
  if (offer.pickup) rows.push(h("p", {}, h("strong", {}, "Felvétel: "), [offer.pickup.name, offer.pickup.address].filter(Boolean).join(", ")));
  if (offer.dropoff) rows.push(h("p", {}, h("strong", {}, "Leadás: "), offer.dropoff.address || "—"));
  if (offer.deliveryEtaMinutes != null && isPickup) rows.push(h("p", {}, h("strong", {}, "Szállítási idő: "), `${offer.deliveryEtaMinutes} perc`));
  if (offer.fee != null) {
    rows.push(h("p", {}, h("strong", {}, "Díj: "), formatMoney(offer.fee, offer.currency),
      offer.bonus ? ` + ${formatMoney(offer.bonus, offer.currency)} bónusz` : ""));
  }

  const accept = h("button", { type: "button", class: "btn btn--primary", onclick: () => acceptOffer(router) }, isPickup ? "Elfogadás" : "Kezdés");
  const reject = isPickup ? h("button", { type: "button", class: "btn btn--primary", onclick: () => rejectOffer(router) }, "Elutasítás") : null;
  const hint = h("p", { class: "task__hint", role: "status" });

  function sync() {
    const busy = taskState.get().busy, online = isOnline();
    accept.disabled = busy || !online;
    if (reject) reject.disabled = busy || !online;
    hint.textContent = online ? "" : "Nincs kapcsolat: a művelet most nem végezhető el.";
  }
  sync();
  const unsubTask = taskState.subscribe((s) => {
    // Az ajánlat megszűnt (pl. a backend visszavonta): vissza a főképernyőre.
    if (!s.offered && !s.busy) router.navigate("/");
    sync();
  });
  const unsubNet = onConnectivityChange(sync);

  const el = h("section", { class: "sheet sheet--offer sheet--expanded" },
    h("div", { class: "sheet__peek stack" }, rows, hint, accept, reject, isPickup ? null : supportButton()));
  return { el, destroy() { unsubTask(); unsubNet(); getMap().clearTask(); } };
}
