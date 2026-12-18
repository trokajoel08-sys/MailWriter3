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
  // Preview-only style: lets the mail use the whole frame width. It is
  // removed again by readFrame, so the sent email keeps its own layout.
  const FLUID_ID = "mw-preview-fluid";
  const FLUID_CSS = "table.inner-body, table.footer { width: 100% !important; max-width: none !important; }";

  function writeFrame(frame, html, { editable = false, fluid = false } = {}) {
    if (!frame) return;
    const doc = frame.contentDocument;
    doc.open();
    doc.write(html || "<!doctype html><html><body></body></html>");
    doc.close();
    if (fluid && doc.head) {
      const style = doc.createElement("style");
      style.id = FLUID_ID;
      style.textContent = FLUID_CSS;
      doc.head.appendChild(style);
    }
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
    const root = doc.documentElement.cloneNode(true);
    const fluid = root.querySelector("#" + FLUID_ID);
    if (fluid) fluid.remove();
    return "<!DOCTYPE html>" + root.outerHTML;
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

  window.MW = { api, toast, copy, password, uid, clone, writeFrame, readFrame };
  document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    initConfirms();
  });
})();
