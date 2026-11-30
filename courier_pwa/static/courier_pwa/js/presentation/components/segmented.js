// Presentation: választógombok (egyszerre egy aktív), pl. téma vagy navigációs mód.
import { h } from "../dom.js";

/** @param {{name:string, label:string, options:{value:string,label:string}[], value:string, onChange:(v:string)=>void}} cfg */
export function segmented({ name, label, options, value, onChange }) {
  const group = h("div", { class: "segmented", role: "radiogroup", "aria-label": label },
    options.map((o) => h("label", { class: "segmented__opt" },
      h("input", { type: "radio", name, value: o.value, checked: o.value === value, onchange: () => onChange(o.value) }),
      h("span", {}, o.label))));
  return h("div", { class: "stack" }, h("div", { class: "field__label" }, label), group);
}
