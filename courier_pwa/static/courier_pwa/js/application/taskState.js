// Application: a feladatfolyamat állapota (felkínált → elfogadott/aktív → teljesített).
// A feladatállapotokat a BACKEND határozza meg; a frontend csak a válaszok alapján frissül,
// és sosem tekint egy műveletet sikeresnek a backend visszaigazolása nélkül.
import { createStore } from "./store.js";
import { TaskType } from "../domain/taskTypes.js";
import { getOfferedTask, acceptTask, rejectTask, completeTask, getActiveTask } from "../infrastructure/api/taskApi.js";
import { ApiError } from "../infrastructure/api/ApiError.js";
import { isOnline } from "../infrastructure/network/connectivity.js";

const KEY = "courier.activeTask";

// Az aktív feladat adatait helyben tartjuk (újratöltés és offline megjelenítés miatt, API_SPEC/PWA_SPEC 4.1);
// kijelentkezéskor és teljesítéskor törlődik.
function load() {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY));
    return raw?.task ? raw : null;
  } catch (e) { return null; }
}
function persist(task, checked) {
  try {
    if (!task) localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, JSON.stringify({ task, checked, savedAt: Date.now() }));
  } catch (e) { /* tiltott tárolás: csak memóriában él */ }
}

const saved = load();
const store = createStore({
  offered: null,
  active: saved?.task ?? null,
  checked: saved?.checked ?? [],   // pipált tételek azonosítói
  busy: false,
});

function setBusy(busy) { store.set({ busy }); }

export const taskState = {
  get: store.get,
  subscribe: store.subscribe,

async restore() {
  if (!isOnline()) return;

  try {
    const active = await getActiveTask();

    if (active && active.status === "CREATED") {
      store.set({
        active: null,
        offered: active,
      });

      persist(null, store.get().checked);
      return;
    }

    if (active) {
      store.set({
        active,
        offered: null,
      });

      persist(active, store.get().checked);
    } else {
      store.set({
        active: null,
        checked: [],
      });

      persist(null, []);

      await this.refreshOffered();
    }
  } catch (err) {
    console.error("[TASK RESTORE] Hiba:", err);
    // Hálózati hiba esetén megtartjuk a lokális adatokat.
  }
},

  /** Felkínált feladat lekérése (push értesítés, induláskor, kapcsolat-visszaálláskor). */
  async refreshOffered() {
    if (store.get().active || !isOnline()) return store.get().offered;
    try {
      const offered = await getOfferedTask();
      store.set({ offered });
      return offered;
    } catch (err) {
      return store.get().offered;      // átmeneti hiba: nem rontjuk el az állapotot
    }
  },

  /** Elfogadás (DELIVERY esetén ez a "Kezdés"). Hibánál továbbdobja az ApiError-t. */
  async accept() {
    const offer = store.get().offered;
    setBusy(true);
    try {
      const task = await acceptTask(offer.id);
      store.set({ active: task, offered: null, checked: [] });
      persist(task, []);
      return task;
    } catch (err) {
      // A feladat időközben elveszett: az ajánlatot eldobjuk.
      if (err instanceof ApiError && err.kind === "http" && err.status === 404) store.set({ offered: null });
      throw err;
    } finally { setBusy(false); }
  },

  /** Elutasítás – csak PICKUP feladatnál megengedett (API_SPEC 4.3/4.4). */
  async reject() {
    const offer = store.get().offered;
    if (offer?.type !== TaskType.PICKUP) throw new ApiError({ kind: "http", status: 403, message: "A kiszállítás nem utasítható el." });
    setBusy(true);
    try {
      await rejectTask(offer.id);
      store.set({ offered: null });
    } finally { setBusy(false); }
  },

  /** Teljesítés. Siker után: PICKUP esetén a backend a DELIVERY feladatot kínálja fel. */
  async complete() {
    const task = store.get().active;
    setBusy(true);
    try {
      await completeTask(task.id);
      store.set({ active: null, checked: [] });
      persist(null, []);
    } finally { setBusy(false); }
    if (task.type === TaskType.PICKUP) await this.refreshOffered();
    return task;
  },

  toggleItem(itemId) {
    const { checked, active } = store.get();
    const next = checked.includes(itemId) ? checked.filter((i) => i !== itemId) : [...checked, itemId];
    store.set({ checked: next });
    persist(active, next);
  },

  /** Kijelentkezéskor: memóriabeli állapot törlése (a tárolt adatot a userData.js törli). */
  reset() { store.set({ offered: null, active: null, checked: [], busy: false }); },
};
