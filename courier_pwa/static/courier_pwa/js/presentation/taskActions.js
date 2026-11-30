// Presentation: feladatműveletek egységes visszajelzéssel (elfogadás, elutasítás, teljesítés).
import { taskState } from "../application/taskState.js";
import { TaskType } from "../domain/taskTypes.js";
import { ApiError, userMessage } from "../infrastructure/api/ApiError.js";
import { openModal } from "./components/modal.js";
import { showToast } from "./components/toast.js";

/** Bizonytalan kimenetel (hálózati hiba/időtúllépés módosító kérésnél): nincs automatikus újrapróbálás. */
function uncertainModal(retry) {
  openModal({
    title: "A művelet eredménye bizonytalan",
    body: "A kapcsolat megszakadt, ezért nem tudjuk, hogy a szerver feldolgozta-e a kérést. Ellenőrizd a kapcsolatot, majd próbáld újra.",
    actions: [{ label: "Újrapróbálom", onClick: retry }, { label: "Bezár", kind: "secondary" }],
  });
}

async function run(fn, retry) {
  try { return { ok: true, value: await fn() }; }
  catch (err) {
    if (err instanceof ApiError && err.uncertain) uncertainModal(retry);
    else showToast(userMessage(err), { kind: "error", duration: 5000 });
    return { ok: false, error: err };
  }
}

export async function acceptOffer(router) {
  const isDelivery = taskState.get().offered?.type === TaskType.DELIVERY;
  const r = await run(() => taskState.accept(), () => acceptOffer(router));
  if (r.ok) { showToast(isDelivery ? "Kiszállítás elindítva." : "Feladat elfogadva.", { kind: "success" }); router.navigate("/"); }
  else if (!taskState.get().offered) router.navigate("/"); // az ajánlat időközben elveszett
}

export async function rejectOffer(router) {
  const r = await run(() => taskState.reject(), () => rejectOffer(router));
  if (r.ok) { showToast("Feladat elutasítva."); router.navigate("/"); }
}

export async function completeActive(router) {
  const type = taskState.get().active?.type;
  const r = await run(() => taskState.complete(), () => completeActive(router));
  if (!r.ok) return;
  if (type === TaskType.PICKUP) {
    showToast("Felvétel rögzítve.", { kind: "success" });
    if (taskState.get().offered) router.navigate("/offer"); // a backend felkínálta a DELIVERY feladatot
  } else {
    showToast("Kiszállítás teljesítve.", { kind: "success" });
  }
}
