import { h, field } from "../../dom.js";
import { authLayout, formError, withBusy } from "./layout.js";
import { startLogin, chooseMethod } from "../../../application/authService.js";
import { userMessage } from "../../../infrastructure/api/ApiError.js";

export function loginScreen(router) {
  const username = field({ label: "Felhasználónév", name: "username", autocomplete: "username" });
  const password = field({ label: "Jelszó", name: "password", type: "password", autocomplete: "current-password" });
  const err = formError();
  const submit = h("button", { type: "submit", class: "btn btn--primary" }, "Bejelentkezés");

  const form = h("form", { class: "stack", novalidate: true, onsubmit: async (e) => {
    e.preventDefault();
    err.set("");
    username.setError(""); password.setError("");
    if (!username.input.value.trim()) return username.setError("Add meg a felhasználónevet.");
    if (!password.input.value) return password.setError("Add meg a jelszót.");
    try {
      const methods = await withBusy(submit, () => startLogin(username.input.value.trim(), password.input.value));
      // if (methods.length === 1) {
      //   // Egyetlen mód esetén nincs mit választani: a kód küldését azonnal kérjük.
      //   await withBusy(submit, () => chooseMethod(methods[0]));
      //   router.navigate("/2fa/code");
      // } else {
        router.navigate("/2fa");
      // }
    } catch (error) {
      err.set(error?.status === 401 || error?.status === 400 ? "Hibás felhasználónév vagy jelszó." : userMessage(error));
    }
  } },
    h("p", { class: "auth__lead" }, "Már csak egy lépés választ el attól, hogy ismét Suhanópari legyél!"),
    username.el, password.el, err.el, submit,
    h("button", { type: "button", class: "btn btn--link", onclick: () => router.navigate("/forgot") }, "Elfelejtett jelszó?"));

  return authLayout({ title: "Bejelentkezés", onBack: () => router.navigate("/"), children: form });
}
