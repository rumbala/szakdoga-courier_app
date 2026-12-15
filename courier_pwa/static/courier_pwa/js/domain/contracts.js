/*
 * API-SZERZŐDÉSEK – EGYETLEN HELY.
 *
 * Itt van minden végpont-útvonal, HTTP-metódus és JSON-mezőnév, amit a frontend használ.
 * A kód többi része kizárólag ezen keresztül hivatkozik rájuk, így a backenddel való
 * egyeztetés után elég ezt az egy fájlt átírni.
 *
 * Jelölések:
 *   [DOKUMENTÁLT]  az API_SPEC.md-ben szerepel (az útvonal a spec + a "courier/" prefix döntés alapján)
 *   [TERVEZETT]    az API_SPEC.md "tervezett végpontként" jelöli – még nem létezőként kezeljük
 *   [KITALÁLT]     a végpont és/vagy a mezőnevek NEM szerepelnek a dokumentációban,
 *                  a megrendelő kérésére itt, ideiglenesen lettek megadva – ELLENŐRIZENDŐ
 *
 * Minden [KITALÁLT] és [TERVEZETT] elemet a backenddel egyeztetni kell.
 */

export const API_BASE = "/api/";

/** Statikus ügyfélszolgálati szám (a megrendelő döntése: beégetett magyar szám). [PLACEHOLDER] */
export const SUPPORT_PHONE = "+36 1 234 5678";

/** Pozícióküldés gyakorisága (API_SPEC.md 5. pont: 3 másodperc). [DOKUMENTÁLT] */
export const POSITION_INTERVAL_MS = 3000;

/** Térkép: OpenStreetMap csempék (API-kulcs nélkül; használati feltételek: attribúció kötelező). */
export const TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
export const TILE_ATTRIBUTION = "&copy; OpenStreetMap-közreműködők";
/** Kezdőnézet a első GPS-pozíció előtt (Pécs). */
export const DEFAULT_MAP_CENTER = [46.0727, 18.2301];

/**
 * Felkínált feladat időszakos lekérdezése ms-ban. 0 = kikapcsolva (az API_SPEC szerint push jelzi az új feladatot).
 * Push nélküli demóhoz átállítható (pl. 20000).
 */
export const OFFER_POLL_INTERVAL_MS = 15000;

/** A route_geometry Encoded Polyline pontossága (Google: 5). [FELTÉTELEZETT – ELLENŐRIZENDŐ] */
export const POLYLINE_PRECISION = 5;

// ---------------------------------------------------------------- Végpontok
export const ENDPOINTS = {
  // --- Hitelesítés
  login:        { path: "courier/login/", method: "POST" },                         // [DONE]
  select2fa:    { path: "courier/login/2famethod/select/", method: "POST" },        // [DONE]
  verify2fa:    { path: "courier/login/2famethod/auth/", method: "POST" },          // [DONE]
  logout:       { path: "courier/logout/", method: "POST" },                        // [DONE]
  tokenRefresh: { path: "token/refresh/", method: "POST" },                         // [DONE]
  tokenVerify:  { path: "token/verify/", method: "POST" },                          // [test]
  register:     { path: "courier/register/", method: "POST" },                      // [test, mezők KITALÁLTAK]
  passwordReset:{ path: "courier/password-reset/", method: "POST", planned: true }, // [KITALÁLT]

  // --- Profil, pozíció, elérhetőség
  profile:      { path: "courier/profile/", method: "GET" },                        // [DONE]
  position:     { path: "courier/position/", method: "POST" },                      // [DONE]
  availability: { path: "courier/availability/", method: "PATCH" },                 // [DONE]
  pushSubscribe:{ path: "courier/push/subscribe/", method: "POST", planned: true }, // [KITALÁLT]

  // --- Feladatok (API_SPEC.md 4. pont)
  offeredTask:  { path: "courier/tasks/offered/", method: "GET", planned: true },   // [TERVEZETT]
  acceptTask:   { path: (id) => `courier/tasks/${id}/accept/`, method: "POST", planned: true },   // [TERVEZETT]
  rejectTask:   { path: (id) => `courier/tasks/${id}/reject/`, method: "POST", planned: true },   // [TERVEZETT]
  completeTask: { path: (id) => `courier/tasks/${id}/complete/`, method: "POST", planned: true }, // [TERVEZETT]
  activeTask:   { path: "courier/tasks/active/", method: "GET", planned: true },

  // --- A Figma-képernyőkhöz tartozó, dokumentálatlan végpontok [KITALÁLT]
  deliveryAreas:{ path: "courier/delivery-areas/", method: "GET", planned: true },
  selectArea:   { path: "courier/delivery-areas/select/", method: "POST", planned: true },
  finance:      { path: "courier/finance/", method: "GET", planned: true },
  payoutDetail: { path: (id) => `courier/finance/payouts/${id}/`, method: "GET", planned: true },
  statistics:   { path: "courier/statistics/", method: "GET", planned: true },
  previousTask: { path: "courier/tasks/previous/", method: "GET", planned: true },
  todayTasks:   { path: "courier/tasks/today/", method: "GET", planned: true },
  zones:        { path: "courier/zones/", method: "GET", planned: true },
};

