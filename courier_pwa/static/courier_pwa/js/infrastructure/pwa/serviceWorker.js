// Infrastructure: a Service Worker regisztrációja.
// Biztonságos kontextus kell hozzá (HTTPS vagy localhost).

export async function registerServiceWorker(url = "/sw.js") {
  if (!("serviceWorker" in navigator)) return null;
  if (!window.isSecureContext) {
    console.warn("[PWA] A Service Worker csak HTTPS-en vagy localhoston működik.");
    return null;
  }
  try {
    return await navigator.serviceWorker.register(url, { scope: "/" });
  } catch (err) {
    console.error("[PWA] A Service Worker regisztrációja sikertelen:", err);
    return null;
  }
}
