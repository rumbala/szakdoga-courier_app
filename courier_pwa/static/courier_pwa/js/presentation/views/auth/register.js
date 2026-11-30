// Regisztráció: három lépés (figma_registration-*). A mezők a contracts.js FIELDS.register szerint mennek ki.
import { h, field } from "../../dom.js";
import { authLayout, formError, withBusy } from "./layout.js";
import { register } from "../../../infrastructure/api/authApi.js";
import { FIELDS } from "../../../domain/contracts.js";
import { userMessage, ApiError } from "../../../infrastructure/api/ApiError.js";

// A lépések között a kitöltött adatok memóriában maradnak (jelszót sosem írjuk lemezre).
const data = {};

function steps(n) {
  return h("p", { class: "steps", "aria-label": `${n}. lépés a 3-ból` }, `${n} / 3`);
}

/** Mezők létrehozása a leírásból; a következő lépés előtt a HTML5-validáció fut. */
function buildForm(specs, onValid, submitLabel) {
  const fields = specs.map((s) => ({ spec: s, f: field({ ...s, value: data[s.name] ?? s.value ?? "" }) }));
  const err = formError();
  const submit = h("button", { type: "submit", class: "btn btn--primary" }, submitLabel);
  const form = h("form", { class: "stack", novalidate: true, onsubmit: async (e) => {
    e.preventDefault();
    err.set("");
    let ok = true;
    for (const { spec, f } of fields) {
      const v = f.input.value.trim();
      let msg = "";
      if (spec.required !== false && !v) msg = "Kötelező mező.";
      else if (v && !f.input.checkValidity()) msg = "Érvénytelen érték.";
      else if (spec.validate) msg = spec.validate(v, fields) || "";
      f.setError(msg);
      if (msg) ok = false;
    }
    if (!ok) return;
    for (const { spec, f } of fields) data[spec.name] = f.input.value.trim();
    await onValid({ fields, err, submit });
  } }, fields.map((x) => x.f.el), err.el, submit);
  return { form, fields, err, submit };
}

export function registerStep1(router) {
  const { form } = buildForm([
    { label: "Vezetéknév", name: "lastName", autocomplete: "family-name" },
    { label: "Keresztnév", name: "firstName", autocomplete: "given-name" },
    { label: "Születési idő", name: "birthDate", type: "date", autocomplete: "bday" },
    { label: "Születési hely", name: "birthPlace" },
    { label: "Állampolgárság", name: "nationality", value: "Magyar" },
    { label: "Anyja neve", name: "mothersName" },
    { label: "Felhasználónév", name: "username", autocomplete: "username" },
    { label: "Jelszó", name: "password", type: "password", autocomplete: "new-password",
      validate: (v) => (v.length < 8 ? "Legalább 8 karakter legyen." : "") },
    { label: "Jelszó megerősítése", name: "password2", type: "password", autocomplete: "new-password",
      validate: (v, fs) => (v !== fs.find((x) => x.spec.name === "password").f.input.value ? "A két jelszó nem egyezik." : "") },
  ], () => router.navigate("/register/2"), "Tovább");
  return authLayout({ title: "Regisztráció – személyes adatok", onBack: () => router.navigate("/"),
    children: [h("p", { class: "auth__lead" }, "Regisztrálj és légy részese a Suhanópari csapatának!"), steps(1), form] });
}

export function registerStep2(router) {
  const { form } = buildForm([
    { label: "Irányítószám", name: "postalCode", inputmode: "numeric", autocomplete: "postal-code", maxlength: 10 },
    { label: "Város", name: "city", autocomplete: "address-level2" },
    { label: "Utca", name: "street", autocomplete: "address-line1" },
    { label: "Házszám", name: "houseNumber" },
    { label: "Emelet", name: "floor", required: false },
    { label: "Ajtó", name: "door", required: false },
    { label: "Csengő", name: "doorbell", required: false },
    { label: "Telefonszám (pl. +36 30 123 4567)", name: "phone", type: "tel", autocomplete: "tel", value: "+36 " },
    { label: "E-mail-cím", name: "email", type: "email", autocomplete: "email" },
  ], () => router.navigate("/register/3"), "Tovább");
  return authLayout({ title: "Lakcím és elérhetőség", onBack: () => router.navigate("/register/1"), children: [steps(2), form] });
}

export function registerStep3(router) {
  const licenseYes = h("input", { type: "radio", name: "license", value: "yes", id: "lic-yes", checked: data.hasLicense !== false });
  const licenseNo = h("input", { type: "radio", name: "license", value: "no", id: "lic-no", checked: data.hasLicense === false });
  const { form, err, submit } = buildForm([
    { label: "Bankszámlaszám", name: "bankAccount", placeholder: "11773016-12345678-00000000", inputmode: "numeric" },
    { label: "Kategória (járműtípus)", name: "vehicleType", options: FIELDS.vehicleTypes, value: FIELDS.vehicleTypes[0].value },
  ], async ({ err, submit }) => {
    const payload = { ...data, hasLicense: licenseYes.checked };
    delete payload.password2;
    try {
      await withBusy(submit, () => register(payload));
      for (const k of Object.keys(data)) delete data[k]; // jelszó és személyes adatok törlése a memóriából
      router.navigate("/register/done");
    } catch (error) {
      err.set(describeRegisterError(error));
    }
  }, "Küldés");

  const license = h("fieldset", { class: "radio-group" },
    h("legend", { class: "field__label" }, "Rendelkezel jogosítvánnyal?"),
    h("label", {}, licenseYes, " Igen"),
    h("label", {}, licenseNo, " Nem"));
  form.insertBefore(license, form.querySelector(".field:nth-of-type(2)"));
  licenseYes.addEventListener("change", () => { data.hasLicense = true; });
  licenseNo.addEventListener("change", () => { data.hasLicense = false; });

  return authLayout({ title: "Bank és jármű", onBack: () => router.navigate("/register/2"), children: [steps(3), form] });
}

export function registerDone(router) {
  return authLayout({
    title: "Regisztráció elküldve",
    children: h("div", { class: "stack" },
      h("p", {}, "Köszönjük! A regisztrációdat elküldtük."),
      h("button", { type: "button", class: "btn btn--primary", onclick: () => router.navigate("/login") }, "Tovább a bejelentkezéshez")),
  });
}

/** Szerveroldali mezőhibák (400) összefűzése olvasható üzenetté. */
function describeRegisterError(error) {
  if (error instanceof ApiError && error.status === 400 && error.data && typeof error.data === "object") {
    const parts = Object.entries(error.data).map(([k, v]) => `${k}: ${[].concat(v).join(" ")}`);
    if (parts.length) return parts.join(" · ");
  }
  return userMessage(error);
}
