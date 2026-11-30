// Presentation: kis DOM-építő segéd. Szándékosan nincs innerHTML – a szövegek textContent-ként kerülnek be.

/**
 * h("button", { class: "btn", onclick: fn, "aria-label": "x", dataset: {a: 1} }, "Szöveg", childNode)
 */
export function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value == null || value === false) continue;
    if (key === "class") el.className = value;
    else if (key === "dataset") Object.assign(el.dataset, value);
    else if (key.startsWith("on") && typeof value === "function") el.addEventListener(key.slice(2).toLowerCase(), value);
    else if (key in el && key !== "list" && key !== "style") el[key] = value;
    else el.setAttribute(key, value === true ? "" : value);
  }
  append(el, children);
  return el;
}

export function append(parent, children) {
  for (const child of [].concat(children)) {
    if (Array.isArray(child)) append(parent, child);
    else if (child == null || child === false) continue;
    else parent.appendChild(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return parent;
}

export function clear(el) {
  while (el.firstChild) el.removeChild(el.firstChild);
  return el;
}

/** Űrlapmező (címke + input + hibahely). Visszatér: { el, input, setError } */
export function field({ label, name, type = "text", value = "", placeholder = "", autocomplete, required = true, inputmode, maxlength, options }) {
  const id = `f-${name}`;
  const errorEl = h("div", { class: "field__error", id: `${id}-err`, role: "alert" });
  const input = options
    ? h("select", { class: "field__input", id, name, required }, ...options.map((o) =>
        h("option", { value: o.value, selected: o.value === value }, o.label)))
    : h("input", { class: "field__input", id, name, type, value, placeholder, autocomplete, required, inputmode, maxlength });
  input.setAttribute("aria-describedby", errorEl.id);
  const el = h("div", { class: "field" }, h("label", { class: "field__label", for: id }, label), input, errorEl);
  return {
    el,
    input,
    setError(message) {
      errorEl.textContent = message || "";
      input.setAttribute("aria-invalid", message ? "true" : "false");
    },
  };
}
