// Application: a munkamenet életciklusa (visszaállítás induláskor, kijelentkezés).
import { tokenStore } from "../infrastructure/storage/tokenStore.js";
import { refreshAccessToken } from "../infrastructure/api/httpClient.js";
import { ApiError } from "../infrastructure/api/ApiError.js";

/**
 * Munkamenet visszaállítása az app indulásakor.
 * @returns {Promise<"authenticated"|"anonymous"|"unverified">}
 *   unverified: van refresh token, de a szerver nem érhető el (offline használat)
 */
export async function restoreSession() {
  if (tokenStore.getAccess()) return "authenticated";
  if (!tokenStore.getRefresh()) return "anonymous";
  try {
    await refreshAccessToken();
    return "authenticated";
  } catch (err) {
    if (err instanceof ApiError && err.kind === "auth") return "anonymous";
    return "unverified"; // hálózati hiba/időtúllépés/szerverhiba: a munkamenetet nem dobjuk el
  }
}

export function hasStoredSession() {
  return !!tokenStore.getRefresh();
}
