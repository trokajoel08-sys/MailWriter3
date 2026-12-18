/* Helper comuni: richieste con token CSRF, conferme, piccoli comportamenti di pagina. */
(function () {
  "use strict";

  const csrf = () => document.querySelector('meta[name="csrf-token"]')?.content || "";

  /** fetch che invia sempre CSRF e chiede JSON; restituisce {ok, status, data}. */
  async function request(url, options = {}) {
    const headers = Object.assign(
      { "X-CSRF-Token": csrf(), Accept: "application/json", "X-Requested-With": "fetch" },
      options.headers || {}
    );
    let response;
    try {
      response = await fetch(url, Object.assign({ credentials: "same-origin" }, options, { headers }));
    } catch (err) {
      return { ok: false, status: 0, data: { message: "Connessione al server non riuscita. Riprova." } };
    }
    let data = {};
    try {
      data = await response.json();
    } catch (err) {
      data = { message: `Risposta inattesa dal server (${response.status}).` };
    }
    if (response.status === 401) {
      window.location.href = "/login";
    }
    return { ok: response.ok && data.ok !== false, status: response.status, data };
  }

  function debounce(fn, wait = 250) {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), wait);
    };
  }

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  }

  /** Mostra un avviso in cima al contenuto della pagina. */
  function notify(message, category = "success") {
    const container = document.querySelector(".page-body .container-xl");
    if (!container) return;
    const el = document.createElement("div");
    el.className = `alert alert-${category} alert-dismissible`;
    el.setAttribute("role", "alert");
    el.innerHTML = `<div>${escapeHtml(message)}</div><a class="btn-close" data-bs-dismiss="alert" aria-label="Chiudi"></a>`;
    container.prepend(el);
    el.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  // Tema chiaro/scuro: scelto dal menu utente, ricordato in questo browser
  function applyThemeLabels() {
    const dark = document.documentElement.getAttribute("data-bs-theme") === "dark";
    document.querySelectorAll("[data-theme-label]").forEach((el) => (el.textContent = dark ? "Tema chiaro" : "Tema scuro"));
    document.querySelectorAll("[data-theme-icon]").forEach((el) => {
      el.classList.toggle("ti-moon", !dark);
      el.classList.toggle("ti-sun", dark);
    });
  }
  document.addEventListener("click", (event) => {
    if (!event.target.closest("[data-theme-toggle]")) return;
    const root = document.documentElement;
    const dark = root.getAttribute("data-bs-theme") !== "dark";
    if (dark) root.setAttribute("data-bs-theme", "dark");
    else root.removeAttribute("data-bs-theme");
    try {
      localStorage.setItem("mw-theme", dark ? "dark" : "light");
    } catch (err) {
      /* preferenza non salvabile: vale solo per questa pagina */
    }
    applyThemeLabels();
  });
  applyThemeLabels();

  // Form distruttivi: chiedi conferma con il testo in data-confirm
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (form.dataset.confirm && !window.confirm(form.dataset.confirm)) {
      event.preventDefault();
    }
  });

  // Selezione multipla nelle tabelle: [data-check-all] seleziona i checkbox [data-check-item]
  document.addEventListener("change", (event) => {
    const master = event.target.closest("[data-check-all]");
    if (master) {
      document.querySelectorAll(master.dataset.checkAll).forEach((box) => { box.checked = master.checked; });
    }
    const target = event.target.closest("[data-check-item], [data-check-all]");
    if (target) {
      const counter = document.querySelector("[data-selected-count]");
      if (counter) {
        const n = document.querySelectorAll("[data-check-item]:checked").length;
        counter.textContent = n ? `${n} selezionati` : "";
        document.querySelectorAll("[data-needs-selection]").forEach((el) => { el.disabled = n === 0; });
      }
    }
  });

  // Select che inviano il form al cambio (filtri)
  document.addEventListener("change", (event) => {
    if (event.target.matches("[data-autosubmit]")) event.target.form.requestSubmit();
  });

  // Riempie un form di modifica da un bottone [data-fill='{"campo": "valore"}'] (form in linea, niente modali)
  document.addEventListener("click", (event) => {
    const btn = event.target.closest("[data-fill]");
    if (!btn) return;
    const form = document.querySelector(btn.dataset.fillTarget);
    if (!form) return;
    const values = JSON.parse(btn.dataset.fill);
    Object.entries(values).forEach(([name, value]) => {
      const field = form.elements[name];
      if (field) field.value = value ?? "";
    });
    form.querySelectorAll("[data-fill-label]").forEach((el) => { el.textContent = el.dataset.fillLabel; });
    form.scrollIntoView({ behavior: "smooth", block: "center" });
    form.querySelector("input:not([type=hidden]), textarea, select")?.focus({ preventScroll: true });
  });

  window.MW = { request, debounce, escapeHtml, notify, csrf };
})();
