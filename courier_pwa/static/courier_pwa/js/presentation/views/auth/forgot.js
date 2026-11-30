import { h, field } from "../../dom.js";
import { authLayout, formError, withBusy } from "./layout.js";
import { requestPasswordReset } from "../../../infrastructure/api/authApi.js";
import { userMessage } from "../../../infrastructure/api/ApiError.js";

export function forgotScreen(router) {
  const email = field({ label: "E-mail-cím", name: "email", type: "email", autocomplete: "email", placeholder: "pelda@email.hu" });
  const err = formError();
  const info = h("p", { class: "form-info", role: "status" });
  const submit = h("button", { type: "submit", class: "btn btn--primary" }, "Küldés");

  const form = h("form", { class: "stack", novalidate: true, onsubmit: async (e) => {
    e.preventDefault();
    err.set(""); info.textContent = "";
    if (!email.input.checkValidity() || !email.input.value) return email.setError("Adj meg érvényes e-mail-címet.");
    email.setError("");
    try {
      await withBusy(submit, () => requestPasswordReset(email.input.value.trim()));
      // Szándékosan semleges üzenet: nem áruljuk el, hogy az e-mail-cím létezik-e.
      info.textContent = "Ha a cím regisztrált, elküldtük a további teendőket.";
    } catch (error) { err.set(userMessage(error)); }
  } }, h("p", { class: "auth__lead" }, "Add meg a regisztrált e-mail-címedet az új jelszó igényléséhez."), email.el, err.el, info, submit);

  return authLayout({ title: "Új jelszó igénylése", onBack: () => router.navigate("/login"), children: form });
}
