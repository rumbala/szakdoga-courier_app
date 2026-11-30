// Domain: feladattípusok (API_SPEC.md 4. pont). Feladatállapotokat a frontend nem definiál.
export const TaskType = Object.freeze({ PICKUP: "PICKUP", DELIVERY: "DELIVERY" });

export function isTaskType(value) {
  return value === TaskType.PICKUP || value === TaskType.DELIVERY;
}
