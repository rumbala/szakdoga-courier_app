// Application: a futár profilja (memóriában, egyszeri lekéréssel).
import { createStore } from "./store.js";
import { getProfile } from "../infrastructure/api/courierApi.js";
import { availability } from "./availability.js";

const store = createStore({ profile: null, loading: false, error: null });

export const profileState = {
  get: store.get,
  subscribe: store.subscribe,
  async load(force = false) {
    if (store.get().profile && !force) return store.get().profile;
    store.set({ loading: true, error: null });
    try {
      const result = await getProfile();
      const profile = result.profile;
      console.log("TELJES GET PROFILE VÁLASZ:", result);
      console.log("PROFILE KEYS:", Object.keys(profile ?? {}));
      console.log("FIRST NAME:", profile?.firstName);
      console.log("LAST NAME:", profile?.lastName);
      availability.initialize(result.online);
      store.set({ profile, loading: false });
      return profile;
    } catch (error) {
      store.set({ loading: false, error });
      throw error;
    }
  },
  displayName() {
    const p = store.get().profile;
    //console.log("debug",p.lastName);
    return p ? `${p.lastName} ${p.firstName}`.trim() : "";
  },
};