// ---------------------------------------------------------------- Mezőnevek
// A bal oldal a frontend belső neve, a jobb oldal a backend JSON-kulcsa.
export const FIELDS = {
  login: {
    req: { username: "username", password: "password" },                // [DONE]
    res: { preAuthToken: "pre_auth_token", methods: "twofa_methods" },  // [DONE]
  },
  twofaMethods: { email: "email", sms: "sms" },                         // [DONE]
  select2fa: { req: { two_fa_type: "two_fa_type" } },                   // [DONE]
  verify2fa: {
    req: { otp_code: "otp_code" },                                      // [DONE]
    res: { access: "access", refresh: "refresh" },                      // [DONE]
  },
  token: {
    refreshReq: "refresh", refreshRes: "access", rotatedRefresh: "refresh", verifyReq: "token", // [SimpleJWT-szabvány]
  },
  logout: { req: { refresh: "refresh" } },                              // [DOKUMENTÁLT: refresh token]

  register: {                                                           // [KITALÁLT – Figma + megrendelői válasz alapján]
    username: "username", password: "password", email: "email",
    lastName: "last_name", firstName: "first_name", birthDate: "birth_date",
    birthPlace: "birth_place", nationality: "nationality", mothersName: "mothers_name",
    postalCode: "postal_code", city: "city", street: "street", houseNumber: "house_number",
    floor: "floor", door: "door", doorbell: "doorbell", phone: "phone",
    bankAccount: "bank_account", hasLicense: "has_license", vehicleType: "vehicle_type",
  },
  vehicleTypes: [                                                       // [KITALÁLT értékek]
    { value: "car", label: "Autó" },
    { value: "bicycle", label: "Kerékpár" },
    { value: "walking", label: "Gyalog" },
  ],

  profile: {                                                            // [DONE]
    firstName: "first_name", lastName: "last_name", email: "email", phone: "phone",
    equipment: "equipment",
    equipmentItem: { name: "name", size: "size", deposit: "deposit_value", deductionDate: "deduction_date", handoverDate: "handover_date" },
  },

  position: {                                                           // [KITALÁLT; a GeoJSON-sorrend DOKUMENTÁLT: [lon, lat]]
    location: "location", accuracy: "accuracy", recordedAt: "recorded_at",
  },
  availability: { 
	req: { action: "action" },
	res: { action: "action" },
  },                          // [KITALÁLT]
  push: { req: { subscription: "subscription" } },                      // [KITALÁLT]

  task: {                                                               // [KITALÁLT – a megrendelői válasz szerint az ajánlaton nincs vevőnév]
    id: "id", type: "type",                             // type: "PICKUP" | "DELIVERY" [DOKUMENTÁLT típusnevek]
    status: "status",                                                   //status 
    pickup: "pickup",                                                   // {name, address, latitude, longitude}
    dropoff: "dropoff",                                                 // {address, latitude, longitude}
    fee: "fee", bonus: "bonus", currency: "currency",
    pickupEtaMinutes: "pickup_eta_minutes", deliveryEtaMinutes: "delivery_eta_minutes",
    // csak az elfogadás utáni válaszban:
    restaurant: "restaurant",                                           // {name, address}
    customer: "customer",                                               // {name, address, phone}
    orderCode: "order_code", items: "items",                            // items: [{id, name, quantity}]
    routeGeometry: "route_geometry",                                    // [DOKUMENTÁLT kulcs]
    point: { name: "name", address: "address", latitude: "latitude", longitude: "longitude", phone: "phone" },
    item: { id: "id", name: "name", quantity: "quantity" },
    tip: "tip",
    distance: "distance_km",
  },

  area: {                                                               // [KITALÁLT]
    id: "id", name: "name", occupancy: "occupancy", active: "active", selected: "selected",
    bonusUntil: "bonus_until", bonusLabel: "bonus_label", vehicleType: "vehicle_type",
  },
  occupancyLabels: { low: "alacsony", medium: "közepes", high: "magas" }, // [KITALÁLT értékek]

  finance: {                                                            // [KITALÁLT]
    currentEarnings: "current_earnings", asOf: "as_of", currency: "currency", payouts: "payouts",
    payout: { id: "id", payoutDate: "payout_date", periodStart: "period_start", periodEnd: "period_end", deliveryCount: "delivery_count", amount: "amount" },
    detailDays: "days", day: { date: "date", deliveryCount: "delivery_count", amount: "amount" },
  },
  statistics: {                                                         // [KITALÁLT]
    req: { period: "period", from: "from", to: "to" },                  // period: day|week|month|custom
    res: { successfulDeliveries: "successful_deliveries", distanceKm: "distance_km", estimatedPayments: "estimated_payments", currency: "currency" },
  },
  previousTask: { type: "type", completedAt: "completed_at", from: "from", to: "to", fee: "fee" },   // [KITALÁLT]
  todayTasks: { count: "count" },                                       // [KITALÁLT]
  zones: { geojson: "zones" },                                          // GeoJSON FeatureCollection [KITALÁLT]
};
