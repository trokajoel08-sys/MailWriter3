/* Editor dei servizi email: costruttore dei campi del modulo e anteprima del template. */
(function () {
  "use strict";

  const form = document.getElementById("service-form");
  if (!form) return;
  const { request, escapeHtml } = window.MW;

  const types = JSON.parse(form.dataset.fieldTypes);
  let fields = JSON.parse(form.dataset.fields || "[]");
  const box = document.getElementById("fields-box");
  const emptyHint = document.getElementById("fields-empty");
  const varList = document.getElementById("var-list");
  const hidden = document.getElementById("fields_json");

  const optionsToText = (options) => (options || []).map((o) => (o.value === o.label ? o.value : `${o.value} | ${o.label}`)).join("\n");
  const textToOptions = (text) => text.split("\n").map((line) => line.trim()).filter(Boolean).map((line) => {
    const [value, label] = line.split("|").map((part) => part.trim());
    return { value, label: label || value };
  });

  function rowHtml(field, index) {
    const typeOptions = Object.entries(types)
      .map(([key, label]) => `<option value="${key}"${key === field.type ? " selected" : ""}>${escapeHtml(label)}</option>`).join("");
    const others = fields.filter((_, i) => i !== index).map((f) => f.name).filter(Boolean);
    const showOptions = others.map((name) =>
      `<option value="${escapeHtml(name)}"${field.show_if?.field === name ? " selected" : ""}>${escapeHtml(name)}</option>`).join("");
    return `
      <div class="field-row" data-index="${index}">
        <div class="row g-2">
          <div class="col-md-4">
            <label class="form-label small">Etichetta</label>
            <input class="form-control form-control-sm" data-key="label" value="${escapeHtml(field.label)}" required>
          </div>
          <div class="col-md-3">
            <label class="form-label small">Nome variabile</label>
            <input class="form-control form-control-sm font-monospace" data-key="name" value="${escapeHtml(field.name)}" required pattern="[a-z][a-z0-9_-]*">
          </div>
          <div class="col-md-3">
            <label class="form-label small">Tipo</label>
            <select class="form-select form-select-sm" data-key="type">${typeOptions}</select>
          </div>
          <div class="col-md-2">
            <label class="form-label small">Larghezza</label>
            <select class="form-select form-select-sm" data-key="col">
              ${[[12, "Intera"], [8, "2/3"], [6, "Metà"], [4, "1/3"], [3, "1/4"]].map(([v, l]) =>
                `<option value="${v}"${Number(field.col || 6) === v ? " selected" : ""}>${l}</option>`).join("")}
            </select>
          </div>
          <div class="col-md-4">
            <label class="form-label small">Suggerimento nel campo</label>
            <input class="form-control form-control-sm" data-key="placeholder" value="${escapeHtml(field.placeholder || "")}">
          </div>
          <div class="col-md-4">
            <label class="form-label small">Valore predefinito</label>
            <input class="form-control form-control-sm" data-key="default" value="${escapeHtml(field.default || "")}">
          </div>
          <div class="col-md-4">
            <label class="form-label small">Aiuto sotto il campo</label>
            <input class="form-control form-control-sm" data-key="help" value="${escapeHtml(field.help || "")}">
          </div>
          <div class="col-12${field.type === "select" ? "" : " d-none"}" data-only="select">
            <label class="form-label small">Opzioni (una per riga, «valore | etichetta»)</label>
            <textarea class="form-control form-control-sm font-monospace" rows="3" data-key="options">${escapeHtml(optionsToText(field.options))}</textarea>
          </div>
          <div class="col-md-6">
            <label class="form-label small">Mostra solo se</label>
            <div class="input-group input-group-sm">
              <select class="form-select" data-key="show_field"><option value="">sempre</option>${showOptions}</select>
              <span class="input-group-text">=</span>
              <input class="form-control" data-key="show_equals" value="${escapeHtml(field.show_if?.equals || "")}" placeholder="valore">
            </div>
          </div>
          <div class="col-md-6 d-flex align-items-end justify-content-end gap-2">
            <label class="form-check form-check-inline mb-1 me-auto">
              <input class="form-check-input" type="checkbox" data-key="required"${field.required ? " checked" : ""}>
              <span class="form-check-label small">Obbligatorio</span>
            </label>
            <button type="button" class="btn btn-sm btn-icon btn-ghost-secondary" data-move="-1" aria-label="Sposta su"${index === 0 ? " disabled" : ""}><i class="ti ti-arrow-up"></i></button>
            <button type="button" class="btn btn-sm btn-icon btn-ghost-secondary" data-move="1" aria-label="Sposta giù"${index === fields.length - 1 ? " disabled" : ""}><i class="ti ti-arrow-down"></i></button>
            <button type="button" class="btn btn-sm btn-ghost-danger" data-remove>Rimuovi</button>
          </div>
        </div>
      </div>`;
  }

  function render() {
    box.querySelectorAll(".field-row").forEach((el) => el.remove());
    box.insertAdjacentHTML("beforeend", fields.map(rowHtml).join(""));
    emptyHint.classList.toggle("d-none", fields.length > 0);
    sync();
  }

  function readRow(row) {
    const get = (key) => row.querySelector(`[data-key="${key}"]`);
    const field = {
      name: get("name").value.trim(),
      label: get("label").value.trim(),
      type: get("type").value,
      col: Number(get("col").value),
      required: get("required").checked,
    };
    ["placeholder", "default", "help"].forEach((key) => { if (get(key).value.trim()) field[key] = get(key).value.trim(); });
    if (field.type === "select") field.options = textToOptions(get("options").value);
    if (get("show_field").value) field.show_if = { field: get("show_field").value, equals: get("show_equals").value.trim() };
    return field;
  }

  function sync() {
    fields = [...box.querySelectorAll(".field-row")].map(readRow);
    hidden.value = JSON.stringify(fields);
    const names = fields.filter((f) => f.type !== "file" && f.name).map((f) => `<code class="inline-var">{{ ${escapeHtml(f.name.replaceAll("-", "_"))} }}</code>`);
    varList.innerHTML = names.length ? names.join(", ") : "nessun campo";
  }

  box.addEventListener("input", sync);
  box.addEventListener("change", (event) => {
    const row = event.target.closest(".field-row");
    if (event.target.dataset.key === "type" && row) {
      row.querySelector('[data-only="select"]').classList.toggle("d-none", event.target.value !== "select");
    }
    sync();
  });
  box.addEventListener("click", (event) => {
    const row = event.target.closest(".field-row");
    if (!row) return;
    const index = Number(row.dataset.index);
    if (event.target.closest("[data-remove]")) {
      sync();
      fields.splice(index, 1);
      render();
    } else if (event.target.closest("[data-move]")) {
      sync();
      const to = index + Number(event.target.closest("[data-move]").dataset.move);
      [fields[index], fields[to]] = [fields[to], fields[index]];
      render();
    }
  });
  document.getElementById("add-field").addEventListener("click", () => {
    sync();
    fields.push({ name: "", label: "", type: "text", col: 6, required: false });
    render();
    box.querySelector(".field-row:last-child [data-key=label]").focus();
  });

  // Il tipo (servizio o comunicazione dedicata) decide quali impostazioni mostrare
  const kindSelect = form.querySelector("select[name=kind]");
  const kindValue = () => (kindSelect ? kindSelect.value : form.querySelector("input[name=kind]").value);
  const syncKind = () => {
    form.querySelectorAll("[data-kind]").forEach((el) => el.classList.toggle("d-none", el.dataset.kind !== kindValue()));
  };
  kindSelect?.addEventListener("change", syncKind);
  syncKind();

  // Anteprima con valori di esempio
  const frame = document.getElementById("preview-frame");
  const subject = document.getElementById("preview-subject");
  async function preview() {
    sync();
    const { ok, data } = await request("/admin/servizi/anteprima", { method: "POST", body: new FormData(form) });
    if (!ok || data.ok === false) {
      subject.innerHTML = `<span class="text-danger">${(data.errors || [data.message]).map(escapeHtml).join("<br>")}</span>`;
      return;
    }
    subject.innerHTML = `<span class="text-secondary">Oggetto:</span> <span class="text-body">${escapeHtml(data.subject)}</span>`;
    frame.srcdoc = data.html;
    frame.onload = () => { frame.style.height = `${Math.max(420, frame.contentDocument?.documentElement.scrollHeight || 0) + 20}px`; };
  }
  document.getElementById("btn-preview").addEventListener("click", preview);
  form.addEventListener("submit", sync);

  render();
  preview();
})();
