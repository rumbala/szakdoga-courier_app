// Application: a felhasználóhoz kötött, helyben tárolt adatok egy helyen törölhetők (kijelentkezéskor).
const KEYS = ["courier.activeTask"];

export function clearUserData() {
  try { KEYS.forEach((k) => localStorage.removeItem(k)); } catch (e) { /* tiltott tárolás */ }
}
