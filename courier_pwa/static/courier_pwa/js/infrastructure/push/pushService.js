// Infrastructure: Web Push feliratkozás (VAPID). A push csak jelzés; részletes adat nem érkezik rajta.
// iOS-en a Web Push csak a kezdőképernyőre telepített PWA-ban érhető el.
import { subscribePush } from "../api/courierApi.js";

export const PushState = Object.freeze({
  UNSUPPORTED: "unsupported",
  NOT_CONFIGURED: "not-configured", // nincs VAPID publikus kulcs a Django-beállításokban
  DENIED: "denied",
  DEFAULT: "default",
  SUBSCRIBED: "subscribed",
  GRANTED_NO_SUB: "granted-no-subscription",
});

const vapidKey = () => document.querySelector('meta[name="vapid-public-key"]')?.content?.trim() || "";

function urlBase64ToUint8Array(b64) {
  const padded = (b64 + "=".repeat((4 - (b64.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/");
  const raw = atob(padded);
  return Uint8Array.from(raw, (c) => c.charCodeAt(0));
}

export async function getPushState() {
  if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) return PushState.UNSUPPORTED;
  if (!vapidKey()) return PushState.NOT_CONFIGURED;
  if (Notification.permission === "denied") return PushState.DENIED;
  if (Notification.permission === "default") return PushState.DEFAULT;
  const reg = await navigator.serviceWorker.ready;
  return (await reg.pushManager.getSubscription()) ? PushState.SUBSCRIBED : PushState.GRANTED_NO_SUB;
}

/** Engedélykérés + feliratkozás + a feliratkozás elküldése a backendnek. Felhasználói műveletből hívandó. */
export async function enablePush() {
  const state = await getPushState();
  if (state === PushState.UNSUPPORTED || state === PushState.NOT_CONFIGURED || state === PushState.DENIED) return state;
  if (Notification.permission !== "granted") {
    const result = await Notification.requestPermission();
    if (result !== "granted") return result === "denied" ? PushState.DENIED : PushState.DEFAULT;
  }
  const reg = await navigator.serviceWorker.ready;
  const subscription = (await reg.pushManager.getSubscription()) ||
    (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: urlBase64ToUint8Array(vapidKey()) }));
  await subscribePush(subscription.toJSON());   // backend-végpont: TERVEZETT/KITALÁLT (contracts.js)
  return PushState.SUBSCRIBED;
}
