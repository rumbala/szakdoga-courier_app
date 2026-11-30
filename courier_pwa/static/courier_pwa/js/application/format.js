// Application: megjelenítési formázók (magyar nyelv).
const nf = new Intl.NumberFormat("hu-HU");
export const formatMoney = (n, currency = "Ft") => (n == null ? "—" : `${nf.format(n)} ${currency}`);
export const formatNumber = (n) => (n == null ? "—" : nf.format(n));

export function formatDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso.length <= 10 ? `${iso}T00:00:00` : iso);
  return Number.isNaN(d.getTime()) ? String(iso) : d.toLocaleDateString("hu-HU", { year: "numeric", month: "long", day: "numeric" });
}
export const toIsoDate = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
