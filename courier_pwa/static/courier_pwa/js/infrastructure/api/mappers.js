// Infrastructure: a backend JSON-ja ↔ frontend modellek. A mezőnevek a contracts.js-ből jönnek.
import { FIELDS } from "../../domain/contracts.js";
import { isTaskType } from "../../domain/taskTypes.js";

const T = FIELDS.task;

function mapPoint(raw) {
  if (!raw) return null;

  const P = T.point;
  const rawAddress = raw[P.address];

  const address = rawAddress
    ? [
        rawAddress.city,
        rawAddress.postal_code,
        rawAddress.street,
        rawAddress.house_number,
        rawAddress.floor_number,
        rawAddress.door_number,
      ].filter(Boolean).join(", ")
    : null;

  return {
    name: raw[P.name] ?? null,
    address,
    latitude: raw[P.latitude] != null ? Number(raw[P.latitude]) : null,
    longitude: raw[P.longitude] != null ? Number(raw[P.longitude]) : null,
    phone: raw[P.phone] ?? null,
  };
}

/** Felkínált (még el nem fogadott) feladat – rövidített adatok. */
export function mapOffer(raw) {
  if (!raw) return null;
  const type = raw[T.type];
  return {
    id: raw[T.id],
    status: raw[T.status],
    type: isTaskType(type) ? type : null,
    pickup: mapPoint(raw[T.pickup]),
    dropoff: mapPoint(raw[T.dropoff]),
    fee: raw[T.fee] ?? null,
    bonus: raw[T.bonus] ?? null,
    currency: raw[T.currency] ?? "Ft",
    pickupEtaMinutes: raw[T.pickupEtaMinutes] ?? null,
    deliveryEtaMinutes: raw[T.deliveryEtaMinutes] ?? null,
    tip: raw[T.tip] ?? 0,
    distanceKm: raw[T.distance] ?? null,
  };
}

/** Elfogadott feladat teljes adatcsomagja (elfogadás válasza). */
export function mapActiveTask(raw) {
  const base = mapOffer(raw);
  if (!base) return null;
  const I = T.item;
  return {
    ...base,
    restaurant: raw[T.restaurant] ? { name: raw[T.restaurant][T.point.name] ?? null, address: raw[T.restaurant][T.point.address] ?? null } : null,
    customer: mapPoint(raw[T.customer]),
    orderCode: raw[T.orderCode] ?? null,
    items: (raw[T.items] || []).map((i) => ({ id: i[I.id], name: i[I.name], quantity: i[I.quantity] ?? 1 })),
    routeGeometry: raw[T.routeGeometry] ?? null,
  };
}

export function mapProfile(raw) {
  if (!raw) return null;
  const P = FIELDS.profile, E = P.equipmentItem;
  return {
    firstName: raw[P.firstName] ?? "",
    lastName: raw[P.lastName] ?? "",
    email: raw[P.email] ?? "",
    phone: raw[P.phone] ?? "",
    equipment: (raw[P.equipment] || []).map((e) => ({
      name: e[E.name], size: e[E.size] ?? null, deposit: e[E.deposit] ?? null,
      deductionDate: e[E.deductionDate] ?? null, handoverDate: e[E.handoverDate] ?? null,
    })),
  };
}

export function mapArea(raw) {
  const A = FIELDS.area;
  return {
    id: raw[A.id], name: raw[A.name], occupancy: raw[A.occupancy] ?? null,
    active: raw[A.active] !== false, selected: !!raw[A.selected],
    bonusUntil: raw[A.bonusUntil] ?? null, bonusLabel: raw[A.bonusLabel] ?? null,
    vehicleType: raw[A.vehicleType] ?? null,
  };
}
