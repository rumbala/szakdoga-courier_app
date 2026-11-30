// Application: a futár elérhetősége (a Figma "online/offline"). NEM a hálózati kapcsolat!
// Bejelentkezés után alapértelmezetten nem elérhető (offline). A szerveroldali bekötés
import { createStore } from "./store.js";
import { setAvailability } from "../infrastructure/api/courierApi.js";

const KEY = "courier.online";
const read = () => { try { return sessionStorage.getItem(KEY) === "1"; } catch (e) { return false; } };
const write = (v) => { try { sessionStorage.setItem(KEY, v ? "1" : "0"); } catch (e) { /* nem kritikus */ } };

const store = createStore({ online: read() });

export const availability = {
  get online() { return store.get().online; },
  subscribe: (fn) => store.subscribe(fn),
  
  // Szerverről betöltött állapot
  initialize(online) {
    write(online);
    store.set({ online });
  },

  // Felhasználó által kezdeményezett állapotváltozás
  async set(online) {
    await setAvailability(online);
    write(online);
    store.set({ online });
  },
};
