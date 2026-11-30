// Presentation: profil (figma_loggedin-side-bar--profile). Csak olvasható: az API jelenleg nem enged módosítást.
// A "Fiók törlése" szándékosan hiányzik: nincs hozzá dokumentált végpont.
import { h } from "../../dom.js";
import { panelLayout, loadInto } from "../../components/panel.js";
import { supportButton } from "../../components/support.js";
import { confirmDialog } from "../../components/modal.js";
import { showToast } from "../../components/toast.js";
import { profileState } from "../../../application/profileState.js";
import { logoutRemote, logoutLocal } from "../../../application/authService.js";
import { stopPositionReporter } from "../../../application/positionReporter.js";
import { taskState } from "../../../application/taskState.js";
import { geolocation } from "../../../infrastructure/gps/geolocationService.js";
import { ApiError, userMessage } from "../../../infrastructure/api/ApiError.js";
import { formatMoney, formatDate } from "../../../application/format.js";

function finishLogout() {
  stopPositionReporter();
  geolocation.stop();
  taskState.reset();
  logoutLocal();
  location.replace("/");
}

async function logout() {
  const ok = await confirmDialog({ title: "Kijelentkezés", message: "Biztosan kijelentkezel?", confirmLabel: "Kijelentkezés", cancelLabel: "Mégse", danger: true });
  if (!ok) return;
  try {
    await logoutRemote();
    finishLogout();
  } catch (err) {
    if (err instanceof ApiError && err.kind === "auth") return finishLogout(); // a token már érvénytelen
    const local = await confirmDialog({
      title: "A szerveroldali kijelentkezés nem sikerült",
      message: `${userMessage(err)} Kijelentkezhetsz csak ezen az eszközön is, de a munkamenet a szerveren érvényes maradhat.`,
      confirmLabel: "Kijelentkezés itt", cancelLabel: "Mégse", danger: true,
    });
    if (local) finishLogout(); else showToast("Kijelentkezés megszakítva.");
  }
}

function equipmentCard(item) {
  const lines = [];
  if (item.deposit != null) lines.push(h("div", {}, "Kaució értéke: ", h("strong", {}, formatMoney(item.deposit))));
  if (item.deductionDate) lines.push(h("div", {}, "Levonás dátuma: ", h("strong", {}, formatDate(item.deductionDate))));
  if (item.size) lines.push(h("div", {}, "Méret: ", h("strong", {}, item.size)));
  if (item.handoverDate) lines.push(h("div", {}, "Átvétel: ", h("strong", {}, formatDate(item.handoverDate))));
  return h("div", { class: "card" }, h("strong", {}, item.name), lines);
}

export function profileScreen(router) {
  const content = h("div", { class: "stack" });
  loadInto(content, () => profileState.load(true), (p) => h("div", { class: "stack" },
    h("div", { class: "card" }, h("strong", {}, `${p.lastName} ${p.firstName}`.trim()), h("div", {}, p.email), h("div", {}, p.phone)),
    h("h2", { class: "panel__section-title" }, "Felszerelés"),
    p.equipment.length ? p.equipment.map(equipmentCard) : h("p", { class: "muted" }, "Nincs kiosztott felszerelés."),
    h("p", { class: "muted" }, "A személyes adatok jelenleg nem módosíthatók.")));
  return panelLayout({
    title: "Profilod", onBack: () => router.navigate("/"),
    children: [content, supportButton(), h("button", { type: "button", class: "btn btn--danger", onclick: logout }, "Kijelentkezés")],
  });
}
