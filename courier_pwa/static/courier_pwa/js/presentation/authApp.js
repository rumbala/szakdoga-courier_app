// Presentation: a kijelentkezett shell (auth.html) belépési pontja.
import { createRouter } from "./router.js";
import { restoreSession } from "../application/session.js";
import { authFlow } from "../application/authService.js";
import { welcomeScreen } from "./views/auth/welcome.js";
import { loginScreen } from "./views/auth/login.js";
import { methodScreen, otpScreen } from "./views/auth/twofa.js";
import { forgotScreen } from "./views/auth/forgot.js";
import { registerStep1, registerStep2, registerStep3, registerDone } from "./views/auth/register.js";

export async function startAuthApp() {
  const outlet = document.getElementById("screen");

  const state = await restoreSession();
  if (state !== "anonymous") { location.replace("/app/"); return; } // már van munkamenet

  const router = createRouter({
    outlet,
    notFoundPath: "/",
    routes: [
      { path: "/", render: () => welcomeScreen(router) },
      { path: "/login", render: () => loginScreen(router) },
      { path: "/2fa", render: () => methodScreen(router) },
      { path: "/2fa/code", render: () => otpScreen(router) },
      { path: "/forgot", render: () => forgotScreen(router) },
      { path: "/register/1", render: () => registerStep1(router) },
      { path: "/register/2", render: () => registerStep2(router) },
      { path: "/register/3", render: () => registerStep3(router) },
      { path: "/register/done", render: () => registerDone(router) },
    ],
    // A 2FA-lépések csak futó bejelentkezési folyamatban érhetők el.
    guard: (route) => (route.path.startsWith("/2fa") && !authFlow.active ? "/login" : null),
  });
  router.start();
}
