// Klasszikus (nem modul) szkript: a <head>-ben fut, a renderelés előtt beállítja a témát.
// A "settings" kulcs formátuma megegyezik a settingsStore.js-ével.
(function () {
  try {
    var raw = localStorage.getItem("courier.settings");
    var theme = raw ? JSON.parse(raw).theme : null;
    if (theme === "light" || theme === "dark") {
      document.documentElement.setAttribute("data-theme", theme);
    }
  } catch (e) {
    /* a tárolás nem elérhető: marad a rendszer szerinti téma */
  }
})();
