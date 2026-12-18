// Elenco dei servizi email: ordine con trascinamento o frecce, attivazione senza ricaricare.
document.addEventListener("alpine:init", () => {
  "use strict";

  Alpine.data("servicesList", () => ({
    services: [],
    drag: null,
    dropKind: "",
    dropIndex: -1,

    init() {
      this.services = JSON.parse(document.getElementById("services-config").textContent);
    },

    get groups() {
      const make = (kind, title) => {
        const items = this.services.filter((s) => s.kind === kind);
        const off = items.filter((s) => s.disabled).length;
        return { kind, title, items, meta: items.length + " in elenco" + (off ? ", " + off + " spenti" : "") };
      };
      return [make("standard", "Servizi"), make("exclusive", "Comunicazioni dedicate")];
    },

    lineMeta(s) {
      const fields = s.fields === 1 ? "1 campo" : s.fields + " campi";
      return fields + (s.builtin ? " · predefinito" : "") + (s.updated ? " · modificato il " + s.updated : "");
    },

    async toggle(service, input) {
      const disabled = !input.checked;
      const res = await window.MW.api("/api/admin/servizi/" + encodeURIComponent(service.id) + "/stato", {
        method: "POST",
        json: { disabled },
      });
      if (!res.ok) {
        input.checked = !disabled;
        window.MW.toast(res.message, "danger");
        return;
      }
      service.disabled = res.disabled;
      window.MW.toast(service.name + (res.disabled ? " spento" : " attivo"));
    },

    reorder(kind, from, to) {
      const items = this.services.filter((s) => s.kind === kind);
      if (to < 0 || to >= items.length || from === to) return;
      const moved = items.splice(from, 1)[0];
      items.splice(to, 0, moved);
      this.services = this.services.filter((s) => s.kind !== kind).concat(items);
      this.saveOrder(items.map((s) => s.id));
    },

    async saveOrder(ids) {
      const res = await window.MW.api("/api/admin/servizi/ordine", { method: "POST", json: { ids } });
      if (res.ok) window.MW.toast("Ordine salvato");
      else window.MW.toast(res.message, "danger");
    },

    move(kind, index, step) {
      this.reorder(kind, index, index + step);
    },

    dragStart(kind, index, event) {
      this.drag = { kind, index };
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", kind + ":" + index);
      const row = event.target.closest(".service-line");
      if (row) event.dataTransfer.setDragImage(row, 16, 16);
    },

    dragOver(kind, index) {
      if (!this.drag || this.drag.kind !== kind) return;
      this.dropKind = kind;
      this.dropIndex = index;
    },

    drop(kind, index) {
      if (this.drag && this.drag.kind === kind) this.reorder(kind, this.drag.index, index);
      this.dragEnd();
    },

    dragEnd() {
      this.drag = null;
      this.dropKind = "";
      this.dropIndex = -1;
    },
  }));
});
