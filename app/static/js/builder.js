// Builder dei servizi email: campi del modulo, editor dell'email a blocchi e simulatore.
document.addEventListener("alpine:init", () => {
  "use strict";

  const TOKEN_RE = /\{\{\s*([a-z][a-z0-9_]*)(?:\.([a-z][a-z0-9_]*))?\s*\}\}/g;
  const ATTR_RE = /^[a-z][a-z0-9_]*$/;
  const NO_VALUE_OPS = ["filled", "empty"];
  const EXPERT_KEY = "mw-builder-expert";
  const TYPE_NAMES = { select: "Elenco a scelta", textarea: "Testo lungo", file: "Allegati" };
  const SIMPLE_SYSTEM = ["cliente", "dominio"];
  const MAIL_WIDTH = 732;

  const escapeHtml = (text) =>
    String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const jinjaString = (text) => "'" + String(text).replace(/\\/g, "\\\\").replace(/'/g, "\\'") + "'";

  function newField() {
    return {
      id: window.MW.uid("f_"),
      label: "",
      type: "text",
      width: "auto",
      required: false,
      placeholder: "",
      default: "",
      help: "",
      unit: "",
      min: null,
      options: [],
      show_if: null,
      actions: ["attivazione"],
    };
  }

  function newBlock(type, fieldId = "") {
    return {
      id: window.MW.uid("b"),
      type,
      text: "",
      field: fieldId,
      label: "",
      visibility: "hide_empty",
      layout: "inline",
      show_label: true,
      suffix: "",
      when: [],
    };
  }

  // Completa le chiavi mancanti, così ogni x-model ha un valore da leggere
  function normalize(definition) {
    const d = window.MW.clone(definition || {});
    d.heading = d.heading || "";
    d.intro = d.intro || "";
    d.subject = d.subject || "";
    d.greeting = d.greeting || "";
    d.closing = d.closing || "";
    d.commerciale_cc = d.commerciale_cc !== false;
    d.advanced = { enabled: false, body: "", subject: "", ...(d.advanced || {}) };
    d.fields = (d.fields || []).map((f) => ({ ...newField(), ...f, options: (f.options || []).map((o) => ({ value: "", label: "", attrs: {}, ...o })) }));
    d.blocks = (d.blocks || []).map((b) => ({ ...newBlock(b.type || "text"), ...b, when: b.when || [] }));
    d.subject_rules = (d.subject_rules || []).map((r) => ({
      text: r.text || "",
      when: r.when && r.when.length ? r.when : [{ field: "", op: "equals", value: "" }],
    }));
    return d;
  }

  Alpine.data("builder", () => ({
    config: {},
    service: { id: null, name: "", kind: "standard", builtin: false, definition: normalize({}) },
    fieldTypes: [],
    widths: [],
    visibility: [],
    operators: [],
    systemVars: [],
    actions: [],
    dirty: false,
    saving: false,
    errors: [],
    errorTitle: "",
    tab: "visual",
    openField: null,
    openBlock: null,
    drag: null,
    dragList: "",
    dropIndex: -1,
    sim: { action: "attivazione", cliente: "", dominio: "", values: {} },
    lastInput: "s-intro",
    previewSubject: "",
    previewStatus: "",
    previewErrors: [],
    previewTimer: null,
    previewSeq: 0,
    expert: false,

    init() {
      const config = JSON.parse(document.getElementById("builder-config").textContent);
      this.config = config;
      this.fieldTypes = config.field_types.map((t) => ({ key: t.key, label: TYPE_NAMES[t.key] || t.label }));
      this.widths = config.widths;
      this.visibility = config.visibility;
      this.operators = config.operators;
      this.systemVars = config.system_vars;
      this.actions = config.actions;
      this.service = { ...config.service, definition: normalize(config.service.definition) };
      this.sim.cliente = config.sample_system.cliente || "";
      this.sim.dominio = config.sample_system.dominio || "";
      this.sim.values = { note: "Aumento dello spazio della casella da 10 a 20 GB." };
      try {
        this.expert = window.localStorage.getItem(EXPERT_KEY) === "1";
      } catch (e) {
        this.expert = false;
      }
      this.seedSamples();
      this.$nextTick(() => this.refreshPreview());
      window.addEventListener("resize", () => this.fitLive());
      window.addEventListener("beforeunload", (event) => {
        if (this.dirty) {
          event.preventDefault();
          event.returnValue = "";
        }
      });
      document.addEventListener("keydown", (event) => {
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
          event.preventDefault();
          this.save();
        }
      });
    },

    markDirty() {
      this.dirty = true;
      this.schedulePreview();
    },

    // ------------------------------------------------------------------ modalità semplice
    title() {
      if (this.service.name.trim()) return this.service.name.trim();
      return this.service.kind === "standard" ? "Nuovo servizio" : "Nuova comunicazione dedicata";
    },

    kindHint() {
      return this.service.kind === "standard"
        ? "Si sceglie in Scrivi email insieme ad altri servizi, con Attivazione, Modifica o Disdetta."
        : "Un'email a sé, scritta da sola, senza operazione.";
    },

    setExpert(on) {
      this.expert = on;
      try {
        window.localStorage.setItem(EXPERT_KEY, on ? "1" : "0");
      } catch (e) {
        // preferenza solo locale
      }
      if (!on) this.$nextTick(() => this.refreshPreview());
    },

    // L'email è larga 700px: nel pannello la rimpicciolisce invece di tagliarla
    fitLive() {
      const frame = this.$refs.liveFrame;
      if (!frame || !frame.parentElement) return;
      const room = frame.parentElement.clientWidth;
      if (!room) return;
      frame.style.width = MAIL_WIDTH + "px";
      frame.style.zoom = String(Math.min(1, room / MAIL_WIDTH));
    },

    simpleTokens() {
      const out = [];
      this.fields.forEach((f) => {
        if (f.type === "file" || !f.label.trim()) return;
        out.push({ key: f.id, label: f.label.trim(), display: "{" + f.label.trim() + "}" });
      });
      this.systemVars
        .filter((s) => SIMPLE_SYSTEM.indexOf(s.key) !== -1)
        .forEach((s) => out.push({ key: "sys." + s.key, label: s.label, display: "{" + s.label + "}" }));
      return out;
    },

    // ------------------------------------------------------------------ operazioni del campo
    hasAction(field, action) {
      return (field.actions || []).indexOf(action) !== -1;
    },

    toggleAction(field, action) {
      const on = !this.hasAction(field, action);
      const next = this.actions.map((a) => a.key).filter((k) => (k === action ? on : this.hasAction(field, k)));
      if (!next.length) {
        window.MW.toast("Il dato deve comparire in almeno un'operazione", "warning");
        return;
      }
      field.actions = next;
      if (on && this.sim.action !== action && this.service.kind === "standard") this.sim.action = action;
      this.markDirty();
    },

    actionsSummary(field) {
      return this.actions.filter((a) => this.hasAction(field, a.key)).map((a) => a.label).join(", ");
    },

    // Ricorda l'ultima casella di testo usata, dove i pulsanti "Inserisci" scrivono il dato
    rememberInput(el) {
      this.lastInput = el.id;
    },

    lastInputLabel() {
      return this.lastInput === "s-subject" ? "nell'oggetto" : "nella frase iniziale";
    },

    insertAt(display) {
      const input = document.getElementById(this.lastInput) || document.getElementById("s-intro");
      if (!input) return;
      const start = input.selectionStart === null ? input.value.length : input.selectionStart;
      const end = input.selectionEnd === null ? start : input.selectionEnd;
      input.value = input.value.slice(0, start) + display + input.value.slice(end);
      input.focus();
      input.setSelectionRange(start + display.length, start + display.length);
      input.dispatchEvent(new Event("input", { bubbles: true }));
    },

    emailFields() {
      return this.fields.filter((f) => f.type !== "file");
    },

    inEmail(field) {
      return this.service.definition.blocks.some((b) => b.type === "row" && b.field === field.id);
    },

    rowFor(field) {
      const block = newBlock("row", field.id);
      if (field.type === "textarea") block.layout = "multiline";
      return block;
    },

    // Inserisce la riga nella posizione che rispetta l'ordine dei campi
    toggleInEmail(field, on) {
      const d = this.service.definition;
      if (!on) {
        d.blocks = d.blocks.filter((b) => !(b.type === "row" && b.field === field.id));
      } else if (!this.inEmail(field)) {
        const order = d.fields.map((f) => f.id);
        const mine = order.indexOf(field.id);
        let at = d.blocks.length;
        for (let i = 0; i < d.blocks.length; i += 1) {
          const b = d.blocks[i];
          if (b.type === "row" && order.indexOf(b.field) > mine) {
            at = i;
            break;
          }
        }
        d.blocks.splice(at, 0, this.rowFor(field));
      }
      this.markDirty();
    },

    extraBlocks() {
      return this.service.definition.blocks.filter((b) => b.type === "text" || !b.field || b.field.indexOf("sys.") === 0 || b.when.length).length;
    },

    extraBlocksNote() {
      const n = this.extraBlocks();
      return (n === 1 ? "C'è 1 riga personalizzata" : "Ci sono " + n + " righe personalizzate") + " (testi liberi o condizioni): si modificano in modalità esperto.";
    },

    moveField(index, step) {
      const to = index + step;
      if (to < 0 || to >= this.fields.length) return;
      const moved = this.fields.splice(index, 1)[0];
      this.fields.splice(to, 0, moved);
      this.markDirty();
    },

    // Valore ed etichetta restano uguali, a meno che l'etichetta sia stata personalizzata
    setOption(option, value) {
      if (!option.label || option.label === option.value) option.label = value;
      option.value = value;
      this.markDirty();
    },

    // ------------------------------------------------------------------ riferimenti
    get fields() {
      return this.service.definition.fields;
    },

    fieldLabel(field) {
      return field.label.trim() || "Campo senza nome";
    },

    refLabel(ref) {
      if (!ref) return "";
      if (ref.indexOf("sys.") === 0) {
        const sys = this.systemVars.find((s) => s.key === ref.slice(4));
        return sys ? sys.label : ref;
      }
      const field = this.fields.find((f) => f.id === ref);
      return field ? this.fieldLabel(field) : "Campo rimosso";
    },

    conditionRefs(excludeId) {
      const refs = this.fields
        .filter((f) => f.id !== excludeId && f.type !== "file")
        .map((f) => ({ key: f.id, label: this.fieldLabel(f) }));
      return refs.concat(this.systemVars.map((s) => ({ key: "sys." + s.key, label: s.label + " (sistema)" })));
    },

    rowRefs() {
      return this.conditionRefs("");
    },

    firstRef(excludeId) {
      const refs = this.conditionRefs(excludeId || "");
      return refs.length ? refs[0].key : "";
    },

    needsValue(cond) {
      return Boolean(cond) && NO_VALUE_OPS.indexOf(cond.op) === -1;
    },

    fieldsCount() {
      const n = this.fields.length;
      return n === 1 ? "1 campo" : n + " campi";
    },

    subjectHint() {
      return this.service.kind === "standard" ? "Vuoto: oggetto standard dell'operazione" : "Vuoto: il nome della comunicazione";
    },

    exampleToken() {
      const field = this.fields.find((f) => f.type !== "file");
      return "{{ " + (field ? field.id : "sys.cliente") + " }}";
    },

    // ------------------------------------------------------------------ token {Etichetta} ↔ {{id}}
    toDisplay(text) {
      return String(text || "").replace(TOKEN_RE, (match, name, attr) => {
        if (name === "sys") {
          const sys = this.systemVars.find((s) => s.key === attr);
          return sys ? "{" + sys.label + "}" : match;
        }
        const field = this.fields.find((f) => f.id === name);
        if (!field || !field.label.trim()) return match;
        return "{" + field.label.trim() + (attr ? "." + attr : "") + "}";
      });
    },

    toIds(text) {
      const byLabel = (label) => {
        const wanted = label.trim().toLowerCase();
        return this.fields.find((f) => f.label.trim().toLowerCase() === wanted);
      };
      return String(text || "").replace(/\{([^{}\n]+)\}/g, (match, inner) => {
        const field = byLabel(inner);
        if (field) return "{{" + field.id + "}}";
        const sys = this.systemVars.find((s) => s.label.toLowerCase() === inner.trim().toLowerCase());
        if (sys) return "{{sys." + sys.key + "}}";
        const dot = inner.lastIndexOf(".");
        if (dot > 0) {
          const attr = inner.slice(dot + 1).trim();
          const owner = byLabel(inner.slice(0, dot));
          if (owner && ATTR_RE.test(attr)) return "{{" + owner.id + "." + attr + "}}";
        }
        return match;
      });
    },

    // Riscrive il testo leggibile nel campo, tranne mentre l'utente ci sta scrivendo
    paint(el, text) {
      const shown = this.toDisplay(text);
      if (document.activeElement === el) return;
      if (el.value !== shown) el.value = shown;
    },

    setText(target, key, value) {
      target[key] = this.toIds(value);
      this.markDirty();
    },

    tokenChoices() {
      const out = [];
      this.fields.forEach((f) => {
        if (f.type === "file" || !f.label.trim()) return;
        const label = f.label.trim();
        out.push({ key: f.id, label, display: "{" + label + "}" });
        if (f.type === "select") {
          const attrs = new Set();
          f.options.forEach((o) => Object.keys(o.attrs || {}).forEach((k) => attrs.add(k)));
          if (f.options.some((o) => o.label && o.label !== o.value)) {
            out.push({ key: f.id + ".label", label: label + " · etichetta scelta", display: "{" + label + ".label}" });
          }
          attrs.forEach((k) => out.push({ key: f.id + "." + k, label: label + " · " + k, display: "{" + label + "." + k + "}" }));
        }
      });
      this.systemVars.forEach((s) => out.push({ key: "sys." + s.key, label: s.label + " (sistema)", display: "{" + s.label + "}" }));
      return out;
    },

    insertToken(event, display) {
      const box = event.target.closest(".token-editor");
      const input = box && box.querySelector(".token-input");
      if (!input) return;
      const start = input.selectionStart === null ? input.value.length : input.selectionStart;
      const end = input.selectionEnd === null ? start : input.selectionEnd;
      input.value = input.value.slice(0, start) + display + input.value.slice(end);
      input.focus();
      input.setSelectionRange(start + display.length, start + display.length);
      input.dispatchEvent(new Event("input", { bubbles: true }));
    },

    // ------------------------------------------------------------------ intestazione
    setKind(kind) {
      if (this.service.id !== null || this.service.kind === kind) return;
      this.service.kind = kind;
      this.service.definition.commerciale_cc = kind === "standard";
      this.markDirty();
    },

    setTab(tab) {
      this.tab = tab;
    },

    showCode() {
      this.tab = "code";
    },

    // ------------------------------------------------------------------ campi
    addField() {
      const field = newField();
      this.fields.push(field);
      this.service.definition.blocks.push(this.rowFor(field));
      this.openField = null;
      this.markDirty();
      this.$nextTick(() => {
        const inputs = this.$root.querySelectorAll(this.expert ? ".field-row input.form-control" : ".sfield-row input.form-control");
        if (inputs.length) inputs[inputs.length - 1].focus();
      });
    },

    toggleField(id) {
      this.openField = this.openField === id ? null : id;
    },

    fieldInUse(id) {
      const d = this.service.definition;
      const token = new RegExp("\\{\\{\\s*" + id + "[.\\s}]");
      const texts = [d.intro, d.subject, d.greeting, d.closing]
        .concat(d.blocks.map((b) => b.text + " " + b.suffix))
        .concat(d.subject_rules.map((r) => r.text));
      return texts.some((t) => token.test(t || "")) || d.blocks.some((b) => b.field === id);
    },

    removeField(index) {
      const field = this.fields[index];
      if (!field) return;
      if (this.fieldInUse(field.id) && !window.confirm('Il campo "' + this.fieldLabel(field) + '" è usato nell\'email. Rimuoverlo comunque? Le righe che lo mostrano vengono tolte.')) {
        return;
      }
      const d = this.service.definition;
      d.fields.splice(index, 1);
      d.blocks = d.blocks.filter((b) => b.field !== field.id);
      d.blocks.forEach((b) => {
        b.when = b.when.filter((c) => c.field !== field.id);
      });
      d.fields.forEach((f) => {
        if (f.show_if && f.show_if.field === field.id) f.show_if = null;
      });
      d.subject_rules = d.subject_rules.filter((r) => r.when.every((c) => c.field !== field.id));
      this.markDirty();
    },

    changeType(field) {
      if (field.type === "select" && field.options.length === 0) {
        field.options.push({ value: "", label: "", attrs: {} });
        this.openField = field.id;
      }
      if (field.type === "textarea" && field.width === "auto") field.width = "full";
      const d = this.service.definition;
      if (field.type === "file") d.blocks = d.blocks.filter((b) => !(b.type === "row" && b.field === field.id));
      d.blocks.forEach((b) => {
        if (b.type === "row" && b.field === field.id) b.layout = field.type === "textarea" ? "multiline" : "inline";
      });
      this.sim.values[field.id] = this.sampleValue(field);
      this.markDirty();
    },

    setMin(field, value) {
      const n = parseInt(value, 10);
      field.min = Number.isNaN(n) ? null : n;
      this.markDirty();
    },

    addOption(field) {
      field.options.push({ value: "", label: "", attrs: {} });
      this.markDirty();
    },

    removeOption(field, index) {
      field.options.splice(index, 1);
      this.markDirty();
    },

    attrsText(option) {
      return Object.entries(option.attrs || {})
        .map(([k, v]) => k + "=" + v)
        .join("; ");
    },

    setAttrs(option, text) {
      const attrs = {};
      String(text)
        .split(";")
        .forEach((pair) => {
          const at = pair.indexOf("=");
          if (at < 1) return;
          const key = pair.slice(0, at).trim().toLowerCase();
          if (key) attrs[key] = pair.slice(at + 1).trim();
        });
      option.attrs = attrs;
      this.markDirty();
    },

    toggleShowIf(field, on) {
      field.show_if = on ? { field: this.firstRef(field.id), op: "filled", value: "" } : null;
      this.markDirty();
    },

    // ------------------------------------------------------------------ blocchi dell'email
    addBlock(type) {
      const block = newBlock(type);
      this.service.definition.blocks.push(block);
      this.markDirty();
      this.$nextTick(() => {
        const items = this.$root.querySelectorAll(".block");
        const last = items[items.length - 1];
        const target = last && last.querySelector("select, textarea");
        if (target) target.focus();
      });
    },

    removeBlock(index) {
      this.service.definition.blocks.splice(index, 1);
      this.markDirty();
    },

    toggleBlock(id) {
      this.openBlock = this.openBlock === id ? null : id;
    },

    setLayout(block, layout) {
      block.layout = layout;
      this.markDirty();
    },

    pickRowField(block) {
      const field = this.fields.find((f) => f.id === block.field);
      if (field && field.type === "textarea") block.layout = "multiline";
      this.markDirty();
    },

    rowLabelPlaceholder(block) {
      return block.field ? this.refLabel(block.field) : "Etichetta nell'email";
    },

    addCondition(block) {
      block.when.push({ field: this.firstRef(""), op: "filled", value: "" });
      this.markDirty();
    },

    removeCondition(block, index) {
      block.when.splice(index, 1);
      this.markDirty();
    },

    conditionSummary(block) {
      return (
        "Solo se " +
        block.when
          .map((c) => {
            const op = this.operators.find((o) => o.key === c.op);
            return this.refLabel(c.field) + " " + (op ? op.label : c.op) + (this.needsValue(c) ? ' "' + c.value + '"' : "");
          })
          .join(" e ")
      );
    },

    syncFields() {
      const d = this.service.definition;
      const ids = new Set(d.fields.map((f) => f.id));
      const before = d.blocks.length;
      d.blocks = d.blocks.filter((b) => b.type !== "row" || !b.field || b.field.indexOf("sys.") === 0 || ids.has(b.field));
      const removed = before - d.blocks.length;
      const used = new Set(d.blocks.filter((b) => b.type === "row").map((b) => b.field));
      let added = 0;
      d.fields.forEach((f) => {
        if (f.type === "file" || used.has(f.id)) return;
        const block = newBlock("row", f.id);
        if (f.type === "textarea") block.layout = "multiline";
        d.blocks.push(block);
        added += 1;
      });
      if (added || removed) {
        this.markDirty();
        const parts = [];
        if (added) parts.push(added === 1 ? "1 riga aggiunta" : added + " righe aggiunte");
        if (removed) parts.push(removed === 1 ? "1 riga tolta" : removed + " righe tolte");
        window.MW.toast(parts.join(", "));
      } else {
        window.MW.toast("Ogni campo ha già la sua riga", "warning");
      }
    },

    addRule() {
      this.service.definition.subject_rules.push({ when: [{ field: this.firstRef(""), op: "equals", value: "" }], text: "" });
      this.markDirty();
    },

    removeRule(index) {
      this.service.definition.subject_rules.splice(index, 1);
      this.markDirty();
    },

    // ------------------------------------------------------------------ trascinamento
    dragStart(list, index, event) {
      this.drag = { list, index };
      this.dragList = list;
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", list + ":" + index);
      const row = event.target.closest(".field-item, .block");
      if (row) event.dataTransfer.setDragImage(row, 16, 16);
    },

    dragOver(list, index) {
      if (this.drag && this.drag.list === list) this.dropIndex = index;
    },

    drop(list, index) {
      if (!this.drag || this.drag.list !== list) return;
      const items = list === "fields" ? this.service.definition.fields : this.service.definition.blocks;
      const from = this.drag.index;
      if (from !== index) {
        const moved = items.splice(from, 1)[0];
        items.splice(index, 0, moved);
        this.markDirty();
      }
      this.dragEnd();
    },

    dragEnd() {
      this.drag = null;
      this.dragList = "";
      this.dropIndex = -1;
    },

    // ------------------------------------------------------------------ codice generato
    jinjaCondition(cond) {
      const ref = cond.field;
      const value = jinjaString(cond.value.trim());
      switch (cond.op) {
        case "equals":
          return ref + "|trim == " + value;
        case "not_equals":
          return ref + "|trim != " + value;
        case "filled":
          return ref + "|trim";
        case "empty":
          return "not " + ref + "|trim";
        case "ends_with":
          return "(" + ref + "|trim|lower).endswith(" + jinjaString(cond.value.trim().toLowerCase()) + ")";
        default:
          return "not (" + ref + "|trim|lower).endswith(" + jinjaString(cond.value.trim().toLowerCase()) + ")";
      }
    },

    jinjaValue(ref, attr) {
      if (ref === "sys") return "{{ sys." + attr + " }}";
      const field = this.fields.find((f) => f.id === ref);
      if (!field) return "";
      if (attr) {
        const map = field.options
          .map((o) => jinjaString(o.value) + ": " + jinjaString(attr === "label" ? o.label || o.value : (o.attrs || {})[attr] || ""))
          .join(", ");
        return "{{ {" + map + "}.get(" + ref + ", '') }}";
      }
      if (field.type === "number") return "{{ " + ref + "|numero }}" + (field.unit ? " " + escapeHtml(field.unit) : "");
      if (field.type === "date") return "{{ " + ref + "|data_it }}";
      if (field.type === "textarea") return "{{ " + ref + "|nl2br }}";
      return "{{ " + ref + " }}";
    },

    jinjaInline(text) {
      const parts = [];
      let last = 0;
      const source = String(text || "");
      source.replace(TOKEN_RE, (match, name, attr, offset) => {
        parts.push(escapeHtml(source.slice(last, offset)));
        parts.push(this.jinjaValue(name, attr));
        last = offset + match.length;
        return match;
      });
      parts.push(escapeHtml(source.slice(last)));
      return parts
        .join("")
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/\n/g, "<br>\n");
    },

    jinjaText(text) {
      return String(text || "")
        .replace(/\r\n/g, "\n")
        .split(/\n\s*\n/)
        .map((p) => p.trim())
        .filter(Boolean)
        .map((p) => "<p>" + this.jinjaInline(p) + "</p>")
        .join("\n");
    },

    jinjaBlock(block) {
      const conditions = block.when.map((c) => this.jinjaCondition(c));
      let html;
      if (block.type === "text") {
        html = this.jinjaText(block.text);
      } else {
        if (!block.field) return "";
        if (block.visibility === "hide_empty") conditions.push(block.field + "|trim");
        if (block.visibility === "hide_empty_zero") conditions.push(block.field + "|trim not in ('', '0', '0,0', '0.0')");
        const [name, attr] = block.field.indexOf("sys.") === 0 ? ["sys", block.field.slice(4)] : [block.field, null];
        let value = this.jinjaValue(name, attr);
        if (block.suffix) value += (/^[,.)]/.test(block.suffix) ? "" : " ") + this.jinjaInline(block.suffix);
        const label = block.label.trim() || this.refLabel(block.field);
        html = block.show_label && label ? "<p><strong>" + escapeHtml(label) + ":</strong>" + (block.layout === "multiline" ? "<br>" : " ") + value + "</p>" : "<p>" + value + "</p>";
      }
      if (!html) return "";
      return conditions.length ? "{% if " + conditions.join(" and ") + " %}\n" + html + "\n{% endif %}" : html;
    },

    get generatedCode() {
      const d = this.service.definition;
      const parts = [];
      if (d.intro.trim()) parts.push(this.jinjaText(d.intro));
      d.blocks.forEach((b) => {
        const code = this.jinjaBlock(b);
        if (code) parts.push(code);
      });
      return parts.join("\n") || "{# L'email contiene solo il titolo della sezione. #}";
    },

    generatedSubject() {
      const d = this.service.definition;
      const plain = (text) => String(text || "").replace(TOKEN_RE, (m, name, attr) => (name === "sys" ? "{{ sys." + attr + " }}" : attr ? this.jinjaValue(name, attr) : "{{ " + name + " }}"));
      if (!d.subject_rules.length) return plain(d.subject);
      let out = "";
      d.subject_rules.forEach((rule, i) => {
        out += "{% " + (i ? "elif " : "if ") + rule.when.map((c) => this.jinjaCondition(c)).join(" and ") + " %}" + plain(rule.text);
      });
      return out + "{% else %}" + plain(d.subject) + "{% endif %}";
    },

    setAdvanced(on, el) {
      const adv = this.service.definition.advanced;
      if (on) {
        if (!window.confirm("Con la modalità avanzata l'email usa solo il codice scritto a mano: righe, testi e oggetto dell'editor visuale vengono ignorati. Continuare?")) {
          if (el) el.checked = false;
          return;
        }
        if (!adv.body.trim()) adv.body = this.generatedCode;
        if (!adv.subject.trim()) adv.subject = this.generatedSubject();
        this.tab = "code";
      }
      adv.enabled = on;
      this.markDirty();
    },

    // ------------------------------------------------------------------ simulatore
    conditionHolds(cond, lookup) {
      if (!cond) return true;
      const current = String(lookup(cond.field) || "").trim();
      const target = String(cond.value || "").trim();
      switch (cond.op) {
        case "equals":
          return current === target;
        case "not_equals":
          return current !== target;
        case "filled":
          return Boolean(current);
        case "empty":
          return !current;
        case "ends_with":
          return current.toLowerCase().endsWith(target.toLowerCase());
        default:
          return !current.toLowerCase().endsWith(target.toLowerCase());
      }
    },

    simSystem() {
      return { ...this.config.sample_system, cliente: this.sim.cliente, dominio: this.sim.dominio };
    },

    simFields() {
      const system = this.simSystem();
      const lookup = (ref) => (ref.indexOf("sys.") === 0 ? system[ref.slice(4)] : this.sim.values[ref]);
      const standard = this.service.kind === "standard";
      return this.fields.filter((f) => f.type !== "file" && (!standard || this.hasAction(f, this.sim.action)) && this.conditionHolds(f.show_if, lookup));
    },

    simInputType(field) {
      return { date: "date", email: "email" }[field.type] || "text";
    },

    renderDefault(text) {
      const system = this.simSystem();
      return String(text || "").replace(TOKEN_RE, (m, name, attr) => (name === "sys" ? system[attr] || "" : ""));
    },

    seedSimValues() {
      this.fields.forEach((f) => {
        if (f.type === "file" || this.sim.values[f.id] !== undefined) return;
        this.sim.values[f.id] = this.renderDefault(f.default);
      });
    },

    sampleValue(f) {
      const label = f.label.toLowerCase();
      const value = this.renderDefault(f.default);
      if (value) return value;
      if (f.type === "select") return f.options.length ? f.options[0].value : "";
      if (f.type === "number") return String(Math.max(f.min || 0, 10));
      if (f.type === "date") return new Date().toISOString().slice(0, 10);
      if (f.type === "email") return "mario.rossi@" + (this.sim.dominio || "esempio.it");
      if (f.type === "password") return window.MW.password();
      if (label.indexOf("dominio") !== -1) return this.sim.dominio;
      if (f.type === "textarea") return "Prima riga di prova\nSeconda riga di prova";
      return f.placeholder || f.label || "Esempio";
    },

    // Dà un valore di esempio ai campi che non ne hanno ancora uno, così l'anteprima è sempre piena
    seedSamples() {
      this.fields.forEach((f) => {
        if (f.type === "file") return;
        const current = this.sim.values[f.id];
        if (current === undefined || current === "" || current === "Esempio") this.sim.values[f.id] = this.sampleValue(f);
      });
    },

    fillSample() {
      this.fields.forEach((f) => {
        if (f.type !== "file") this.sim.values[f.id] = this.sampleValue(f);
      });
      this.schedulePreview();
    },

    setSimAction(action) {
      this.sim.action = action;
      this.schedulePreview();
    },

    openPreview() {
      this.seedSimValues();
      this.previewErrors = [];
      this.$refs.dialog.showModal();
      this.refreshPreview();
    },

    closePreview() {
      if (this.$refs.dialog.open) this.$refs.dialog.close();
    },

    dialogClosed() {
      this.schedulePreview();
    },

    schedulePreview() {
      clearTimeout(this.previewTimer);
      this.previewStatus = "Aggiornamento…";
      this.previewTimer = setTimeout(() => {
        this.seedSamples();
        this.refreshPreview();
      }, 350);
    },

    payload() {
      return {
        name: this.service.name.trim(),
        kind: this.service.kind,
        definition: window.MW.clone(this.service.definition),
      };
    },

    async refreshPreview() {
      const seq = ++this.previewSeq;
      this.previewStatus = "Aggiornamento…";
      const values = {};
      Object.keys(this.sim.values).forEach((k) => {
        values[k] = String(this.sim.values[k] === undefined || this.sim.values[k] === null ? "" : this.sim.values[k]);
      });
      const res = await window.MW.api("/api/admin/servizi/anteprima", {
        method: "POST",
        json: { service: this.payload(), values, action: this.sim.action, cliente: this.sim.cliente, dominio: this.sim.dominio },
      });
      if (seq !== this.previewSeq) return;
      if (!res.ok) {
        this.previewStatus = "";
        this.previewErrors = res.errors && res.errors.length ? res.errors : [res.message];
        return;
      }
      this.previewErrors = res.warnings || [];
      this.previewSubject = res.subject;
      this.previewStatus = "Aggiornata";
      if (this.$refs.dialog.open) window.MW.writeFrame(this.$refs.frame, res.html);
      if (!this.expert) {
        window.MW.writeFrame(this.$refs.liveFrame, res.html);
        this.fitLive();
      }
    },

    // ------------------------------------------------------------------ salvataggio
    async save() {
      if (this.saving) return;
      this.saving = true;
      this.errors = [];
      const creating = this.service.id === null;
      const res = await window.MW.api(creating ? "/api/admin/servizi" : "/api/admin/servizi/" + encodeURIComponent(this.service.id), {
        method: creating ? "POST" : "PUT",
        json: this.payload(),
      });
      this.saving = false;
      if (!res.ok) {
        this.errorTitle = res.message || "Il servizio non è stato salvato.";
        this.errors = res.errors && res.errors.length ? res.errors : [this.errorTitle];
        window.scrollTo({ top: 0, behavior: "smooth" });
        return;
      }
      this.service.id = res.id;
      this.dirty = false;
      window.MW.toast(res.message || "Salvato");
      if (creating) history.replaceState(null, "", "/admin/servizi/" + res.id);
      document.title = this.service.name + " · MailWriter";
    },

    async resetBuiltin() {
      if (!window.confirm("Riportare campi e testi alla versione originale? Le personalizzazioni di questo servizio vanno perse.")) return;
      const res = await window.MW.api("/api/admin/servizi/" + encodeURIComponent(this.service.id) + "/ripristina", { method: "POST" });
      if (!res.ok) {
        window.MW.toast(res.message, "danger");
        return;
      }
      this.service.name = res.name;
      this.service.definition = normalize(res.definition);
      this.sim.values = { note: this.sim.values.note || "" };
      this.seedSamples();
      this.errors = [];
      this.dirty = false;
      this.refreshPreview();
      window.MW.toast(res.message);
    },

    async remove() {
      if (!window.confirm('Eliminare definitivamente "' + this.service.name + '"? Le email già inviate restano nei log.')) return;
      const res = await window.MW.api("/api/admin/servizi/" + encodeURIComponent(this.service.id), { method: "DELETE" });
      if (!res.ok) {
        window.MW.toast(res.message, "danger");
        return;
      }
      this.dirty = false;
      window.location.href = "/admin/servizi";
    },
  }));
});
