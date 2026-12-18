// Proxmox FastCheck: cambio tra ricerca per nome e per tag, tag letti dai cluster.
document.addEventListener("DOMContentLoaded", () => {
  "use strict";
  const form = document.getElementById("proxmox-form");
  if (!form) return;

  const sync = () => {
    const mode = form.querySelector('input[name="modo"]:checked').value;
    form.querySelectorAll("[data-mode]").forEach((box) => {
      box.hidden = box.dataset.mode !== mode;
    });
  };
  form.querySelectorAll('input[name="modo"]').forEach((r) => r.addEventListener("change", sync));
  sync();

  const list = document.getElementById("tag-list");
  const button = document.getElementById("load-tags");
  button.addEventListener("click", async () => {
    const chosen = new Set(Array.from(list.querySelectorAll("input:checked"), (i) => i.value));
    button.disabled = true;
    const cluster = form.querySelector("#cluster").value;
    const res = await window.MW.api("/strumenti/proxmox/tag?cluster=" + encodeURIComponent(cluster));
    button.disabled = false;
    if (!res.ok) {
      window.MW.toast(res.message, "danger");
      return;
    }
    list.replaceChildren();
    if (!res.tags.length) {
      const note = document.createElement("p");
      note.className = "text-secondary small mb-0";
      note.textContent = "Nessun tag sui cluster";
      list.append(note);
      return;
    }
    res.tags.forEach((tag) => {
      const label = document.createElement("label");
      label.className = "form-check";
      const input = document.createElement("input");
      input.type = "checkbox";
      input.className = "form-check-input";
      input.name = "tag";
      input.value = tag;
      input.checked = chosen.has(tag);
      const text = document.createElement("span");
      text.className = "form-check-label";
      text.textContent = tag;
      label.append(input, text);
      list.append(label);
    });
  });
});
