// Application: bejelentkezési folyamat (jelszó → 2FA-mód → OTP → JWT) és kijelentkezés.
import * as authApi from "../infrastructure/api/authApi.js";
import { tokenStore } from "../infrastructure/storage/tokenStore.js";
import { clearUserData } from "./userData.js";

// A 2FA-folyamat átmeneti állapota (memóriában, a pre_auth_token-nel együtt).
const flow = { methods: [], method: null, otpCode: null };

export const authFlow = {
  get methods() { return flow.methods; },
  get method() { return flow.method; },
  get active() { return !!tokenStore.getPreAuth(); },
  get otpCode() { return flow.otpCode; }
};

export async function startLogin(username, password) {
  const { preAuthToken, methods } = await authApi.login(username, password);
  tokenStore.setPreAuth(preAuthToken);
  flow.methods = methods;
  flow.method = null;
  return methods;
}

export async function chooseMethod(method) {
  const response = await authApi.selectTwoFaMethod(method);

  flow.method = method;
  flow.otpCode = response?.otp ?? null;
}

export async function confirmCode(code) {
  const { access, refresh } = await authApi.verifyTwoFaCode(code);
  tokenStore.setAccess(access);
  tokenStore.setRefresh(refresh);
  tokenStore.setPreAuth(null);
  flow.methods = [];
  flow.method = null;
}

export function cancelLogin() {
  tokenStore.setPreAuth(null);
  flow.methods = [];
  flow.method = null;
}

/** Szerveroldali kijelentkezés. Hibánál továbbdobja (a hívó dönt a helyi kijelentkezésről). */
export async function logoutRemote() {
  await authApi.logout();
}

/** Helyi adatok törlése (tokenek, aktív feladat, cache). */
export function logoutLocal() {
  tokenStore.clear();
  clearUserData();
}
