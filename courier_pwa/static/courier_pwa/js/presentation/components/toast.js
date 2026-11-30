// Presentation: rövid, magától eltűnő visszajelzés.
const DEFAULT_MS = 3500;

/**
 * @param {string} message
 * @param {{kind?: "info"|"success"|"error", duration?: number}} [options]
 */
export function showToast(message, { kind = "info", duration = DEFAULT_MS } = {}) {
  const root = document.getElementById("toast-root");
  if (!root) return;
  const el = document.createElement("div");
  el.className = `toast toast--${kind}`;
  el.setAttribute("role", kind === "error" ? "alert" : "status");
  el.textContent = message; // textContent: nincs HTML-injektálás
  root.appendChild(el);
  setTimeout(() => el.remove(), duration);
}
