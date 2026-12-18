/* Guscio della demo: avvia l'app Python con Pyodide e fa da "browser" per le sue pagine.
   Ogni link, form o fetch della pagina diventa una chiamata a boot.handle() invece che a un server. */
{
  // Motore e librerie sono file di questa pagina: nessun download da altri siti
  const PYODIDE_URL = new URL("pyodide/", location.href).href;

  // .zip e .whl sono pubblicati come testo base64 (.b64.txt): qui tornano byte per Pyodide
  const nativeFetch = window.fetch.bind(window);
  window.fetch = async (input, init) => {
    const url = input instanceof Request ? input.url : String(input);
    if (url.startsWith(PYODIDE_URL) && /\.(zip|whl)$/.test(url.split("?")[0])) {
      const text = await (await nativeFetch(url.split("?")[0] + ".b64.txt")).text();
      const bytes = Uint8Array.fromBase64 ? Uint8Array.fromBase64(text) : Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
      return new Response(bytes, { status: 200, headers: { "content-type": "application/octet-stream" } });
    }
    return nativeFetch(input, init);
  };

  // Il .wasm può arrivare senza il tipo "application/wasm": lo si compila dai byte, che funziona sempre
  WebAssembly.compileStreaming = async (source) => WebAssembly.compile(await (await source).arrayBuffer());
  WebAssembly.instantiateStreaming = async (source, imports) =>
    WebAssembly.instantiate(await (await source).arrayBuffer(), imports);
  const ORIGIN = "https://mailwriter.demo";

  const frame = document.getElementById("app");
  const loading = document.getElementById("loading");
  const toastEl = document.getElementById("toast");
  const dlg = document.getElementById("dlg");
  const jar = new Map();
  let boot = null;
  let sql = "";
  let current = "/";
  let busy = false;

  function step(id, state) {
    document.getElementById(id).className = state;
  }

  let toastTimer;
  function toast(message) {
    toastEl.textContent = message;
    toastEl.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("show"), 4000);
  }

  function ask(message) {
    return new Promise((resolve) => {
      document.getElementById("dlg-msg").textContent = message;
      const done = (ok) => {
        dlg.close();
        resolve(ok);
      };
      document.getElementById("dlg-ok").onclick = () => done(true);
      document.getElementById("dlg-no").onclick = () => done(false);
      dlg.oncancel = () => resolve(false);
      dlg.showModal();
      document.getElementById("dlg-ok").focus();
    });
  }

  // ---------------------------------------------------------------- richieste all'app Python

  function storeCookies(headers) {
    for (const [name, value] of headers) {
      if (name.toLowerCase() !== "set-cookie") continue;
      const [pair, ...attrs] = value.split(";");
      const eq = pair.indexOf("=");
      const key = pair.slice(0, eq).trim();
      const val = pair.slice(eq + 1).trim();
      const expired = attrs.some((a) => /^\s*max-age=0/i.test(a)) || !val || val === '""' || val === "null";
      if (expired) jar.delete(key);
      else jar.set(key, val);
    }
  }

  async function request(method, url, body = null, headers = []) {
    const target = new URL(url, ORIGIN + current);
    const all = headers.filter(([k]) => k.toLowerCase() !== "cookie");
    if (jar.size) all.push(["cookie", [...jar].map(([k, v]) => `${k}=${v}`).join("; ")]);
    all.push(["host", "mailwriter.demo"]);
    const result = await boot.handle(method, target.pathname, target.search.slice(1), JSON.stringify(all), body);
    const [status, headersJson, bytes] = result.toJs();
    result.destroy();
    const outHeaders = JSON.parse(headersJson);
    storeCookies(outHeaders);
    return { status, headers: outHeaders, body: bytes, path: target.pathname + target.search };
  }

  const header = (res, name) => (res.headers.find(([k]) => k.toLowerCase() === name) || [])[1] || "";

  async function follow(method, url, body, headers) {
    let res = await request(method, url, body, headers);
    for (let i = 0; i < 10 && res.status >= 300 && res.status < 400 && header(res, "location"); i++) {
      res = await request("GET", header(res, "location"));
    }
    return res;
  }

  async function navigate(method, url, body = null, headers = []) {
    if (busy) return;
    busy = true;
    try {
      const res = await follow(method, url, body, headers);
      const type = header(res, "content-type");
      if (type.includes("text/html")) {
        current = res.path;
        render(new TextDecoder().decode(res.body));
      } else if (type.includes("json")) {
        let message = "";
        try {
          message = JSON.parse(new TextDecoder().decode(res.body)).message || "";
        } catch (err) {
          /* risposta senza messaggio */
        }
        toast(message || "Operazione completata.");
      } else {
        toast("Nella demo i file (Excel, CSV) non si scaricano: nell'app installata partirebbe il download.");
      }
    } catch (err) {
      console.error(err);
      toast("Errore nella demo: " + (err.message || err));
    } finally {
      busy = false;
    }
  }

  // ---------------------------------------------------------------- pagina dell'app nell'iframe

  function render(html) {
    const shim = '<script>parent.__mw.install(window)<\/script>';
    html = html.replace(/(["'(])\/static\//g, "$1static/").replace(/<head([^>]*)>/i, (m) => m + shim);
    frame.srcdoc = html;
  }

  async function encodeBody(init) {
    const req = new Request(ORIGIN + "/", { method: "POST", body: init.body, headers: init.headers });
    const bytes = new Uint8Array(await req.arrayBuffer());
    return { bytes, type: req.headers.get("content-type") };
  }

  function submitForm(form, submitter) {
    const method = ((submitter && submitter.getAttribute("formmethod")) || form.getAttribute("method") || "get").toUpperCase();
    const action = (submitter && submitter.getAttribute("formaction")) || form.getAttribute("action") || current;
    const data = new FormData(form, submitter || undefined);
    if (method === "GET") {
      const target = new URL(action, ORIGIN + current);
      target.search = new URLSearchParams([...data].filter(([, v]) => typeof v === "string")).toString();
      navigate("GET", target.pathname + target.search);
      return;
    }
    const multipart = (form.getAttribute("enctype") || "").includes("multipart");
    const body = multipart ? data : new URLSearchParams([...data].filter(([, v]) => typeof v === "string"));
    encodeBody({ body }).then(({ bytes, type }) => navigate("POST", action, bytes, [["content-type", type]]));
  }

  window.__mw = {
    install(win) {
      let confirmed = false;

      win.fetch = async (input, init = {}) => {
        const url = input instanceof Request ? input.url : String(input);
        const headers = new Headers(init.headers || {});
        let bytes = null;
        if (init.body != null) {
          const encoded = await encodeBody({ body: init.body, headers });
          bytes = encoded.bytes;
          if (!headers.has("content-type") && encoded.type) headers.set("content-type", encoded.type);
        }
        const res = await follow((init.method || "GET").toUpperCase(), url, bytes, [...headers]);
        const empty = res.status === 204 || res.status === 304;
        return new Response(empty ? null : res.body, { status: res.status, headers: res.headers });
      };

      win.alert = (message) => toast(String(message));

      // confirm() è sincrono: si mostra il dialogo e, se confermato, si ripete l'azione
      win.confirm = (message) => {
        if (confirmed) {
          confirmed = false;
          return true;
        }
        const event = win.event;
        ask(String(message)).then((ok) => {
          if (!ok || !event) return;
          confirmed = true;
          if (event.type === "submit") event.target.requestSubmit(event.submitter || undefined);
          else if (event.type === "click") event.target.closest("button, a, input, [role=button]")?.click();
          else confirmed = false;
        });
        return false;
      };

      win.HTMLFormElement.prototype.submit = function () {
        submitForm(this, null);
      };

      win.addEventListener("submit", (event) => {
        if (event.defaultPrevented) return;
        event.preventDefault();
        submitForm(event.target, event.submitter);
      });

      win.addEventListener("click", (event) => {
        if (event.defaultPrevented || event.button !== 0) return;
        const link = event.target.closest("a[href]");
        if (!link) return;
        const href = link.getAttribute("href");
        if (!href || href.startsWith("#") || href.startsWith("javascript:")) return;
        if (/\.(xlsx|csv)(\?|$)/.test(href)) {
          event.preventDefault();
          toast("Nella demo i file Excel non si scaricano: nell'app installata partirebbe il download.");
          return;
        }
        if (/^[a-z]+:/i.test(href) || href.startsWith("//")) {
          if (link.target === "_blank") return;
          event.preventDefault();
          toast("Link esterno: " + href);
          return;
        }
        event.preventDefault();
        navigate("GET", href);
      });
    },
  };

  // ---------------------------------------------------------------- avvio

  async function login() {
    const page = await request("GET", "/login");
    const token = (new TextDecoder().decode(page.body).match(/name="csrf_token" value="([^"]+)"/) || [])[1] || "";
    const body = new TextEncoder().encode(
      new URLSearchParams({ csrf_token: token, username: "admin", password: "password-admin" }).toString()
    );
    await request("POST", "/login", body, [["content-type", "application/x-www-form-urlencoded"]]);
  }

  async function start() {
    try {
      step("st-py", "run");
      const py = await loadPyodide({ indexURL: PYODIDE_URL });
      step("st-py", "ok");
      step("st-pkg", "run");
      const packages = await fetch("packages.json").then((r) => r.json());
      await py.loadPackage(packages, { messageCallback: () => {}, checkIntegrity: true });
      step("st-pkg", "ok");
      step("st-app", "run");
      const [bundle, seed] = await Promise.all([
        fetch("bundle.json").then((r) => r.json()),
        fetch("demo-data.txt").then((r) => r.text()),
      ]);
      const root = "/home/pyodide/mailwriter/";
      for (const [path, text] of Object.entries(bundle)) {
        const dir = (root + path).split("/").slice(0, -1).join("/");
        py.FS.mkdirTree(dir);
        py.FS.writeFile(root + path, text);
      }
      py.FS.mkdirTree(root + "app/static");
      py.runPython(`import sys; sys.path.insert(0, "${root}")`);
      boot = py.pyimport("boot");
      sql = seed;
      boot.start(sql);
      step("st-app", "ok");
      step("st-login", "run");
      await login();
      step("st-login", "ok");
      await navigate("GET", "/");
      loading.hidden = true;
    } catch (err) {
      console.error(err);
      const el = document.getElementById("err");
      el.hidden = false;
      el.textContent = "Avvio non riuscito: " + (err.message || err);
      document.querySelectorAll("#loading li.run").forEach((li) => (li.className = ""));
    }
  }

  document.getElementById("reset").addEventListener("click", async () => {
    if (!boot) return;
    if (!(await ask("Ripristinare i dati di esempio? Le modifiche fatte in questa sessione andranno perse."))) return;
    boot.reset(sql);
    jar.clear();
    await login();
    current = "/";
    await navigate("GET", "/");
    toast("Dati di esempio ripristinati.");
  });

  start();
}
