// Presentation: beállítások (figma_loggedin-side-bar--settings). Kliensoldali beállítások, a böngészőben tárolva.
import { h } from "../../dom.js";
import { panelLayout } from "../../components/panel.js";
import { segmented } from "../../components/segmented.js";
import { showToast } from "../../components/toast.js";
import { getPushState, enablePush, PushState } from "../../../infrastructure/push/pushService.js";
import { userMessage } from "../../../infrastructure/api/ApiError.js";
import { getSettings, updateSettings, applyTheme } from "../../../infrastructure/storage/settingsStore.js";

const PUSH_TEXT = {
  [PushState.UNSUPPORTED]: "Ez az eszköz vagy böngésző nem támogatja az értesítéseket.",
  [PushState.NOT_CONFIGURED]: "Az értesítések a szerveren még nincsenek beállítva.",
  [PushState.DENIED]: "Az értesítések tiltva vannak. Engedélyezd a böngésző beállításaiban.",
  [PushState.DEFAULT]: "Új feladat érkezésekor értesítést kaphatsz.",
  [PushState.GRANTED_NO_SUB]: "Az értesítés engedélyezett, de még nincs feliratkozva.",
  [PushState.SUBSCRIBED]: "Az értesítések be vannak kapcsolva.",
};

function pushSection() {
  const note = h("p", { class: "settings-note", role: "status" }, "Állapot lekérése…");
  const btn = h("button", { type: "button", class: "btn btn--secondary", hidden: true }, "Értesítések bekapcsolása");
  async function refresh() {
    const st = await getPushState();
    note.textContent = PUSH_TEXT[st];
    btn.hidden = !(st === PushState.DEFAULT || st === PushState.GRANTED_NO_SUB);
  }
  btn.addEventListener("click", async () => {
    btn.disabled = true;
    try { await enablePush(); } catch (err) { showToast(userMessage(err), { kind: "error", duration: 5000 }); }
    btn.disabled = false;
    refresh();
  });
  refresh().catch(() => { note.textContent = PUSH_TEXT[PushState.UNSUPPORTED]; });
  return h("section", { class: "card stack" }, h("h2", { class: "panel__section-title" }, "Értesítések"), note, btn);
}

export function settingsScreen(router) {
  const s = getSettings();
  const save = (patch) => { updateSettings(patch); if ("theme" in patch) applyTheme(); };

  const requireCheck = h("input", { type: "checkbox", id: "set-req", checked: s.requireItemCheck, onchange: (e) => save({ requireItemCheck: e.target.checked }) });
  const weekStart = h("select", { class: "field__input", id: "set-week", onchange: (e) => save({ weekStart: e.target.value }) },
    [["monday", "Hétfő"], ["sunday", "Vasárnap"], ["saturday", "Szombat"]].map(([v, l]) => h("option", { value: v, selected: s.weekStart === v }, l)));
  const navApp = h("select", { class: "field__input", id: "set-nav", onchange: (e) => save({ navApp: e.target.value }) },
    [["google", "Google Maps"], ["waze", "Waze"], ["apple", "Apple Térkép"]].map(([v, l]) => h("option", { value: v, selected: s.navApp === v }, l)));

  return panelLayout({
    title: "Beállítások", onBack: () => router.navigate("/"),
    children: [
      h("section", { class: "card stack" },
        h("h2", { class: "panel__section-title" }, "Navigáció"),
        h("div", { class: "field" }, h("label", { class: "field__label", for: "set-nav" }, "Navigációs alkalmazás"), navApp),
        segmented({ name: "navMode", label: "Navigációs mód", value: s.navMode, onChange: (v) => save({ navMode: v }),
          options: [{ value: "car", label: "Autó" }, { value: "bicycle", label: "Bicikli" }, { value: "walk", label: "Séta" }] })),
      h("section", { class: "card stack" },
        h("h2", { class: "panel__section-title" }, "Kijelző"),
        segmented({ name: "theme", label: "Megjelenés", value: s.theme, onChange: (v) => save({ theme: v }),
          options: [{ value: "system", label: "Rendszer" }, { value: "light", label: "Világos" }, { value: "dark", label: "Sötét" }] }),
        h("div", { class: "field" }, h("label", { class: "field__label", for: "set-week" }, "Hét első napja"), weekStart)),
      h("section", { class: "card stack" },
        h("h2", { class: "panel__section-title" }, "Feladatok"),
        h("label", { class: "check", for: "set-req" }, requireCheck, h("span", {}, "A feladat befejezéséhez kötelező minden tételt kipipálni"))),
      pushSection(),
    ],
  });
}
