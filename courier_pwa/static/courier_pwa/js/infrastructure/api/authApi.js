// Infrastructure: hitelesítési végpontok. A JSON-leképezés a contracts.js alapján történik.
import { ENDPOINTS, FIELDS } from "../../domain/contracts.js";
import { request } from "./httpClient.js";
import { tokenStore } from "../storage/tokenStore.js";

const F = FIELDS;

function normalizeMethods(raw) {
  return (Array.isArray(raw) ? raw : [])
    .map((m) => (typeof m === "string" ? m : m?.method ?? m?.type ?? m?.value))
    .filter(Boolean);
}

export async function login(username, password) {
  const data = await request(ENDPOINTS.login, {
    auth: "none",
    body: { [F.login.req.username]: username, [F.login.req.password]: password },
  });
  return {
    preAuthToken: data?.[F.login.res.preAuthToken],
    methods: normalizeMethods(data?.[F.login.res.methods]),
  };
}

export function selectTwoFaMethod(method) {
  return request(ENDPOINTS.select2fa, { auth: "pre", body: { [F.select2fa.req.two_fa_type]: method } });
}

export async function verifyTwoFaCode(code) {
  const data = await request(ENDPOINTS.verify2fa, { auth: "pre", body: { [F.verify2fa.req.otp_code]: code } });
  return { access: data?.[F.verify2fa.res.access], refresh: data?.[F.verify2fa.res.refresh] };
}

export function logout() {
  return request(ENDPOINTS.logout, { body: { [F.logout.req.refresh]: tokenStore.getRefresh() } });
}

export function register(values) {
  const body = {};
  for (const [key, apiKey] of Object.entries(F.register)) {
    if (values[key] !== undefined && values[key] !== "") body[apiKey] = values[key];
  }
  return request(ENDPOINTS.register, { auth: "none", body });
}

export function requestPasswordReset(email) {
  return request(ENDPOINTS.passwordReset, { auth: "none", body: { [F.register.email]: email } });
}
