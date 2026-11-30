// Application: szállítási terület(ek) adatai (város, elfoglaltság, bónusz). Végpont: TERVEZETT/KITALÁLT.
import { createStore } from "./store.js";
import { getDeliveryAreas } from "../infrastructure/api/courierApi.js";

const store = createStore({ areas: null, loading: false, error: null, version: 0 });

export const areaState = {
  get: store.get,
  subscribe: store.subscribe,
  selected() {
    const a = store.get().areas || [];
    return a.find((x) => x.selected) || a.find((x) => x.active) || a[0] || null;
  },
  async load(force = false) {
    const s = store.get();
    if (s.loading || (s.areas && !force)) return;
    store.set({ loading: true, error: null });
    try {
      const areas = await getDeliveryAreas();
      store.set((x) => ({ ...x, areas, loading: false, version: x.version + 1 }));
    } catch (error) {
      store.set((x) => ({ ...x, loading: false, error, version: x.version + 1 }));
    }
  },
};
