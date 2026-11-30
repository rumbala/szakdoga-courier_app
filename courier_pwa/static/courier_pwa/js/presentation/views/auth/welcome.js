import { h } from "../../dom.js";

export function welcomeScreen(router) {
  return h("div", { class: "screen--welcome" },
    h("section", { class: "welcome", "aria-labelledby": "welcome-title" },
      h("img", { class: "welcome__logo", src: "/static/courier_pwa/icons/icon.svg", width: 132, height: 132, alt: "" }),
      h("h1", { id: "welcome-title", class: "welcome__brand" }, "Suhanópari"),
      h("p", { class: "welcome__tagline" }, "Te kattintasz, mi szállítunk!"),
      h("div", { class: "stack" },
        h("button", { type: "button", class: "btn btn--primary", onclick: () => router.navigate("/login") }, "Bejelentkezés"),
        h("button", { type: "button", class: "btn btn--primary", onclick: () => router.navigate("/register/1") }, "Regisztráció"))));
}
