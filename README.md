# MailWriter3

Riscrittura completa di MailWriter2 (PHP) in Python. Stesse funzioni, stesso database, codice nuovo:

- **Scrivi email**: comunicazioni di attivazione, modifica e disdetta dei servizi Opiquad e comunicazioni dedicate (SSL, trasferimento dominio, report MSP…). Ricerca del cliente nel gestionale, anteprima modificabile direttamente nella pagina, allegati condivisi via link Nextcloud.
- **Magazzino**: categorie con attributi, prodotti (inserimento multiplo da colonna Excel), noleggi e vendite, riscatto, rientro, garanzie con scadenze, registro delle modifiche, export Excel.
- **Dashboard**: invii email, servizi più comunicati, giacenze con soglie, ricavi degli ultimi 12 mesi, noleggi e garanzie in scadenza.
- **Strumenti**: Acronis Meter (workload e quote per cliente) e Proxmox FastCheck (VM per nome o tag).
- **Impostazioni**: editor dei servizi email (campi del modulo e testo dal browser, con anteprima), utenti e permessi, destinatari suggeriti, log.

## Tecnologie

| Parte | Scelta |
|---|---|
| Backend | Python 3.13, FastAPI, SQLAlchemy 2, Alembic |
| Frontend | [Tabler](https://github.com/tabler/tabler) 1.8 + Tabler Icons, pagine Jinja2 renderizzate dal server, poco JavaScript senza framework |
| Database | MariaDB 11 (compatibile con il database di MailWriter2) |
| Server | Gunicorn con worker Uvicorn, utente non root, healthcheck su `/healthz` |

Gli asset di Tabler vengono scaricati da npm durante la build dell'immagine: nessun CDN esterno a runtime.

## Avvio con Portainer

1. **Stacks › Add stack**, scegli **Repository** e indica questo repository (branch `main`) con compose path `docker-compose.yml`.
   In alternativa incolla `docker-compose.yml` nel **Web editor**.
2. In **Environment variables** inserisci almeno:

   | Variabile | Cosa mettere |
   |---|---|
   | `SECRET_KEY` | stringa casuale lunga (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
   | `DB_PASSWORD`, `DB_ROOT_PASSWORD` | password del database |
   | `ADMIN_PASSWORD` | password del primo utente `admin` (serve solo se il database è vuoto) |
   | `SMTP_HOST` (+ `SMTP_PORT`, `SMTP_SECURITY`…) | server di posta in uscita |

   Tutte le altre variabili (Nextcloud, SSO, Acronis, Proxmox) sono descritte in [`.env.example`](.env.example). Un'integrazione non configurata resta spenta e la pagina lo dice.
3. **Deploy the stack**. Al primo avvio il container attende MariaDB, applica le migrazioni, crea l'amministratore e carica i servizi email predefiniti. L'app risponde su `http://server:8080` (porta modificabile con `APP_PORT`).

Immagine già pronta: la GitHub Action pubblica `ghcr.io/trokajoel08-sys/mailwriter3` a ogni push. Per usarla al posto della build locale imposta `MAILWRITER_IMAGE` e, in Portainer, disattiva la build (o usa "Pull and redeploy").

Dietro un reverse proxy HTTPS imposta `SESSION_HTTPS_ONLY=true`.

## Migrazione da MailWriter2

Il nuovo schema è un'estensione di quello vecchio: si può puntare MailWriter3 al database esistente.

1. Fai un **backup** del database di MailWriter2 (`mariadb-dump`).
2. Avvia MailWriter3 con `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` del database esistente (togli il servizio `db` dal compose se il database è altrove).
3. All'avvio le migrazioni:
   - lasciano intatte tutte le tabelle e i dati esistenti;
   - aggiungono a `services` i campi per moduli e testi, e vi copiano le righe di `exclusive_services` come comunicazioni dedicate;
   - aggiungono `is_active` e `last_login_at` agli utenti e creano `app_settings`.
4. I servizi esistenti mantengono nome e stato attivo/disattivo; ricevono moduli e testi predefiniti, modificabili da **Impostazioni › Servizi email**.
5. Le password degli utenti (hash PHP `$2y$`) continuano a funzionare e vengono aggiornate al primo accesso.
6. Clienti di default di Acronis e VM di default di Proxmox, prima salvati in `storage/config/*.json`, si importano così:

   ```bash
   docker cp storage/config mailwriter3:/tmp/legacy-config
   ```

   ```bash
   docker exec mailwriter3 /entrypoint.sh import-legacy /tmp/legacy-config
   ```

   Oppure si reinseriscono a mano in **Impostazioni › Default strumenti**.

Non portare nel nuovo deploy `storage/sso_token.json` né le password scritte nel vecchio `docker-compose.yml`: il token SSO di servizio ora si rigenera da solo e viene salvato nel database.

### Differenze rispetto a MailWriter2

- La pagina **Scrivi email richiede l'accesso** e il permesso «Comporre e inviare email ai clienti». La migrazione lo assegna a tutti gli utenti esistenti, insieme ad «Usare Acronis Meter» e «Usare ProxmoxFastCheck»; l'export Excel va a chi gestiva già i prodotti. Da qui in poi si possono togliere utente per utente.
- Gli allegati si caricano su Nextcloud solo **al momento dell'invio**, non a ogni anteprima.
- CC predefinita, BCC e mittente sono variabili d'ambiente (`MAIL_DEFAULT_CC`, `MAIL_BCC`, `MAIL_DEFAULT_SENDER`) invece che fissi nel codice.
- Il certificato SSL della comunicazione «rilascio» è indicato come *disponibile al link* (viene condiviso via Nextcloud, non allegato).
- Corretto: l'oggetto di alcune comunicazioni era «Attivazione Zimbra Mail 3D» per errore; il ruolo degli utenti SSO; lo stato «in scadenza» delle garanzie.

## Sviluppo

```bash
python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"
```

Asset di Tabler in locale (una volta sola):

```bash
mkdir -p /tmp/tabler && npm install --prefix /tmp/tabler @tabler/core@1.8.4 @tabler/icons-webfont@3.59.0 && sh docker/vendor-assets.sh /tmp/tabler/node_modules app/static/vendor
```

Avvio con SQLite:

```bash
DATABASE_URL=sqlite:///dev.db ADMIN_PASSWORD=cambiami-subito alembic upgrade head && DATABASE_URL=sqlite:///dev.db ADMIN_PASSWORD=cambiami-subito python -m app.bootstrap
```

```bash
DATABASE_URL=sqlite:///dev.db SSO_LOGIN_ENABLED=false uvicorn app.main:app --reload
```

Test e lint:

```bash
pytest && ruff check app tests
```

### Struttura

```
app/
  main.py            applicazione, middleware, gestione errori
  config.py          configurazione da variabili d'ambiente
  models.py          tabelle (stessi nomi di MailWriter2)
  routers/           pagine e API: auth, compose, magazzino, dashboard, tools, admin
  domain/            logica del magazzino e statistiche, senza HTTP
  mail/              catalogo servizi, campi dei moduli, composizione email
  integrations/      SSO, gestionale, Nextcloud, SMTP, Acronis, Proxmox
  templates/         pagine Tabler (Jinja2)
  static/            CSS e JavaScript dell'app (Tabler arriva in static/vendor dalla build)
alembic/             migrazioni del database
docker/entrypoint.sh avvio: attesa DB, migrazioni, bootstrap, gunicorn
```

## Demo nel browser

La cartella `demo/` contiene una versione dimostrativa che gira interamente nel browser con
[Pyodide](https://pyodide.org) (Python compilato in WebAssembly): è l'app vera, con un database
SQLite di esempio (`demo/demo.sql`). Le integrazioni (gestionale, Acronis, Proxmox, Nextcloud)
rispondono con dati finti e l'invio delle email è disattivato.

```bash
python demo/build.py --out /percorso/demo \
  --site-packages <venv Python 3.14>/lib/python3.14/site-packages \
  --pyodide <distribuzione completa Pyodide 314.0.8>/pyodide
```

La distribuzione completa è l'archivio `pyodide-314.0.8.tar.bz2` delle release di Pyodide su GitHub:
lo script ne copia solo il motore e le librerie usate dall'app (circa 18 MB), così la demo non scarica
nulla da altri siti. Il venv deve contenere i pacchetti puri che Pyodide non include
(`python-multipart`, `itsdangerous`, `pyotp`, `pydantic-settings`); gli asset Tabler devono essere già
in `app/static/vendor`. La cartella generata si pubblica come sito statico. L'export Excel nella demo
è disattivato.

## Skill per Claude Code

`scripts/install-skills.sh` installa in `.claude/skills/` le skill usate per questo progetto (graphify, taste-skill, impeccable, unslop). claude-mem è un plugin: è registrato in `.claude/settings.json` e sulla propria macchina si attiva con `npx claude-mem install`.
