// Infrastructure: futárhoz kapcsolódó végpontok (profil, pozíció, elérhetőség, pénzügyek, statisztika…).
import { ENDPOINTS, FIELDS } from "../../domain/contracts.js";
import { request } from "./httpClient.js";
import { mapProfile, mapArea } from "./mappers.js";

export async function getProfile() {
  //return mapProfile(await request(ENDPOINTS.profile));
  const raw = await request(ENDPOINTS.profile);
  return {
    profile: mapProfile(raw),
    online: raw.online,
  };
  
}

/**
 * Pozíció küldése. A koordináták GeoJSON-sorrendben: [longitude, latitude] (SRID 4326).
 * A body struktúrája a contracts.js-ben van megadva (ELLENŐRIZENDŐ).
 */
export function sendPosition(fix) {
  const P = FIELDS.position;
  return request(ENDPOINTS.position, {
    timeoutMs: 8000,
    body: {
      [P.location]: { type: "Point", coordinates: [fix.lng, fix.lat] },
      [P.accuracy]: Math.round(fix.accuracy),
      [P.recordedAt]: new Date(fix.timestamp).toISOString(),
    },
  });
}

export function setAvailability(action) {
  return request(ENDPOINTS.availability, { body: { [FIELDS.availability.req.action]: action ? "available" : "offline" } });
}

export function subscribePush(subscription) {
  return request(ENDPOINTS.pushSubscribe, { body: { [FIELDS.push.req.subscription]: subscription } });
}

export async function getDeliveryAreas() {
  const data = await request(ENDPOINTS.deliveryAreas);
  return (Array.isArray(data) ? data : data?.results || []).map(mapArea);
}
export function selectDeliveryArea(id) {
  return request(ENDPOINTS.selectArea, { body: { id } });
}

export function getFinance() {
  return request(ENDPOINTS.finance).then((d) => {
    const F = FIELDS.finance, P = F.payout;
    return {
      currentEarnings: d?.[F.currentEarnings] ?? null,
      asOf: d?.[F.asOf] ?? null,
      currency: d?.[F.currency] ?? "Ft",
      payouts: (d?.[F.payouts] || []).map((p) => ({
        id: p[P.id], payoutDate: p[P.payoutDate], periodStart: p[P.periodStart], periodEnd: p[P.periodEnd],
        deliveryCount: p[P.deliveryCount], amount: p[P.amount],
      })),
    };
  });
}
export function getPayoutDetail(id) {
  return request(ENDPOINTS.payoutDetail, { pathParams: id }).then((d) => {
    const F = FIELDS.finance;
    return (d?.[F.detailDays] || []).map((x) => ({ date: x[F.day.date], deliveryCount: x[F.day.deliveryCount], amount: x[F.day.amount] }));
  });
}

export function getStatistics({ period, from, to }) {
  const R = FIELDS.statistics.req, S = FIELDS.statistics.res;
  return request(ENDPOINTS.statistics, { query: { [R.period]: period, [R.from]: from, [R.to]: to } }).then((d) => ({
    successfulDeliveries: d?.[S.successfulDeliveries] ?? 0,
    distanceKm: d?.[S.distanceKm] ?? 0,
    estimatedPayments: d?.[S.estimatedPayments] ?? 0,
    currency: d?.[S.currency] ?? "Ft",
  }));
}

export function getPreviousTask() {
  const P = FIELDS.previousTask;
  return request(ENDPOINTS.previousTask).then((d) => d && ({
    type: d[P.type], completedAt: d[P.completedAt], from: d[P.from], to: d[P.to], fee: d[P.fee],
  }));
}
export function getTodayCount() {
  return request(ENDPOINTS.todayTasks).then((d) => d?.[FIELDS.todayTasks.count] ?? 0);
}
export function getZones() {
  return request(ENDPOINTS.zones).then((d) => d?.[FIELDS.zones.geojson] ?? null);
}
