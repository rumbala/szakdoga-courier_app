// Infrastructure: az egyetlen belépési pont a backend felé (Fetch API, JSON).
//  - Bearer token a hívó által megadott módon ("access" | "pre" | "none")
//  - 401 esetén egyszeri, egyidejű (single-flight) token-megújítás, majd a kérés ismétlése
//  - egységes hibatípus (ApiError), külön hálózati/időtúllépés kategóriával
import { API_BASE, ENDPOINTS, FIELDS } from "../../domain/contracts.js";
import { tokenStore } from "../storage/tokenStore.js";
import { ApiError, extractMessage, genericMessage } from "./ApiError.js";

const DEFAULT_TIMEOUT_MS = 15000;
export const SESSION_EXPIRED_EVENT = "courier:session-expired";

let refreshInFlight = null;

function resolvePath(endpoint, pathParams) {
  return typeof endpoint.path === "function" ? endpoint.path(...[].concat(pathParams ?? [])) : endpoint.path;
}

async function parseBody(response) {
  if (response.status === 204) return null;
  const text = await response.text();
  if (!text) return null;
  try { return JSON.parse(text); } catch (e) { return text; }
}

async function send(endpoint, { pathParams, query, body, auth, timeoutMs, signal }) {
  const url = new URL(API_BASE + resolvePath(endpoint, pathParams), window.location.origin);
  if (query) for (const [k, v] of Object.entries(query)) if (v != null) url.searchParams.set(k, v);

  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = auth === "access" ? tokenStore.getAccess() : auth === "pre" ? tokenStore.getPreAuth() : null;
  //if (token) headers.X-Pre-Auth-Token = `Bearer ${token}`;

  if (token) headers[auth === "access" ? "Authorization" : "X-Pre-Auth-Token"] = auth === "access" ? `Bearer ${token}` : token;

  
  const mutating = endpoint.method !== "GET";
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort("timeout"), timeoutMs);
  signal?.addEventListener("abort", () => controller.abort(signal.reason), { once: true });

  let response;
  try {
    response = await fetch(url, {
      method: endpoint.method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal: controller.signal,
      cache: "no-store", // hitelesített válaszokat nem tárolunk
    });
  } catch (err) {
    const timedOut = controller.signal.aborted && controller.signal.reason === "timeout";
    throw new ApiError({
      kind: timedOut ? "timeout" : "network",
      uncertain: mutating,
      planned: !!endpoint.planned,
      message: timedOut ? "timeout" : "network",
    });
  } finally {
    clearTimeout(timer);
  }

  const data = await parseBody(response);
  if (response.ok) return data;
  throw new ApiError({
    kind: "http",
    status: response.status,
    data,
    planned: !!endpoint.planned,
    message: extractMessage(data) || genericMessage(response.status),
  });
}

/** Access token megújítása a refresh tokennel. Egyszerre csak egy kérés fut. */
export function refreshAccessToken() {
  if (refreshInFlight) return refreshInFlight;
  const refresh = tokenStore.getRefresh();
  if (!refresh) return Promise.reject(new ApiError({ kind: "auth", status: 401 }));

  refreshInFlight = send(ENDPOINTS.tokenRefresh, {
    body: { [FIELDS.token.refreshReq]: refresh },
    auth: "none",
    timeoutMs: DEFAULT_TIMEOUT_MS,
  })
    .then((data) => {
      tokenStore.setAccess(data?.[FIELDS.token.refreshRes]);
      if (data?.[FIELDS.token.rotatedRefresh]) tokenStore.setRefresh(data[FIELDS.token.rotatedRefresh]);
      return tokenStore.getAccess();
    })
    .catch((err) => {
      // Csak a szerver tényleges elutasítása érvényteleníti a munkamenetet,
      // a hálózati hiba nem (offline is használható marad az app).
      if (err instanceof ApiError && err.kind === "http" && (err.status === 400 || err.status === 401)) {
        tokenStore.clear();
        window.dispatchEvent(new CustomEvent(SESSION_EXPIRED_EVENT));
        throw new ApiError({ kind: "auth", status: 401 });
      }
      throw err;
    })
    .finally(() => { refreshInFlight = null; });
  return refreshInFlight;
}

/**
 * @param {{path: string|Function, method: string, planned?: boolean}} endpoint  a contracts.js-ből
 * @param {{pathParams?: *, query?: object, body?: *, auth?: "access"|"pre"|"none", timeoutMs?: number, signal?: AbortSignal}} [options]
 */
export async function request(endpoint, options = {}) {
  const opts = { auth: "access", timeoutMs: DEFAULT_TIMEOUT_MS, ...options };
  try {
    return await send(endpoint, opts);
  } catch (err) {
    if (opts.auth === "access" && err instanceof ApiError && err.kind === "http" && err.status === 401) {
      await refreshAccessToken(); // sikertelenség esetén ApiError("auth")-ot dob
      return send(endpoint, opts);
    }
    throw err;
  }
}
