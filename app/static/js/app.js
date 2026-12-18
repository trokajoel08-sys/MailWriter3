// Funzioni condivise dalle pagine: richieste con CSRF, avvisi, copia, password, tema.
(function () {
  "use strict";

  const csrf = () => document.querySelector('meta[name="csrf-token"]')?.content || "";

  async function api(url, { method = "GET", json, form } = {}) {
    const headers = { "X-CSRF-Token": csrf(), Accept: "application/json" };
    let body;
    if (json !== undefined) {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(json);
    } else if (form) {
      body = form;
    }
    let response;
    try {
      response = await fetch(url, { method, headers, body, credentials: "same-origin" });
    } catch (err) {
      return { ok: false, status: 0, message: "Connessione non riuscita. Controlla la rete e riprova." };
    }
    let data = {};
    try {
      data = await response.json();
    } catch (err) {
      data = {};
    }
    if (response.status === 401) {
      window.location.href = "/login?next=" + encodeURIComponent(location.pathname);
    }
    if (!response.ok && data.ok === undefined) data.ok = false;
    if (!data.message && !response.ok) data.message = "Richiesta non riuscita (" + response.status + ").";
    return { status: response.status, ...data, ok: response.ok && data.ok !== false };
  }

  function toast(message, kind = "success") {
    const box = document.getElementById("app-toasts");
    if (!box || !message) return;
    const el = document.createElement("div");
    el.className = "app-toast app-toast-" + kind;
    el.setAttribute("role", kind === "danger" ? "alert" : "status");
    const icon = document.createElement("i");
    icon.className = "ti " + (kind === "danger" ? "ti-alert-triangle" : kind === "warning" ? "ti-info-circle" : "ti-check");
    const text = document.createElement("span");
    text.textContent = message;
    el.append(icon, text);
    box.append(el);
    setTimeout(() => el.classList.add("is-leaving"), kind === "danger" ? 6000 : 3500);
    setTimeout(() => el.remove(), kind === "danger" ? 6400 : 3900);
  }

  async function copy(text) {
    try {
      await navigator.clipboard.writeText(text);
      toast("Copiato negli appunti");
    } catch (err) {
      toast("Copia non riuscita: seleziona il testo e usa Ctrl+C", "warning");
    }
  }

  // Password leggibile al telefono: niente caratteri ambigui (0/O, 1/l/I)
  function password(length = 14) {
    const sets = ["ABCDEFGHJKLMNPQRSTUVWXYZ", "abcdefghijkmnopqrstuvwxyz", "23456789", "!@#$%*?-_"];
    const all = sets.join("");
    const pick = (chars) => {
      const buf = new Uint32Array(1);
      crypto.getRandomValues(buf);
      return chars[buf[0] % chars.length];
    };
    const out = sets.map(pick);
    while (out.length < length) out.push(pick(all));
    for (let i = out.length - 1; i > 0; i--) {
      const buf = new Uint32Array(1);
      crypto.getRandomValues(buf);
      const j = buf[0] % (i + 1);
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out.join("");
  }

  function uid(prefix) {
    const chars = "abcdefghijkmnpqrstuvwxyz23456789";
    const buf = new Uint32Array(4);
    crypto.getRandomValues(buf);
    return prefix + Array.from(buf, (n) => chars[n % chars.length]).join("");
  }

  function clone(value) {
    return JSON.parse(JSON.stringify(value));
  }

  // Scrive l'HTML dell'email in un iframe e lo adatta all'altezza del contenuto
  function writeFrame(frame, html, { editable = false } = {}) {
    if (!frame) return;
    const doc = frame.contentDocument;
    doc.open();
    doc.write(html || "<!doctype html><html><body></body></html>");
    doc.close();
    doc.designMode = editable ? "on" : "off";
    const fit = () => {
      const height = Math.max(doc.documentElement.scrollHeight, doc.body ? doc.body.scrollHeight : 0);
      frame.style.height = height + 8 + "px";
    };
    fit();
    doc.querySelectorAll("img").forEach((img) => img.addEventListener("load", fit));
    if (editable) doc.addEventListener("input", fit);
    setTimeout(fit, 150);
  }

  function readFrame(frame) {
    const doc = frame?.contentDocument;
    if (!doc) return "";
    return "<!DOCTYPE html>" + doc.documentElement.outerHTML;
  }

  function initTheme() {
    const root = document.documentElement;
    const sync = () => {
      const dark = root.getAttribute("data-bs-theme") === "dark";
      document.querySelectorAll("[data-theme-icon]").forEach((i) => {
        i.className = "ti " + (dark ? "ti-sun" : "ti-moon");
      });
    };
    document.querySelectorAll("[data-theme-toggle]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const dark = root.getAttribute("data-bs-theme") !== "dark";
        if (dark) root.setAttribute("data-bs-theme", "dark");
        else root.removeAttribute("data-bs-theme");
        try {
          localStorage.setItem("mw-theme", dark ? "dark" : "light");
        } catch (err) { /* preferenza non salvata */ }
        sync();
      })
    );
    sync();
  }

  // Conferma prima di inviare i form con data-confirm (eliminazioni)
  function initConfirms() {
    document.addEventListener("submit", (event) => {
      const message = event.target.getAttribute?.("data-confirm");
      if (message && !window.confirm(message)) event.preventDefault();
    });
  }


  // ------------------------------------------------------------ tendine
  // Ogni <select class="form-select"> diventa un pulsante con un menu nello
  // stile dei menu dell'header. Il select nativo resta nel DOM (nascosto):
  // conserva valore, name e x-model; il pulsante si limita a mostrarlo.
  const SELECT_QUERY = "select.form-select:not([multiple]):not([data-native])";
  const selects = new WeakMap();
  const pending = new Set();
  let menu = null;
  let current = null;

  function queueSync(select) {
    if (!select || !selects.has(select)) return;
    if (!pending.size) queueMicrotask(flushSync);
    pending.add(select);
  }

  function flushSync() {
    pending.forEach(syncSelect);
    pending.clear();
  }

  function hookSetter(proto, prop, toSelect) {
    const desc = Object.getOwnPropertyDescriptor(proto, prop);
    if (!desc || !desc.set) return;
    Object.defineProperty(proto, prop, {
      ...desc,
      set(value) {
        desc.set.call(this, value);
        queueSync(toSelect(this));
      },
    });
  }

  function syncSelect(select) {
    const state = selects.get(select);
    if (!state) return;
    const option = select.options[select.selectedIndex];
    state.text.textContent = option ? option.textContent.trim() : "";
    state.button.className = select.className.replace("mw-select-native", "").trim() + " mw-select";
    state.button.classList.toggle("is-empty", !select.value);
    state.button.disabled = select.disabled;
  }

  function enhanceSelect(select) {
    if (selects.has(select) || !select.isConnected) return;
    const button = document.createElement("button");
    button.type = "button";
    button.setAttribute("aria-haspopup", "listbox");
    button.setAttribute("aria-expanded", "false");
    const label = select.getAttribute("aria-label");
    if (label) button.setAttribute("aria-label", label);
    const text = document.createElement("span");
    text.className = "mw-select-text";
    button.appendChild(text);
    select.after(button);
    select.classList.add("mw-select-native");
    select.tabIndex = -1;
    select.setAttribute("aria-hidden", "true");
    selects.set(select, { button, text });
    button.addEventListener("click", () => (current && current.select === select ? closeSelect(true) : openSelect(select)));
    button.addEventListener("keydown", (e) => {
      if (["ArrowDown", "ArrowUp", "Enter", " "].includes(e.key)) {
        e.preventDefault();
        openSelect(select);
      }
    });
    select.addEventListener("focus", () => button.focus());
    syncSelect(select);
  }

  function ensureMenu() {
    if (menu) return menu;
    menu = document.createElement("div");
    menu.className = "dropdown-menu mw-select-menu";
    menu.setAttribute("role", "listbox");
    // Bootstrap gestisce le frecce in ogni .dropdown-menu e aprirebbe il primo
    // menu dell'header: la tastiera di questo menu si ferma qui, in capture.
    window.addEventListener("keydown", (e) => {
      if (!current || !menu.contains(e.target)) return;
      if (e.key !== "Tab") e.stopPropagation();
      const items = Array.from(menu.querySelectorAll(".dropdown-item:not([disabled])"));
      const at = items.indexOf(document.activeElement);
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        const next = e.key === "ArrowDown" ? Math.min(at + 1, items.length - 1) : Math.max(at - 1, 0);
        if (items[next]) items[next].focus();
      } else if (e.key === "Home" || e.key === "End") {
        e.preventDefault();
        const item = e.key === "Home" ? items[0] : items[items.length - 1];
        if (item) item.focus();
      } else if (e.key === "Escape") {
        e.preventDefault();
        closeSelect(true);
      } else if (e.key === "Tab") {
        closeSelect(false);
      }
    }, true);
    document.body.appendChild(menu);
    return menu;
  }

  function placeMenu(button) {
    const rect = button.getBoundingClientRect();
    menu.style.minWidth = rect.width + "px";
    menu.style.left = Math.max(8, Math.min(rect.left, window.innerWidth - menu.offsetWidth - 8)) + "px";
    const below = window.innerHeight - rect.bottom;
    const above = rect.top;
    const height = menu.offsetHeight;
    const top = height + 12 > below && above > below ? rect.top - height - 4 : rect.bottom + 4;
    menu.style.top = Math.max(8, top) + "px";
  }

  function openSelect(select) {
    const state = selects.get(select);
    if (!state || select.disabled) return;
    closeSelect(false);
    ensureMenu();
    menu.textContent = "";
    // Dentro un <dialog> modale il menu deve stare nel top layer insieme a lui
    const host = select.closest("dialog[open]") || document.body;
    if (menu.parentNode !== host) host.appendChild(menu);
    let selectedItem = null;
    Array.from(select.options).forEach((option, index) => {
      if (option.hidden) return;
      const item = document.createElement("button");
      item.type = "button";
      item.className = "dropdown-item";
      item.setAttribute("role", "option");
      item.textContent = option.textContent.trim();
      item.disabled = option.disabled;
      const chosen = index === select.selectedIndex;
      item.setAttribute("aria-selected", chosen ? "true" : "false");
      if (chosen) {
        item.classList.add("active");
        selectedItem = item;
      }
      if (!option.value) item.classList.add("is-empty");
      item.addEventListener("click", () => {
        if (select.selectedIndex !== index) {
          select.selectedIndex = index;
          select.dispatchEvent(new Event("input", { bubbles: true }));
          select.dispatchEvent(new Event("change", { bubbles: true }));
        }
        closeSelect(true);
      });
      menu.appendChild(item);
    });
    current = { select, button: state.button };
    state.button.setAttribute("aria-expanded", "true");
    menu.classList.add("show");
    placeMenu(state.button);
    const focus = selectedItem || menu.querySelector(".dropdown-item:not([disabled])");
    if (focus) {
      focus.focus({ preventScroll: true });
      focus.scrollIntoView({ block: "nearest" });
    }
  }

  function closeSelect(refocus) {
    if (!current) return;
    const { button } = current;
    current = null;
    menu.classList.remove("show");
    button.setAttribute("aria-expanded", "false");
    if (refocus) button.focus();
  }

  function initSelects() {
    hookSetter(HTMLSelectElement.prototype, "value", (el) => el);
    hookSetter(HTMLSelectElement.prototype, "selectedIndex", (el) => el);
    hookSetter(HTMLOptionElement.prototype, "selected", (el) => el.closest("select"));
    document.querySelectorAll(SELECT_QUERY).forEach(enhanceSelect);
    new MutationObserver((records) => {
      records.forEach((record) => {
        const target = record.target;
        if (target.nodeType === 1) {
          if (target.tagName === "SELECT") queueSync(target);
          else if (target.closest) queueSync(target.closest("select"));
        }
        record.addedNodes.forEach((node) => {
          if (node.nodeType !== 1) return;
          if (node.matches(SELECT_QUERY)) enhanceSelect(node);
          else node.querySelectorAll(SELECT_QUERY).forEach(enhanceSelect);
        });
        record.removedNodes.forEach((node) => {
          if (node.nodeType !== 1) return;
          const list = node.tagName === "SELECT" ? [node] : node.querySelectorAll("select");
          list.forEach((select) => {
            const state = selects.get(select);
            if (state && state.button.isConnected && !select.isConnected) state.button.remove();
          });
        });
      });
    }).observe(document.body, {
      subtree: true,
      childList: true,
      characterData: true,
      attributes: true,
      attributeFilter: ["class", "disabled", "selected"],
    });
    document.addEventListener("mousedown", (e) => {
      if (current && !menu.contains(e.target) && !current.button.contains(e.target)) closeSelect(false);
    });
    document.addEventListener("scroll", (e) => {
      if (current && !menu.contains(e.target)) closeSelect(false);
    }, true);
    window.addEventListener("resize", () => closeSelect(false));
  }

  window.MW = { api, toast, copy, password, uid, clone, writeFrame, readFrame };
  document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    initConfirms();
    initSelects();
  });
})();
