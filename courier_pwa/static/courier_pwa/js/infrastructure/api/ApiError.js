// Infrastructure: egységes API-hibatípus.
//  kind: "network" | "timeout" | "http" | "auth"
//  uncertain: true, ha a kérés eredménye bizonytalan (hálózati hiba/időtúllépés módosító kérésnél)
export class ApiError extends Error {
  constructor({ kind, status = 0, data = null, message = "", uncertain = false, planned = false }) {
    super(message);
    this.name = "ApiError";
    this.kind = kind;
    this.status = status;
    this.data = data;
    this.uncertain = uncertain;
    this.planned = planned; // a végpont a dokumentáció szerint még tervezett
  }
}

const GENERIC = {
  400: "A megadott adatok hibásak.",
  401: "A munkamenet lejárt. Jelentkezz be újra.",
  403: "Ehhez a művelethez nincs jogosultságod.",
  404: "A kért adat vagy művelet nem érhető el.",
  500: "Szerverhiba történt. Kérjük, próbáld újra később.",
};

/** A backend JSON-hibaüzenetéből olvasható szöveg (technikai részletek nélkül). */
export function extractMessage(data) {
  if (!data) return "";
  if (typeof data === "string") return data.length < 200 && !data.includes("<") ? data : "";
  if (Array.isArray(data)) return data.map(extractMessage).filter(Boolean).join(" ");
  if (typeof data === "object") {
    for (const key of ["detail", "message", "error"]) {
      if (data[key]) return extractMessage(data[key]);
    }
    return Object.values(data).map(extractMessage).filter(Boolean).join(" ");
  }
  return "";
}

export function genericMessage(status) {
  if (status >= 500) return GENERIC[500];
  return GENERIC[status] || "Ismeretlen hiba történt.";
}

/** A felhasználónak megjeleníthető üzenet egy hibából. */
export function userMessage(err) {
  if (!(err instanceof ApiError)) return "Váratlan hiba történt.";
  if (err.kind === "network") return "A szerver nem érhető el. Ellenőrizd az internetkapcsolatot.";
  if (err.kind === "timeout") return "A szerver nem válaszolt időben.";
  if (err.kind === "auth") return GENERIC[401];
  if (err.status === 404 && err.planned) return "Ez a funkció még nem érhető el a szerveren.";
  if (err.status >= 500) return GENERIC[500]; // szerverhibánál nem mutatunk technikai részletet
  if (err.status === 400 || err.status === 403) return extractMessage(err.data) || genericMessage(err.status);
  return genericMessage(err.status);
}
