import { h, field } from "../../dom.js";
import { authLayout, formError, withBusy } from "./layout.js";
import { authFlow, chooseMethod, confirmCode, cancelLogin } from "../../../application/authService.js";
import { userMessage } from "../../../infrastructure/api/ApiError.js";

const METHOD_LABELS = { email: "E-mail", sms: "SMS" };

export function methodScreen(router) {
  console.log("authFlow:", authFlow);
  console.log("authFlow.methods:", authFlow.methods);
  const err = formError();
  const buttons = authFlow.methods.map((m) => {
    const btn = h("button", { type: "button", class: "btn btn--primary" }, `Kód küldése: ${METHOD_LABELS[m] || m}`);
    btn.addEventListener("click", async () => {
      err.set("");
      try {
        await withBusy(btn, () => chooseMethod(m));
        router.navigate("/2fa/code");
      } catch (error) { err.set(userMessage(error)); }
    });
    return btn;
  });
  const empty = buttons.length ? null : h("p", { class: "form-error" }, "Nincs elérhető második azonosítási mód. Fordulj az ügyfélszolgálathoz.");
  return authLayout({
    title: "Azonosítás",
    onBack: () => { cancelLogin(); router.navigate("/login"); },
    children: h("div", { class: "stack" }, h("p", { class: "auth__lead" }, "Válaszd ki, hová küldjük a hatjegyű kódot2."), buttons, empty, err.el),
  });
}

export function otpScreen(router) {
  const code = field({ label: "Hatjegyű kód", name: "code", autocomplete: "one-time-code", inputmode: "numeric", maxlength: 6, placeholder: "000000" });
  const err = formError();
  const otpCode = authFlow.otpCode;
	const otpInfo = otpCode
  ? h("div", { class: "auth__otpCode" },
      `[TEST]: kapott otp code: ${otpCode}`
    )
  : h("div", {}, "");
  const submit = h("button", { type: "submit", class: "btn btn--primary" }, "Megerősítés");
  const resend = h("button", { type: "button", class: "btn btn--link" }, "Kód újraküldése");
  let timer = null;

  function cooldown(seconds) {
    let left = seconds;
    resend.disabled = true;
    const tick = () => {
      resend.textContent = left > 0 ? `Kód újraküldése (${left} mp)` : "Kód újraküldése";
      if (left-- <= 0) { resend.disabled = false; clearInterval(timer); }
    };
    clearInterval(timer);
    tick();
    timer = setInterval(tick, 1000);
  }
  cooldown(30);

  resend.addEventListener("click", async () => {
    err.set("");
    try { await chooseMethod(authFlow.method); cooldown(30); } catch (error) { err.set(userMessage(error)); }
  });

  const form = h("form", { class: "stack", novalidate: true, onsubmit: async (e) => {
    e.preventDefault();
    err.set(""); code.setError("");
    const value = code.input.value.trim();
    if (!/^\d{6}$/.test(value)) return code.setError("A kód hat számjegyből áll.");
    try {
      await withBusy(submit, () => confirmCode(value));
      location.replace("/app/"); // a belépés kész: átlépés a bejelentkezett shellbe
    } catch (error) {
      err.set(error?.status === 400 || error?.status === 401 ? "Hibás vagy lejárt kód." : userMessage(error));
    }
  } },
    h("p", { class: "auth__lead" }, "Add meg a kapott egyszer használatos kódot."),
    otpInfo, code.el, err.el, submit, resend);

  return {
    el: authLayout({ title: "Kód megadása", onBack: () => router.navigate("/2fa"), children: form }),
    destroy: () => clearInterval(timer),
  };
}
