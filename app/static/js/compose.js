// Scrivi email: destinatari, scelta servizi, campi, anteprima modificabile e invio.
document.addEventListener("alpine:init", () => {
  const config = JSON.parse(document.getElementById("compose-config").textContent);
  const byId = Object.fromEntries(config.services.map((s) => [s.id, s]));
  const WIDTH_COLS = { quarter: 3, third: 4, half: 6, full: 12, auto: 4 };
  const files = new Map(); // File scelti per servizio: fuori dallo stato reattivo

  const emailDomain = (email) => {
    const at = (email || "").lastIndexOf("@");
    return at > 0 ? email.slice(at + 1).trim().toLowerCase() : "";
  };

  Alpine.data("compose", () => ({
    config,
    mode: "standard",
    action: "attivazione",
    filter: "",
    selected: [],
    values: {},
    touched: {},
    revealed: {},
    errors: {},
    mailErrors: {},
    globalError: "",
    customer: "",
    customers: [],
    customerIndex: -1,
    customerOpen: false,
    customerLoading: false,
    customerError: "",
    customerEmails: [],
    to: "",
    toSuggestions: [],
    toOpen: false,
    sender: config.sender,
    cc: "",
    commercialeManual: null,
    domain: "",
    subject: "",
    html: "",
    previewCc: [],
    busy: false,
    sending: false,
    fileCount: 0,
    _timer: null,
    _toTimer: null,

    // ------------------------------------------------------------ servizi
    service(id) {
      return byId[id] || { name: "", fields: [] };
    },
    visibleServices() {
      const term = this.filter.trim().toLowerCase();
      return config.services.filter(
        (s) => s.kind === this.mode && (!term || s.name.toLowerCase().includes(term))
      );
    },
    isSelected(id) {
      return this.selected.includes(id);
    },
    countLabel() {
      const total = config.services.filter((s) => s.kind === this.mode).length;
      if (this.mode === "exclusive") return this.selected.length ? "1 scelta" : total + " disponibili";
      return this.selected.length + " di " + total + " selezionati";
    },
    setMode(mode) {
      if (mode === this.mode) return;
      if (this.selected.length && !this.confirmDrop()) return;
      this.mode = mode;
      this.action = "attivazione";
      this.filter = "";
      this.clearSelection();
    },
    setAction(action) {
      if (action === this.action) return;
      this.action = action;
      this.selected.forEach((sid) => this.initValues(sid, true));
      this.errors = {};
    },
    confirmDrop() {
      return window.confirm("Cambiando tipo di email i campi compilati vengono svuotati. Continuare?");
    },
    clearSelection() {
      this.selected = [];
      this.values = {};
      this.touched = {};
      this.errors = {};
      files.clear();
      this.fileCount = 0;
    },
    toggleService(id) {
      if (this.isSelected(id)) return this.removeService(id);
      if (this.mode === "exclusive") {
        this.selected.forEach((sid) => this.removeService(sid));
        this.selected = [id];
      } else {
        const order = config.services.map((s) => s.id);
        this.selected = [...this.selected, id].sort((a, b) => order.indexOf(a) - order.indexOf(b));
      }
      this.initValues(id, false);
      this.$nextTick(() => {
        const card = document.getElementById("card-" + id);
        if (card) card.scrollIntoView({ behavior: "smooth", block: "nearest" });
      });
    },
    removeService(id) {
      this.selected = this.selected.filter((s) => s !== id);
      delete this.values[id];
      delete this.errors[id];
      files.delete(id);
      this.fileCount = this.countFiles();
    },
    fieldsOf(sid) {
      if (this.service(sid).kind === "standard" && this.action !== "attivazione") return [config.note_field];
      return this.service(sid).fields;
    },
    initValues(sid, reset) {
      if (this.values[sid] && !reset) return;
      const values = {};
      this.fieldsOf(sid).forEach((f) => {
        values[f.id] = f.default || "";
        if (this.isDomainField(f) && this.domain) values[f.id] = this.domain;
      });
      this.values[sid] = values;
      this.touched[sid] = {};
    },
    spanClass(sid) {
      const cols = this.fieldsOf(sid)
        .filter((f) => f.type !== "file")
        .reduce((sum, f) => sum + (WIDTH_COLS[f.width] || 4), 0);
      if (this.fieldsOf(sid).some((f) => f.type === "textarea" || f.type === "file") || cols > 12) return "span-12";
      return cols <= 4 ? "span-4" : "span-6";
    },
    fieldVisible(sid, field) {
      const cond = field.show_if;
      if (!cond) return true;
      const ref = cond.field;
      let current;
      if (ref.indexOf("sys.") === 0) current = ref === "sys.dominio" ? this.domain : ref === "sys.cliente" ? this.customer : "";
      else current = (this.values[sid] || {})[ref] || "";
      current = String(current).trim();
      const target = String(cond.value || "").trim();
      switch (cond.op) {
        case "not_equals": return current !== target;
        case "filled": return current !== "";
        case "empty": return current === "";
        case "ends_with": return current.toLowerCase().endsWith(target.toLowerCase());
        case "not_ends_with": return !current.toLowerCase().endsWith(target.toLowerCase());
        default: return current === target;
      }
    },
    inputId(sid, field) {
      return "f-" + sid + "-" + field.id;
    },
    inputType(field) {
      return { number: "number", email: "email", date: "date" }[field.type] || "text";
    },
    isPlainInput(field) {
      return ["text", "number", "email", "date"].includes(field.type);
    },
    touch(sid, field) {
      if (!this.touched[sid]) this.touched[sid] = {};
      this.touched[sid][field.id] = true;
      if (this.errors[sid]) delete this.errors[sid][field.id];
    },
    reveal(sid, field) {
      const key = this.inputId(sid, field);
      this.revealed[key] = !this.revealed[key];
    },
    generate(sid, field) {
      this.values[sid][field.id] = window.MW.password(14);
      this.revealed[this.inputId(sid, field)] = true;
      this.touch(sid, field);
    },
    copyValue(sid, field) {
      const value = (this.values[sid] || {})[field.id] || "";
      if (value) window.MW.copy(value);
    },
    setFiles(sid, event) {
      files.set(sid, Array.from(event.target.files || []));
      this.fileCount = this.countFiles();
    },
    countFiles() {
      let n = 0;
      files.forEach((list) => (n += list.length));
      return n;
    },
    fileTotal() {
      return this.fileCount;
    },
    filesLabel(sid) {
      const list = files.get(sid) || [];
      this.fileCount; // dipendenza reattiva
      if (!list.length) return "Caricati su Nextcloud all'invio, massimo " + config.max_mb + " MB per file";
      return list.map((f) => f.name).join(", ");
    },
    attachmentsLabel() {
      const names = [];
      files.forEach((list) => list.forEach((f) => names.push(f.name)));
      return names.join(", ");
    },

    // ------------------------------------------------------------ dominio principale
    isDomainField(field) {
      return field.type === "text" && (field.id === "dominio" || /^dominio\b/i.test(field.label));
    },
    syncDomain() {
      this.selected.forEach((sid) => {
        this.fieldsOf(sid).forEach((f) => {
          if (this.isDomainField(f) && !(this.touched[sid] || {})[f.id]) this.values[sid][f.id] = this.domain.trim();
        });
      });
    },
    domainHint() {
      let synced = 0;
      this.selected.forEach((sid) =>
        this.fieldsOf(sid).forEach((f) => {
          if (this.isDomainField(f) && !(this.touched[sid] || {})[f.id]) synced++;
        })
      );
      if (!synced) return "Compila in automatico i campi Dominio";
      return synced === 1 ? "Aggiorna 1 campo Dominio" : "Aggiorna " + synced + " campi Dominio";
    },

    // ------------------------------------------------------------ clienti e destinatari
    searchCustomers() {
      this.customerError = "";
      clearTimeout(this._timer);
      if (!config.customers_enabled || this.customer.trim().length < 3) {
        this.customers = [];
        this.customerOpen = false;
        return;
      }
      this._timer = setTimeout(async () => {
        this.customerLoading = true;
        const res = await window.MW.api("/api/clienti?q=" + encodeURIComponent(this.customer.trim()));
        this.customerLoading = false;
        if (!res.ok) {
          this.customerError = res.message;
          return;
        }
        this.customers = res.results || [];
        this.customerIndex = this.customers.length ? 0 : -1;
        this.customerOpen = this.customers.length > 0;
      }, 250);
    },
    customerMeta(c) {
      return [c.code, c.vat ? "P.IVA " + c.vat : "", c.address].filter(Boolean).join(" · ");
    },
    moveCustomer(step) {
      if (!this.customers.length) return;
      this.customerOpen = true;
      this.customerIndex = (this.customerIndex + step + this.customers.length) % this.customers.length;
    },
    pickActiveCustomer() {
      const c = this.customers[this.customerIndex];
      if (c) this.pickCustomer(c);
    },
    async pickCustomer(c) {
      this.customer = c.name;
      this.customerOpen = false;
      const res = await window.MW.api("/api/clienti/" + encodeURIComponent(c.id) + "/email");
      if (!res.ok) {
        this.customerError = res.message;
        return;
      }
      this.customerEmails = res.emails || [];
      if (this.customerEmails.length) {
        if (!this.to) this.to = this.customerEmails[0];
        if (!this.domain) {
          this.domain = emailDomain(this.customerEmails[0]);
          this.syncDomain();
        }
        this.toSuggestions = this.customerEmails;
      }
    },
    openTo() {
      this.toSuggestions = this.to ? this.toSuggestions : this.customerEmails;
      this.toOpen = this.toSuggestions.length > 0;
    },
    suggestRecipients() {
      delete this.mailErrors.to;
      clearTimeout(this._toTimer);
      const term = this.to.trim().toLowerCase();
      const fromCustomer = this.customerEmails.filter((e) => e.toLowerCase().includes(term));
      if (term.length < 2) {
        this.toSuggestions = fromCustomer;
        this.toOpen = fromCustomer.length > 0;
        return;
      }
      this._toTimer = setTimeout(async () => {
        const res = await window.MW.api("/api/destinatari?q=" + encodeURIComponent(term));
        const merged = [...new Set([...fromCustomer, ...((res.ok && res.results) || [])])].slice(0, 8);
        this.toSuggestions = merged.filter((e) => e.toLowerCase() !== term);
        this.toOpen = this.toSuggestions.length > 0;
      }, 200);
    },
    pickRecipient(email) {
      this.to = email;
      this.toOpen = false;
      if (!this.domain) {
        this.domain = emailDomain(email);
        this.syncDomain();
      }
    },

    // ------------------------------------------------------------ commerciale in CC
    commercialeRule() {
      return this.selected.every((sid) => this.service(sid).commerciale_cc);
    },
    commercialeOn() {
      return this.commercialeManual === null ? this.commercialeRule() : this.commercialeManual;
    },
    setCommerciale(on) {
      this.commercialeManual = on === this.commercialeRule() ? null : on;
    },
    resetCommerciale() {
      this.commercialeManual = null;
    },
    ccList() {
      const list = this.cc.split(/[;,]/).map((a) => a.trim()).filter(Boolean)
        .filter((a) => a.toLowerCase() !== config.commerciale.toLowerCase());
      if (this.commercialeOn()) list.unshift(config.commerciale);
      return list;
    },
    ccLabel() {
      const list = this.previewCc.length ? this.previewCc : this.ccList();
      return list.length ? list.join(", ") : "Nessuno";
    },

    // ------------------------------------------------------------ riepilogo ed errori
    summary() {
      if (!this.selected.length) return this.mode === "standard" ? "Nessun servizio scelto" : "Nessuna comunicazione scelta";
      if (this.mode === "exclusive") return this.service(this.selected[0]).name;
      const n = this.selected.length;
      return config.actions.find((a) => a.key === this.action).label + " · " + n + (n === 1 ? " servizio" : " servizi");
    },
    summaryMeta() {
      const parts = [];
      parts.push(this.to ? "a " + this.to : "destinatario mancante");
      parts.push(this.commercialeOn() ? "commerciale in copia" : "senza commerciale");
      return parts.join(" · ");
    },
    fieldError(sid, fid) {
      return (this.errors[sid] || {})[fid] || "";
    },
    errorCount(sid) {
      return Object.keys(this.errors[sid] || {}).length;
    },
    errorLabel(sid) {
      const n = this.errorCount(sid);
      return n === 1 ? "1 campo da correggere" : n + " campi da correggere";
    },
    mailError(key) {
      return this.mailErrors[key] || "";
    },
    checkLocally() {
      const errors = {};
      this.selected.forEach((sid) => {
        this.fieldsOf(sid).forEach((f) => {
          if (f.type === "file" || !this.fieldVisible(sid, f)) return;
          if (f.required && !String(this.values[sid][f.id] || "").trim()) {
            errors[sid] = errors[sid] || {};
            errors[sid][f.id] = "Campo obbligatorio.";
          }
        });
      });
      const mail = {};
      if (!this.to.trim()) mail.to = "Indica un destinatario.";
      if (!this.sender.trim()) mail.sender = "Indica il mittente.";
      this.errors = errors;
      this.mailErrors = mail;
      return !Object.keys(errors).length && !Object.keys(mail).length;
    },
    focusFirstError() {
      this.$nextTick(() => {
        const el = document.querySelector(".compose .is-invalid");
        if (el) {
          el.scrollIntoView({ behavior: "smooth", block: "center" });
          el.focus({ preventScroll: true });
        }
      });
    },
    payload() {
      const services = {};
      this.selected.forEach((sid) => (services[sid] = { ...this.values[sid] }));
      return {
        action: this.mode === "exclusive" ? "attivazione" : this.action,
        services,
        sender: this.sender.trim(),
        to: this.to.trim(),
        cc: this.cc,
        include_commerciale: this.commercialeManual,
        cliente: this.customer.trim(),
        dominio: this.domain.trim(),
        attachments: this.fileCount,
      };
    },
    applyErrors(res) {
      this.globalError = res.message || "";
      const errors = res.errors || {};
      this.mailErrors = errors._mail || {};
      delete errors._mail;
      this.errors = errors;
      this.focusFirstError();
    },

    // ------------------------------------------------------------ anteprima e invio
    async preview() {
      this.globalError = "";
      if (!this.checkLocally()) {
        this.globalError = "Completa i campi evidenziati.";
        this.focusFirstError();
        return;
      }
      this.busy = true;
      const res = await window.MW.api("/api/mail/anteprima", { method: "POST", json: this.payload() });
      this.busy = false;
      if (!res.ok) return this.applyErrors(res);
      this.subject = res.subject;
      this.html = res.html;
      this.previewCc = res.cc || [];
      this.$refs.dialog.showModal();
      document.body.classList.add("has-dialog");
      this.$nextTick(() => window.MW.writeFrame(this.$refs.frame, this.html, { editable: true, fluid: true }));
    },
    closePreview() {
      if (this.$refs.dialog.open) this.$refs.dialog.close();
    },
    dialogClosed() {
      document.body.classList.remove("has-dialog");
      this.previewCc = [];
    },
    async send() {
      if (!this.subject.trim()) {
        window.MW.toast("L'oggetto non può essere vuoto.", "danger");
        return;
      }
      this.sending = true;
      const form = new FormData();
      form.append("payload", JSON.stringify({ ...this.payload(), subject: this.subject, html: window.MW.readFrame(this.$refs.frame) }));
      files.forEach((list) => list.forEach((f) => form.append("allegati", f, f.name)));
      const res = await window.MW.api("/api/mail/invio", { method: "POST", form });
      this.sending = false;
      if (!res.ok) {
        window.MW.toast(res.message, "danger");
        if (res.errors && Object.keys(res.errors).length) {
          this.closePreview();
          this.applyErrors(res);
        }
        return;
      }
      window.MW.toast(res.message);
      this.closePreview();
      this.reset();
    },
    restart() {
      const dirty = this.selected.length || this.to || this.customer;
      if (dirty && !window.confirm("Ricominciare da capo? I dati inseriti vengono persi.")) return;
      this.reset();
    },
    reset() {
      this.clearSelection();
      this.mode = "standard";
      this.action = "attivazione";
      this.filter = "";
      this.customer = "";
      this.customers = [];
      this.customerEmails = [];
      this.to = "";
      this.cc = "";
      this.sender = config.sender;
      this.domain = "";
      this.commercialeManual = null;
      this.mailErrors = {};
      this.globalError = "";
      document.querySelectorAll('.compose input[type="file"]').forEach((input) => (input.value = ""));
      window.scrollTo({ top: 0, behavior: "smooth" });
    },
  }));
});
