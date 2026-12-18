/* Pagina "Scrivi email": campi dinamici per servizio, ricerca clienti, anteprima modificabile, invio. */
(function () {
  "use strict";

  const root = document.getElementById("compose");
  if (!root) return;

  const { request, debounce, escapeHtml, notify } = window.MW;
  const services = JSON.parse(root.dataset.services);
  const noteField = JSON.parse(root.dataset.noteField);
  const smtpReady = root.dataset.smtp === "true";
  const byId = Object.fromEntries(services.map((s) => [s.id, s]));

  const form = document.getElementById("compose-form");
  const formsBox = document.getElementById("service-forms");
  const detailsEmpty = document.getElementById("details-empty");
  const cardTpl = document.getElementById("tpl-service-card");
  const previewEmpty = document.getElementById("preview-empty");
  const previewReady = document.getElementById("preview-ready");
  const previewMeta = document.getElementById("preview-meta");
  const previewHint = document.getElementById("preview-hint");
  const frame = document.getElementById("preview-frame");
  const previewLoading = document.getElementById("preview-loading");
  const subject = document.getElementById("subject");
  const btnPreview = document.getElementById("btn-preview");
  const btnSend = document.getElementById("btn-send");

  // Commerciale in CC: a ogni cambio di servizi l'interruttore torna alla regola; poi l'utente può cambiarlo
  const commerciale = document.getElementById("include-commerciale");
  const commercialeHint = document.getElementById("commerciale-hint");

  function syncCommerciale() {
    if (!commerciale) return;
    const excluding = selectedServices().filter((s) => s.remove_commerciale_cc).map((s) => s.name);
    commerciale.checked = excluding.length === 0;
    commercialeHint.textContent = excluding.length
      ? `${excluding.join(", ")}: di norma senza il commerciale in copia.`
      : "";
  }

  // Valori inseriti, conservati quando si cambia operazione o si deseleziona un servizio per sbaglio
  const memory = {};
  let previewFresh = false;

  const mode = () => form.querySelector('input[name="mode"]:checked').value;
  const action = () => (mode() === "exclusive" ? "attivazione" : form.querySelector('input[name="action"]:checked').value);

  function selectedServices() {
    if (mode() === "exclusive") {
      const picked = form.querySelector('input[name="exclusive"]:checked');
      return picked ? [byId[picked.value]].filter(Boolean) : [];
    }
    return [...form.querySelectorAll('input[name="service"]:checked')].map((box) => byId[box.value]).filter(Boolean);
  }

  function fieldsFor(service) {
    return service.kind === "standard" && action() !== "attivazione" ? [noteField] : service.fields;
  }

  // ------------------------------------------------------------------ campi
  function inputFor(service, field) {
    const id = `f-${service.id}-${field.name}`;
    const saved = memory[service.id]?.[field.name];
    const value = saved ?? field.default ?? "";
    const attrs = `id="${id}" data-service="${service.id}" data-field="${field.name}"` +
      (field.required ? " required" : "") +
      (field.placeholder ? ` placeholder="${escapeHtml(field.placeholder)}"` : "");
    switch (field.type) {
      case "textarea":
        return `<textarea class="form-control" rows="3" ${attrs}>${escapeHtml(value)}</textarea>`;
      case "select": {
        const opts = field.options.map((o) =>
          `<option value="${escapeHtml(o.value)}"${o.value === value ? " selected" : ""}>${escapeHtml(o.label)}</option>`).join("");
        return `<select class="form-select" ${attrs}><option value="">Scegli…</option>${opts}</select>`;
      }
      case "file":
        return `<input class="form-control" type="file" name="allegati" multiple id="${id}" data-file-field>`;
      case "number":
        return `<input class="form-control" type="number" ${field.min != null ? `min="${field.min}"` : ""} value="${escapeHtml(value)}" ${attrs}>`;
      default:
        return `<input class="form-control" type="${field.type === "email" ? "email" : field.type === "date" ? "date" : "text"}" value="${escapeHtml(value)}" ${attrs}>`;
    }
  }

  function renderForms() {
    // salva i valori correnti prima di ridisegnare
    formsBox.querySelectorAll("[data-field]").forEach((el) => {
      (memory[el.dataset.service] ||= {})[el.dataset.field] = el.value;
    });
    const files = formsBox.querySelector("[data-file-field]");
    formsBox.querySelectorAll(".service-form").forEach((el) => el.remove());

    const selected = selectedServices();
    detailsEmpty.classList.toggle("d-none", selected.length > 0);
    selected.forEach((service) => {
      const card = cardTpl.content.firstElementChild.cloneNode(true);
      card.dataset.serviceId = service.id;
      card.querySelector(".service-form-title").textContent = service.name;
      const row = card.querySelector(".service-fields");
      row.innerHTML = fieldsFor(service).map((field) => `
        <div class="col-md-${field.col || 6}" data-wrap="${field.name}"
             ${field.show_if ? `data-show-field="${field.show_if.field}" data-show-equals="${escapeHtml(field.show_if.equals)}"` : ""}>
          <label class="form-label${field.required ? " required" : ""}" for="f-${service.id}-${field.name}">${escapeHtml(field.label)}</label>
          ${inputFor(service, field)}
          ${field.help ? `<small class="form-hint">${escapeHtml(field.help)}</small>` : ""}
          <div class="invalid-feedback" data-error-for="${service.id}.${field.name}"></div>
        </div>`).join("");
      formsBox.appendChild(card);
      // mantiene i file già scelti se il campo esiste ancora
      const newFiles = card.querySelector("[data-file-field]");
      if (files && newFiles && files.files.length) newFiles.replaceWith(files);
      applyShowIf(card);
    });
    syncCommerciale();
    markStale();
  }

  function applyShowIf(card) {
    card.querySelectorAll("[data-show-field]").forEach((wrap) => {
      const source = card.querySelector(`[data-field="${wrap.dataset.showField}"]`);
      const visible = source && source.value === wrap.dataset.showEquals;
      wrap.classList.toggle("d-none", !visible);
    });
  }

  function collect() {
    const payload = {};
    formsBox.querySelectorAll(".service-form").forEach((card) => {
      const values = {};
      card.querySelectorAll("[data-field]").forEach((el) => {
        if (!el.closest(".d-none")) values[el.dataset.field] = el.value;
      });
      payload[card.dataset.serviceId] = values;
    });
    const data = new FormData();
    ["sender", "recipient", "cc"].forEach((name) => data.append(name, form.elements[name].value.trim()));
    if (commerciale) data.append("include_commerciale", commerciale.checked ? "1" : "0");
    data.append("action", action());
    data.append("services", JSON.stringify(payload));
    formsBox.querySelectorAll("[data-file-field]").forEach((input) => {
      [...input.files].forEach((file) => data.append("allegati", file));
    });
    return data;
  }

  // ------------------------------------------------------------------ errori
  function clearErrors() {
    form.querySelectorAll(".is-invalid").forEach((el) => el.classList.remove("is-invalid"));
    form.querySelectorAll("[data-error-for]").forEach((el) => { el.textContent = ""; });
  }

  function showErrors(errors) {
    let first = null;
    Object.entries(errors || {}).forEach(([group, fields]) => {
      Object.entries(fields).forEach(([name, message]) => {
        const box = form.querySelector(`[data-error-for="${group}.${name}"]`);
        if (!box) return;
        box.textContent = message;
        const input = box.parentElement.querySelector("input, select, textarea");
        input?.classList.add("is-invalid");
        first ||= input;
      });
    });
    first?.focus();
  }

  // ------------------------------------------------------------------ anteprima
  function markStale() {
    if (!previewFresh) return;
    previewFresh = false;
    previewHint.textContent = "Il modulo è cambiato: rigenera l'anteprima prima di inviare.";
    btnSend.disabled = true;
  }

  function showPreview(result) {
    previewEmpty.classList.add("d-none");
    previewReady.classList.remove("d-none");
    subject.value = result.subject;
    const files = result.attachments ? ` · ${result.attachments} allegati via Nextcloud` : "";
    previewMeta.textContent = `CC: ${result.cc || "nessuno"}${files}`;
    frame.srcdoc = result.html;
    frame.onload = () => {
      const doc = frame.contentDocument;
      doc.designMode = "on";
      frame.style.height = `${Math.max(480, doc.documentElement.scrollHeight + 20)}px`;
    };
    previewFresh = true;
    previewHint.textContent = "";
    btnSend.disabled = !smtpReady;
    if (window.innerWidth < 1280) previewReady.scrollIntoView({ behavior: "smooth" });
  }

  async function generatePreview(event) {
    event.preventDefault();
    clearErrors();
    btnPreview.classList.add("btn-loading");
    previewLoading.hidden = false;
    const { ok, data } = await request("/compose/preview", { method: "POST", body: collect() });
    previewLoading.hidden = true;
    btnPreview.classList.remove("btn-loading");
    if (!ok) {
      showErrors(data.errors);
      notify(data.message || "Anteprima non generata.", "danger");
      return;
    }
    showPreview(data);
  }

  async function send() {
    if (!previewFresh) return;
    const recipient = form.elements.recipient.value.trim();
    if (!window.confirm(`Inviare l'email a ${recipient}?`)) return;
    const body = collect();
    const doc = frame.contentDocument;
    body.append("subject", subject.value);
    body.append("html", "<!DOCTYPE html>\n" + doc.documentElement.outerHTML);
    btnSend.classList.add("btn-loading");
    btnSend.disabled = true;
    const { ok, data } = await request("/compose/send", { method: "POST", body });
    btnSend.classList.remove("btn-loading");
    if (!ok) {
      btnSend.disabled = false;
      showErrors(data.errors);
      notify(data.message || "Invio non riuscito.", "danger");
      return;
    }
    notify(data.message || "Email inviata.");
    previewFresh = false;
    previewHint.textContent = "Email inviata. Per un nuovo invio modifica il modulo e rigenera l'anteprima.";
  }

  // ------------------------------------------------------------------ ricerca clienti e destinatari
  const customerInput = document.getElementById("customer-search");
  if (customerInput) {
    const results = document.getElementById("customer-results");
    const picked = document.getElementById("customer-picked");
    const emails = document.getElementById("customer-emails");

    const search = debounce(async () => {
      const q = customerInput.value.trim();
      if (q.length < 3) { results.classList.remove("show"); return; }
      const { ok, data } = await request(`/api/clienti-gestionale?q=${encodeURIComponent(q)}`);
      if (!ok) {
        results.innerHTML = `<span class="dropdown-item-text text-danger">${escapeHtml(data.message)}</span>`;
      } else if (!data.results.length) {
        results.innerHTML = `<span class="dropdown-item-text text-secondary">Nessun cliente trovato per «${escapeHtml(q)}».</span>`;
      } else {
        results.innerHTML = data.results.map((c) => `
          <button type="button" class="dropdown-item d-block" data-id="${escapeHtml(c.id)}" data-name="${escapeHtml(c.name)}">
            <span class="fw-medium">${escapeHtml(c.name)}</span>
            <span class="d-block small text-secondary">${escapeHtml([c.code, c.vat, c.address].filter(Boolean).join(" · "))}</span>
          </button>`).join("");
      }
      results.classList.add("show");
    }, 350);

    customerInput.addEventListener("input", search);
    document.addEventListener("click", (e) => { if (!results.contains(e.target) && e.target !== customerInput) results.classList.remove("show"); });

    results.addEventListener("click", async (event) => {
      const item = event.target.closest("[data-id]");
      if (!item) return;
      results.classList.remove("show");
      customerInput.value = item.dataset.name;
      picked.textContent = "Carico gli indirizzi del cliente…";
      emails.innerHTML = "";
      const { ok, data } = await request(`/api/clienti-gestionale/${encodeURIComponent(item.dataset.id)}/email`);
      if (!ok) { picked.textContent = data.message; return; }
      if (!data.emails.length) { picked.textContent = "Il cliente non ha indirizzi email nel gestionale."; return; }
      picked.textContent = data.emails.length > 1 ? "Scegli l'indirizzo del destinatario:" : "";
      if (data.emails.length === 1) form.elements.recipient.value = data.emails[0];
      emails.innerHTML = data.emails.map((mail) =>
        `<button type="button" class="btn btn-sm btn-outline-secondary" data-email="${escapeHtml(mail)}">${escapeHtml(mail)}</button>`).join("");
    });

    emails.addEventListener("click", (event) => {
      const btn = event.target.closest("[data-email]");
      if (!btn) return;
      form.elements.recipient.value = btn.dataset.email;
      emails.querySelectorAll(".btn").forEach((b) => b.classList.toggle("btn-primary", b === btn));
      markStale();
    });
  }

  const datalist = document.getElementById("recipient-suggestions");
  form.elements.recipient.addEventListener("input", debounce(async () => {
    const q = form.elements.recipient.value.trim();
    if (q.length < 2) return;
    const { ok, data } = await request(`/api/destinatari?q=${encodeURIComponent(q)}`);
    if (ok) datalist.innerHTML = data.results.map((mail) => `<option value="${escapeHtml(mail)}">`).join("");
  }, 250));

  // ------------------------------------------------------------------ eventi
  form.addEventListener("change", (event) => {
    const t = event.target;
    if (t.name === "mode") {
      document.getElementById("pane-standard").classList.toggle("d-none", mode() !== "standard");
      document.getElementById("pane-exclusive").classList.toggle("d-none", mode() !== "exclusive");
      renderForms();
    } else if (t.name === "service" || t.name === "action" || t.name === "exclusive") {
      renderForms();
    } else {
      if (t.dataset.field) applyShowIf(t.closest(".service-form"));
      markStale();
    }
  });
  form.addEventListener("input", markStale);
  form.addEventListener("submit", generatePreview);
  btnSend.addEventListener("click", send);
  document.getElementById("reset-form").addEventListener("click", () => {
    if (!window.confirm("Svuotare il modulo e l'anteprima?")) return;
    window.location.reload();
  });
})();
