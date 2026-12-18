// Tema applicato prima del rendering, per evitare lampi di colore.
// Il tema scuro è quello predefinito; "light" resta se scelto dall'utente.
(function () {
  var theme = "dark";
  try {
    theme = localStorage.getItem("mw-theme") || "dark";
  } catch (e) { /* localStorage non disponibile */ }
  if (theme === "dark") document.documentElement.setAttribute("data-bs-theme", "dark");
})();
