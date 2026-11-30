// Presentation: ügyfélszolgálat – információs ablak a statikus telefonszámmal (gyorstárcsázás).
import { h } from "../dom.js";
import { openModal } from "./modal.js";
import { SUPPORT_PHONE } from "../../domain/contracts.js";

export function showSupportModal() {
  openModal({
    title: "Ügyfélszolgálat",
    body: h("div", { class: "stack" }, h("p", {}, "Hívd az ügyfélszolgálatot:"), h("p", { class: "support-phone" }, SUPPORT_PHONE)),
    actions: [
      { label: "Hívás", onClick: () => { location.href = `tel:${SUPPORT_PHONE.replace(/\s+/g, "")}`; } },
      { label: "Bezár", kind: "secondary" },
    ],
  });
}

/** Ügyfélszolgálat gomb (Figma: telefon ikon + felirat). */
export function supportButton(extraClass = "btn--secondary") {
  return h("button", { type: "button", class: `btn ${extraClass}`, onclick: showSupportModal }, "📞 Ügyfélszolgálat");
}
