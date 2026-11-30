// Presentation: hash-alapú router (#/útvonal). Mindkét shell használja.
// Az útvonal: { path: "/task/:id", render: (params) => Node | { el, destroy? } | Promise<...>, mapScreen?: boolean }

import { h, clear } from "./dom.js";

function compile(path) {
  const keys = [];
  const re = new RegExp("^" + path.replace(/:([A-Za-z]+)/g, (_, k) => { keys.push(k); return "([^/]+)"; }) + "/?$");
  return { re, keys };
}

export function createRouter({ routes, outlet, notFoundPath = "/", guard, onRoute }) {
  const compiled = routes.map((r) => ({ ...r, ...compile(r.path) }));
  let current = null; // { destroy }
  let token = 0;

  function parse() {
    const raw = location.hash.replace(/^#/, "") || "/";
    const [path, query = ""] = raw.split("?");
    return { path, query: Object.fromEntries(new URLSearchParams(query)) };
  }

  async function render() {
    const my = ++token;
    const { path, query } = parse();
    const route = compiled.find((r) => r.re.test(path));
    if (!route) return navigate(notFoundPath, { replace: true });

    const params = { ...query };
    const m = path.match(route.re);
    route.keys.forEach((k, i) => { params[k] = decodeURIComponent(m[i + 1]); });

    if (guard) {
      const redirect = await guard(route, params);
      if (my !== token) return;
      if (redirect) return navigate(redirect, { replace: true });
    }

    current?.destroy?.();
    current = null;
    clear(outlet).appendChild(h("div", { class: "state state--loading" }, h("div", { class: "spinner" })));
    onRoute?.(route, params);

    let result;
    try {
      result = await route.render(params);
    } catch (err) {
      console.error("[router] a képernyő nem renderelhető:", err);
      result = h("div", { class: "state state--error" }, h("h2", {}, "Hiba történt"), h("p", {}, "A képernyő betöltése nem sikerült."));
    }
    if (my !== token) { result?.destroy?.(); return; }
    const el = result instanceof Node ? result : result.el;
    current = result instanceof Node ? null : result;
    clear(outlet).appendChild(el);
    outlet.scrollTop = 0;
  }

  function navigate(path, { replace = false } = {}) {
    const target = `#${path}`;
    if (location.hash === target) { render(); return; }
    if (replace) location.replace(target); else location.hash = target;
  }

  window.addEventListener("hashchange", render);
  return { start: render, navigate, refresh: render, back: () => history.back() };
}
