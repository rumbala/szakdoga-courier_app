// Infrastructure: JWT-k tárolása.
//  - access token: csak memóriában (15 perc élettartam, újraindításkor a refresh pótolja)
//  - refresh token: localStorage (7 nap), hogy az app újraindítása ne kényszerítsen új 2FA-t
//  - pre_auth_token: csak memóriában, a 2FA végéig
const REFRESH_KEY = "courier.refresh";

let accessToken = null;
let preAuthToken = null;

export const tokenStore = {
  getAccess: () => accessToken,
  setAccess: (t) => { accessToken = t || null; },

  getPreAuth: () => preAuthToken,
  setPreAuth: (t) => { preAuthToken = t || null; },

  getRefresh() {
    try { return localStorage.getItem(REFRESH_KEY); } catch (e) { return null; }
  },
  setRefresh(t) {
    try { t ? localStorage.setItem(REFRESH_KEY, t) : localStorage.removeItem(REFRESH_KEY); } catch (e) { /* tiltott tárolás */ }
  },

  clear() {
    accessToken = null;
    preAuthToken = null;
    this.setRefresh(null);
  },
};
