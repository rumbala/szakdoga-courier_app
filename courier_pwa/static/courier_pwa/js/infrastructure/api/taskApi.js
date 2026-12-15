// Infrastructure: feladat-végpontok. FIGYELEM: az API_SPEC.md szerint mind TERVEZETT (nem létező) végpont.
import { ENDPOINTS } from "../../domain/contracts.js";
import { request } from "./httpClient.js";
import { ApiError } from "./ApiError.js";
import { mapOffer, mapActiveTask } from "./mappers.js";

/** A futárnak jelenleg felkínált feladat; null, ha nincs (404). */
export async function getOfferedTask() {
  try {
    return mapOffer(await request(ENDPOINTS.offeredTask));
  } catch (err) {
    if (err instanceof ApiError && err.kind === "http" && err.status === 404) return null;
    throw err;
  }
}

/** Elfogadás: a válasz a feladat teljes adatcsomagja. */
export async function acceptTask(id) {
  return mapActiveTask(await request(ENDPOINTS.acceptTask, { pathParams: id }));
}

/** A futár elfogadott vagy folyamatban lévő feladata. */
export async function getActiveTask() {
  try {
    return mapActiveTask(await request(ENDPOINTS.activeTask));
  } catch (err) {
    if (err instanceof ApiError && err.kind === "http" && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export function rejectTask(id) {
  return request(ENDPOINTS.rejectTask, { pathParams: id });
}

export function completeTask(id) {
  return request(ENDPOINTS.completeTask, { pathParams: id });
}
