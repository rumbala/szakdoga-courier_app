// A menüből és a gyorshivatkozásokból elérhető képernyők útvonalai.
// A router a létrehozása után érhető el, ezért getter-en keresztül kapjuk meg.
import { profileScreen } from "./profile.js";
import { settingsScreen } from "./settings.js";
import { areaScreen } from "./area.js";
import { financeScreen } from "./finance.js";
import { statisticsScreen } from "./statistics.js";
import { previousTaskScreen, todayScreen, zonesScreen } from "./extras.js";

export function panelRoutes(getRouter) {
  return [
    { path: "/profile", render: () => profileScreen(getRouter()) },
    { path: "/settings", render: () => settingsScreen(getRouter()) },
    { path: "/area", render: () => areaScreen(getRouter()) },
    { path: "/finance", render: () => financeScreen(getRouter()) },
    { path: "/statistics", render: () => statisticsScreen(getRouter()) },
    { path: "/previous", render: () => previousTaskScreen(getRouter()) },
    { path: "/today", render: () => todayScreen(getRouter()) },
    { path: "/zones", map: true, menu: false, render: () => zonesScreen(getRouter()) },
  ];
}
