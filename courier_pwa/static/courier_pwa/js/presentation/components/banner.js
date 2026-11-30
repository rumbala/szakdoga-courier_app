// Presentation: az oldal tetején megjelenő állapotsáv (pl. nincs hálózat).

/**
 * @param {string} id  azonosító: ugyanazzal az id-vel újrahívva felülírja a sávot
 * @param {string} text
 * @param {"offline"|"online"} kind
 */
export function showBanner(id, text, kind) {
  const root = document.getElementById("banner-root");
  if (!root) return;
  let el = root.querySelector(`[data-banner="${id}"]`);
  if (!el) {
    el = document.createElement("div");
    el.dataset.banner = id;
    root.appendChild(el);
  }
  el.className = `banner banner--${kind}`;
  el.textContent = text;
}

export function hideBanner(id) {
  const root = document.getElementById("banner-root");
  root?.querySelector(`[data-banner="${id}"]`)?.remove();
}
