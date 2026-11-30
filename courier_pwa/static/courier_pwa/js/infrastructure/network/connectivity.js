// Infrastructure: a hálózati kapcsolat állapota (böngészőszintű jelzés).
// Figyelem: a navigator.onLine csak azt jelzi, van-e hálózati interfész,
// azt nem, hogy a szerver elérhető. A szerver elérhetetlenségét az API-kliens
// (2. egység) külön hibakategóriaként kezeli.

export function isOnline() {
  return navigator.onLine !== false;
}

/** Feliratkozás az állapotváltozásra. Visszatérési érték: leiratkozó függvény. */
export function onConnectivityChange(callback) {
  const handler = () => callback(isOnline());
  window.addEventListener("online", handler);
  window.addEventListener("offline", handler);
  return () => {
    window.removeEventListener("online", handler);
    window.removeEventListener("offline", handler);
  };
}
