// Tema chiaro o scuro applicato prima del rendering, per evitare lampi di colore
(function () {
  try {
    if (localStorage.getItem("mw-theme") === "dark") document.documentElement.setAttribute("data-bs-theme", "dark");
  } catch (e) { /* localStorage non disponibile */ }
})();
