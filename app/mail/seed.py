"""Servizi e comunicazioni predefiniti, caricati in automatico all'avvio.

Contiene i 18 servizi e le 6 comunicazioni dedicate con i testi di MailWriter2, già
convertiti in definizioni a blocchi. Il seed inserisce solo ciò che manca o che non ha
ancora una definizione: le modifiche fatte dal builder non vengono mai sovrascritte.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.mail.schema import Definition
from app.models import Service

DETAILS = "Di seguito trovi i dettagli relativi all’attivazione del servizio."
GREETING = "Gentile Cliente,\nTi ringraziamo per averci scelto."
DATACENTER = (
    "Maggiori informazioni sul nostro Data Center? Visita il nuovo sito a questo link "
    "https://www.opiquad.it/op-connect/proteggere/data-center/"
)
ASSISTENZA = [
    {"value": "LUN-VEN 8.30-19; SAB 9-12.30", "label": "Standard"},
    {"value": "24X7 (NUMERO REPERIBILITA' 349.4275.617)", "label": "24x7"},
]
BANDA_UNITS = [{"value": "Mb/s"}, {"value": "Gb/s"}]


def field(fid: str, label: str, type: str = "text", width: str = "auto", **extra: Any) -> dict[str, Any]:  # noqa: A002
    return {"id": fid, "label": label, "type": type, "width": width, **extra}


def when(fid: str, op: str = "equals", value: str = "") -> dict[str, str]:
    return {"field": fid, "op": op, "value": value}


def row(fid: str, label: str = "", visibility: str = "always", **extra: Any) -> dict[str, Any]:
    return {"type": "row", "field": fid, "label": label, "visibility": visibility, **extra}


def text(body: str, *conditions: dict[str, str]) -> dict[str, Any]:
    return {"type": "text", "text": body, "when": list(conditions)}


def allegati(**extra: Any) -> dict[str, Any]:
    return field(
        "allegati",
        "Allegati",
        "file",
        "full",
        help="I file vengono caricati su Nextcloud e il cliente riceve un link valido un anno.",
        **extra,
    )


def numero_licenze() -> list[dict[str, Any]]:
    return [field("licenze", "Numero licenze", "number", "quarter", required=True, min=1)]


SERVICES: list[dict[str, Any]] = [
    # ------------------------------------------------------------------ servizi
    {
        "id": "s-1",
        "name": "Zimbra Mail 3D",
        "heading": "POSTA ELETTRONICA ZIMBRA MAIL 3D",
        "intro": "Piattaforma di posta elettronica collaborativa che integra email, calendario e contatti in "
        "un’unica interfaccia sicura e personalizzabile.",
        "fields": [
            field("dominio", "Dominio", width="half", required=True, placeholder="example.com"),
            field("basic_smart", "Caselle Basic Smart", "number", "quarter", default="0", min=0),
            field("smart", "Caselle Smart", "number", "quarter", default="0", min=0),
            field("basic_plus", "Caselle Basic Plus", "number", "quarter", default="0", min=0),
            field("plus", "Caselle Plus", "number", "quarter", default="0", min=0),
            field("gb", "Quota GB", "number", "quarter", required=True, default="10", min=10),
            field("email", "Email amministratore", "email", "third", required=True),
            field("password", "Password amministratore", "password", "third", required=True),
            field(
                "utenti",
                "Caselle utente create",
                "textarea",
                "full",
                placeholder="Una casella per riga, con le relative credenziali",
            ),
        ],
        "blocks": [
            text(DETAILS),
            row("dominio", "Dominio"),
            row("basic_smart", "Numero caselle BASIC SMART", "hide_empty_zero"),
            row("smart", "Numero caselle SMART", "hide_empty_zero"),
            row("basic_plus", "Numero caselle BASIC PLUS", "hide_empty_zero"),
            row("plus", "Numero caselle PLUS", "hide_empty_zero"),
            row("gb", "Numero GB di spazio"),
            row("email", "Casella amministratore"),
            row("password", "Password"),
            row("utenti", "Sono state create le seguenti caselle di posta", "hide_empty", layout="multiline"),
        ],
    },
    {
        "id": "s-2",
        "name": "Microsoft 365",
        "heading": "MICROSOFT 365",
        "intro": "Soluzione Microsoft per produttività e collaborazione aziendale: email, documenti e applicazioni "
        "accessibili da qualsiasi dispositivo.",
        "fields": [
            field("dominio", "Dominio", width="half", required=True, placeholder="example.com"),
            field(
                "licenze",
                "Licenze e quantità",
                "textarea",
                "half",
                required=True,
                placeholder="Una licenza per riga, con la quantità",
            ),
            field(
                "utenti",
                "Utenti Microsoft creati",
                "textarea",
                "half",
                placeholder="Un utente per riga, con le relative credenziali",
            ),
        ],
        "blocks": [
            text(DETAILS),
            row("dominio", "Dominio"),
            row("licenze", "Tipologia di licenze", layout="multiline"),
            row("utenti", "Sono state create le seguenti caselle di posta", "hide_empty", layout="multiline"),
            text(
                "**Vuoi aumentare la sicurezza del tuo account Microsoft 365?**\n"
                "L'autenticazione a più fattori (MFA) aggiunge un ulteriore livello di protezione al tuo account. "
                "Segui la guida per configurarla in pochi minuti: https://www.opiquad.it/microsoft-365-mfa/"
            ),
        ],
    },
    {
        "id": "s-3",
        "name": "Email Security",
        "heading": "EMAIL SECURITY",
        "intro": "Protezione avanzata contro spam, phishing e malware per garantire la sicurezza della tua posta "
        "elettronica.",
        "fields": [
            field("dominio", "Dominio", width="half", required=True, placeholder="example.com"),
            field(
                "server",
                "Server Email Security",
                "select",
                "half",
                required=True,
                default="https://esva01cl03.promo.it",
                options=[
                    {"value": "https://esva01cl01.promo.it", "label": "esva01cl01.promo.it"},
                    {"value": "https://esva01cl02.promo.it", "label": "esva01cl02.promo.it"},
                    {"value": "https://esva01cl03.promo.it", "label": "esva01cl03.promo.it"},
                ],
            ),
        ],
        "blocks": [
            text(DETAILS),
            text(
                "Il nuovo filtro EMAIL SECURITY sarà attivo completamente entro massimo 24 ore dalla ricezione di "
                "questa email."
            ),
            row("dominio", "Dominio"),
            text(
                "-- portale di accesso utente --\npermette di gestire i propri filtri personalizzandoli per account "
                "ed inoltre di recuperare le email filtrate (quelle di spam fino un massimo di 28 giorni, quelle "
                "consegnate nella propria casella per un massimo di 5 giorni)."
            ),
            row("server", "Link di accesso"),
            text(
                "Per accedere al pannello potete usare le password delle caselle email sopra riportate.\n"
                "Ti consigliamo di cambiare le password delle caselle di posta del servizio EMAIL SECURITY ogni "
                "sei mesi."
            ),
        ],
    },
    {
        "id": "s-4",
        "name": "OpiSMTP",
        "heading": "OPISMTP",
        "intro": "Servizio SMTP per l’invio sicuro e affidabile di email aziendali, compatibile con ogni client "
        "di posta.",
        "fields": [
            field("username", "Username SMTP", width="third", required=True),
            field("password", "Password SMTP", "password", "third", required=True),
        ],
        "blocks": [
            text(DETAILS),
            row("username", "Login"),
            row("password", "Password"),
            text(
                "**Nome server:** smtp.mail3d.it\n\n**porta TCP:** 587 (NO SSL)/465 (SSL)\n\n"
                "Garantisce l'invio da qualsiasi connessione: in viaggio, da casa, in ufficio."
            ),
        ],
    },
    {
        "id": "s-5",
        "name": "Hosting",
        "heading": "HOSTING",
        "intro": "Spazio web performante e affidabile per ospitare il tuo sito o la tua applicazione online.",
        "fields": [
            field(
                "hosting",
                "Tipo di WebHosting",
                "select",
                "third",
                required=True,
                options=[{"value": "WebHosting L"}, {"value": "WebHosting XL"}, {"value": "WebHosting XXL"}],
            ),
            field("dominio", "Dominio", width="third", required=True, placeholder="example.com"),
            field("username", "Username FTP/Plesk/DB/nome DB", width="third", required=True),
            field("password", "Password FTP/Plesk/DB", "password", "third", required=True),
            field(
                "server",
                "Server Plesk",
                "select",
                "third",
                required=True,
                default="php8p04.opiquad.it",
                help="Ogni server porta con sé gli IP del sito e del database.",
                options=[
                    {"value": host, "label": label, "attrs": {"ip_www": www, "ip_db": db}}
                    for host, label, www, db in (
                        ("php7p02.promo.it", "php7p02", "212.78.2.71", "172.25.0.14"),
                        ("php7p03.promo.it", "php7p03", "212.78.2.72", "172.25.0.15"),
                        ("php7p04.promo.it", "php7p04", "212.78.2.74", "172.25.0.19"),
                        ("php7p05.opiquad.it", "php7p05", "212.78.14.104", "172.25.0.27"),
                        ("php8p01.opiquad.it", "php8p01", "212.78.2.75", "172.25.0.23"),
                        ("php8p03.opiquad.it", "php8p03", "212.78.14.102", "172.25.0.25"),
                        ("php8p04.opiquad.it", "php8p04", "212.78.14.103", "172.25.0.26"),
                    )
                ],
            ),
        ],
        "blocks": [
            text(DETAILS),
            row("hosting", "Nome servizio"),
            row("dominio", "Dominio"),
            row("username", "Login"),
            row("password", "Password"),
            row("server", "Server FTP"),
            text(
                "**Indirizzo ip per record www:** {{server.ip_www}}\n\n"
                "**Directory per pubblicare file web:** /httpdocs/\n\n"
                "**Pannello plesk per attivare phpMyAdmin:** https://{{server}}:8443/ "
                "(usare stesse credenziali ftp o sql)"
            ),
            row("username", "Nome Database"),
            row("username", "Login Database"),
            row("password", "Password Database"),
            text(
                "**Server Database:** {{server.ip_db}}\n\n**Pannello Plesk:** https://{{server}}:8443/\n\n"
                "**Url statistiche:** https://{{dominio}}/plesk-stat/webstat/\n(utente e password come hosting)\n\n"
                "Puoi approfondire le caratteristiche del servizio di hosting qui: https://www.opiquad.it/hosting/"
            ),
        ],
    },
    {
        "id": "s-6",
        "name": "Hosting Backup",
        "heading": "HOSTING BACKUP",
        "intro": "Servizio di backup automatico dei dati del tuo hosting per garantire sicurezza e ripristino "
        "immediato in caso di necessità.",
        "fields": [field("dominio", "Dominio", width="half", required=True, placeholder="example.com")],
        "blocks": [
            text(DETAILS),
            row("dominio", "Dominio hosting"),
            text(
                "Il servizio HOSTING BACKUP consente di avere a disposizione, in un'area separata dal proprio sito, "
                "il contenuto presente nell'hosting ed il relativo database.\nLe copie di backup vengono generate "
                "automaticamente ed inserite nell'apposita area riservata.\nIl recupero del backup potrà essere "
                "richiesto in qualsiasi momento alla divisione tecnica, scrivendo un'email a "
                "support-csi@opiquad.it.\n\nIl servizio Hosting Backup è conforme al GDPR e garantisce la protezione "
                "dei dati personali attraverso backup giornalieri che prevengono ogni rischio di perdita accidentale "
                "(Approfondimenti: GDPR - art. 5, comma 1, par. f)."
            ),
        ],
    },
    {
        "id": "s-7",
        "name": "Redirect Web",
        "heading": "REDIRECT WEB",
        "intro": "Servizio di redirect per indirizzare automaticamente i visitatori verso il dominio desiderato.",
        "fields": [
            field("sorgente", "URL sorgente", width="half", required=True, placeholder="https://example.com"),
            field("destinazione", "URL destinazione", width="half", required=True, placeholder="https://example.org"),
        ],
        "blocks": [text(DETAILS), row("sorgente", "Url sorgente"), row("destinazione", "Url destinazione")],
    },
    {
        "id": "s-8",
        "name": "OpiBox",
        "heading": "OPIBOX",
        "intro": "Spazio cloud sicuro per archiviare, condividere e sincronizzare file aziendali, sempre accessibile "
        "da qualsiasi dispositivo.",
        "fields": [
            field("indirizzo", "Indirizzo OpiBox", width="third", required=True, default="https://opibox.opiquad.it"),
            field("username", "Username amministratore cliente", width="third", required=True),
            field("password", "Password", "password", "third", required=True),
        ],
        "blocks": [
            text(DETAILS),
            row("indirizzo", "Indirizzo OpiBox"),
            row("username", "Username amministratore"),
            row("password", "Password"),
        ],
    },
    {
        "id": "s-9",
        "name": "Housing",
        "heading": "HOUSING",
        "intro": "Soluzione dedicata per la gestione e la sicurezza dei tuoi server fisici, ospitati in "
        "infrastruttura ad alte prestazioni.",
        "fields": [
            field("u_rack", "Unità rack", "number", "quarter", required=True, default="0", min=0),
            field("potenza", "Potenza assorbita (W)", "number", "quarter", required=True, default="0", min=0, unit="W"),
            field("banda", "Banda", "number", "quarter", required=True, default="0", min=0),
            field("banda_unit", "Unità banda", "select", "quarter", default="Mb/s", options=BANDA_UNITS),
            field("ip", "IP assegnati", width="half", required=True, placeholder="212.78.X.X, 212.78.Y.Y"),
            field("assistenza", "Assistenza", "select", "half", default=ASSISTENZA[0]["value"], options=ASSISTENZA),
        ],
        "blocks": [
            text(DETAILS),
            row("u_rack", "N. unità rack"),
            row("potenza", "Potenza assorbita"),
            row("banda", "Banda assegnata", suffix="{{banda_unit}}"),
            row("ip", "IP assegnati"),
            row("assistenza", "Assistenza promocare"),
            text(DATACENTER),
        ],
    },
    {
        "id": "s-10",
        "name": "Virtual Housing",
        "heading": "VIRTUAL HOUSING",
        "intro": "Soluzione virtuale per ospitare i tuoi sistemi in un ambiente cloud dedicato, scalabile e "
        "costantemente monitorato.",
        "fields": [
            field("cpu", "CPU (core)", "number", "quarter", required=True, default="0", min=0),
            field("ram", "RAM (GB)", "number", "quarter", required=True, default="0", min=0, unit="GB"),
            field("disco", "Spazio disco", "number", "quarter", required=True, default="0", min=0),
            field(
                "disco_unit",
                "Unità disco",
                "select",
                "quarter",
                default="GB",
                options=[{"value": "GB"}, {"value": "TB"}],
            ),
            field("banda", "Banda", "number", "quarter", required=True, default="0", min=0),
            field("banda_unit", "Unità banda", "select", "quarter", default="Mb/s", options=BANDA_UNITS),
            field("ip", "IP assegnati", width="half", required=True, placeholder="212.78.X.X, 212.78.Y.Y"),
            field("username", "Username Sangfor", width="third", required=True),
            field("password", "Password Sangfor", "password", "third", required=True),
            field("assistenza", "Assistenza", "select", "third", default=ASSISTENZA[0]["value"], options=ASSISTENZA),
        ],
        "blocks": [
            text(DETAILS),
            row("cpu", "CPU"),
            row("ram", "RAM"),
            row("disco", "Storage", suffix="{{disco_unit}}"),
            row("banda", "Banda", suffix="{{banda_unit}}"),
            row("ip", "IP assegnati"),
            row("assistenza", "Assistenza promocare"),
            text("**Portale IaaS:** https://cloud.opiquad.it:9443"),
            row("username", "Username"),
            row("password", "Password"),
            text(
                "Per l'attivazione della licenza Windows contattaci tramite i canali di supporto elencati in fondo a "
                "questa email, una volta che la VM sarà online.\nCi collegheremo e installeremo la KEY di "
                "attivazione Windows.\n\nPer configurare e gestire la tua VM, consulta la guida operativa: "
                "https://www.opiquad.it/wp-content/uploads/2026/03/D-SEC-82.-Guida-operativa-Green-Cloud-eng.pdf\n\n"
                + DATACENTER
            ),
        ],
    },
    {
        "id": "s-11",
        "name": "Promopec",
        "heading": "POSTA ELETTRONICA CERTIFICATA",
        "intro": "Servizio di Posta Elettronica Certificata (PEC) per comunicazioni ufficiali con valore legale e "
        "tracciabilità garantita.",
        "fields": [
            field("pec", "Email certificata", "email", "half", required=True, placeholder="pec@promopec.it"),
            field("userid", "User ID", width="quarter", required=True),
            field("email_contatto", "Email di contatto cliente", "email", "half", required=True),
            field("codice_attivazione", "Codice di attivazione", width="quarter", required=True),
            field("nome", "Nome", width="third", required=True),
            field("cognome", "Cognome", width="third", required=True),
            field("codice_fiscale", "Codice fiscale", width="third", required=True),
            field("legale", "Legale rappresentante dell'impresa", width="half"),
        ],
        "blocks": [
            text(DETAILS),
            row("pec", "Email Certificata"),
            row("userid", "Userid"),
            row("email_contatto", "Email contatto cliente"),
            row("codice_attivazione", "Codice attivazione"),
            row("nome", "Nome"),
            row("cognome", "Cognome"),
            row("codice_fiscale", "Codice fiscale"),
            row("legale", "Legale rappresentante dell'impresa", "hide_empty"),
            text(
                "**Webmail e configurazione funzionalità aggiuntive:** http://webmail.promopec.it o "
                "https://legalmail.infocert.it\n\nPer rendere operativa la Posta Elettronica Certificata, è "
                "necessario **seguire le istruzioni che verranno inviate via email da InfoCert** (mittente: "
                "no-reply@infocert.it).\nL’email viene inviata automaticamente e può arrivare entro 24–48 ore "
                "dall’attivazione del servizio.\n\nÈ inoltre possibile attivare la funzionalità di archivio di "
                "sicurezza, che consente di salvare la posta online, accedendo alla sezione “Opzioni” → “Archivio "
                "di Sicurezza” nella webmail.\n\n**Dati per la configurazione del client di posta:**\nLa Posta "
                "Elettronica Certificata può essere configurata su Microsoft Outlook o su altri client di posta con "
                "caratteristiche equivalenti o superiori.\nPer la configurazione, puoi consultare la guida dedicata: "
                "https://www.opiquad.it/area-clienti/promo-pec/\n\n"
                "• **tipo di server**: POP3 / IMAP\n"
                "• **server di posta in arrivo**: mbox.cert.legalmail.it\n"
                "• **server di posta in uscita**: sendm.cert.legalmail.it\n"
                "• **autenticazione**: per l’invio della posta è richiesta l’autenticazione al server di posta in "
                "uscita, abilitando l’apposito parametro\n"
                "• **connessione in ingresso**: il server di posta in arrivo utilizza una connessione protetta "
                "tramite POP3S (porta 995) oppure IMAPS (porta 993)\n"
                "• **connessione in uscita**: per l’invio dei messaggi è necessario utilizzare una connessione "
                "sicura SSL/TLS, tramite SMTP STARTTLS (porta 25) oppure SMTPS (porta 465), in base al client di "
                "posta utilizzato\n\nPer ulteriori informazioni sul servizio PEC e sulle funzionalità disponibili, "
                "puoi consultare la documentazione ufficiale del fornitore InfoCert al seguente link: "
                "https://www.infocert.it/documentazione"
            ),
        ],
    },
    {
        "id": "s-12",
        "name": "Promocare",
        "heading": "ASSISTENZA PROMOCARE",
        "intro": "Servizio di assistenza tecnica dedicato per la gestione e il supporto continuo dei tuoi servizi.",
        "fields": [
            field(
                "assistenza",
                "Tipo di assistenza",
                "select",
                "third",
                required=True,
                default="STANDARD",
                options=[{"value": "STANDARD", "label": "Standard"}, {"value": "24x7", "label": "24x7"}],
            )
        ],
        "blocks": [
            text(DETAILS),
            text(
                "**Tipo di assistenza:** 24x7\n\nIl servizio Promocare offre assistenza 24 ore su 24, 7 giorni su 7."
                "\nNumero di reperibilità: 349 427 5617",
                when("assistenza", "equals", "24x7"),
            ),
            text(
                "**Tipo di assistenza:** Standard\n\nServizio di assistenza disponibile Lunedì–Venerdì 8:30–19:00 | "
                "Sabato 9:00–12:30",
                when("assistenza", "not_equals", "24x7"),
            ),
        ],
    },
    {
        "id": "s-13",
        "name": "Attivazione SSL",
        "heading": "CERTIFICATO SSL",
        "intro": "Certificato di sicurezza SSL per la protezione dei dati e la navigazione sicura sul tuo sito.",
        "fields": [
            field("dominio", "Nome comune del certificato", width="half", required=True, placeholder="www.example.com")
        ],
        "blocks": [text(DETAILS), text("**Risorsa:** https://{{dominio}}/")],
    },
    {
        "id": "s-14",
        "name": "Dominio",
        "heading": "DOMINIO",
        "intro": "Attivazione del dominio **{{dominio}}** e dei servizi DNS ad esso connessi.",
        "fields": [field("dominio", "Dominio", width="half", required=True, placeholder="example.com")],
        "blocks": [
            text(
                "Richiedi l'accesso all'area dedicata https://my.opiquad.it per poter gestire in autonomia i DNS del "
                "tuo dominio."
            )
        ],
    },
    {
        "id": "s-15",
        "name": "DAD – Digital Asset Defender",
        "intro": "Sistema di monitoraggio proattivo per la protezione dei dati e delle informazioni sensibili online.",
        "fields": numero_licenze(),
        "blocks": [text(DETAILS), row("licenze", "Numero di licenze")],
    },
    {
        "id": "s-16",
        "name": "Email Backup",
        "intro": "Archivio sicuro e accessibile per tutte le email aziendali, conforme al GDPR e sempre disponibile "
        "per il recupero.",
        "fields": [
            field("dominio", "Dominio", width="third", required=True, placeholder="example.com"),
            field("amministratore", "Email amministratore", "email", "third", required=True),
            *numero_licenze(),
        ],
        "blocks": [
            text(DETAILS),
            row("dominio", "Dominio"),
            row("amministratore", "Email amministratore"),
            row("licenze", "Numero di licenze"),
        ],
    },
    {
        "id": "s-17",
        "name": "RMM – Remote Monitoring & Management",
        "intro": "Soluzione per il controllo remoto e la manutenzione proattiva dei dispositivi aziendali, con "
        "interventi automatizzati e reportistica avanzata.",
        "fields": numero_licenze(),
        "blocks": [text(DETAILS), row("licenze", "Numero di licenze")],
    },
    {
        "id": "s-18",
        "name": "XDR – Extended Detection & Response",
        "intro": "Piattaforma di sicurezza avanzata che integra analisi comportamentale e risposta automatica alle "
        "minacce informatiche in tempo reale.",
        "fields": numero_licenze(),
        "blocks": [text(DETAILS), row("licenze", "Numero di licenze")],
    },
    # ------------------------------------------------------------------ comunicazioni dedicate
    {
        "id": "e-1",
        "kind": "exclusive",
        "name": "Altro",
        "greeting": GREETING,
        "closing": "Nel caso avessi bisogno di ricontattarci, di seguito trovi i nostri canali di supporto:",
        "commerciale_cc": False,
        "subject": "{{oggetto}}",
        "fields": [
            field("oggetto", "Oggetto dell'email", width="half", required=True),
            field(
                "corpo",
                "Testo dell'email",
                "textarea",
                "full",
                required=True,
                placeholder="Come da telefonata intercorsa",
            ),
            allegati(),
        ],
        "blocks": [row("corpo", "", show_label=False)],
    },
    {
        "id": "e-2",
        "kind": "exclusive",
        "name": "Operazione su dominio",
        "greeting": GREETING,
        "subject": "Conferma conclusione trasferimento - {{dominio}}",
        "subject_rules": [
            {"when": [when("fase", "equals", "avvio")], "text": "Conferma avvio trasferimento - {{dominio}}"}
        ],
        "fields": [
            field(
                "fase",
                "Fase del trasferimento",
                "select",
                "half",
                required=True,
                options=[
                    {"value": "avvio", "label": "Avvio trasferimento"},
                    {"value": "conclusione", "label": "Conclusione trasferimento"},
                ],
            ),
            field("dominio", "Dominio", width="half", required=True, placeholder="example.com"),
        ],
        "blocks": [
            text(
                "Iniziamo oggi la procedura di cambio maintainer del dominio **{{dominio}}**.\nSarà contattato dalla "
                "nostra divisione domini nel caso necessitassero ulteriori informazioni.",
                when("fase", "equals", "avvio"),
            ),
            text(
                "Entro 2 giorni il dominio sarà attivo a tutti gli effetti presso Opiquad SPA. Le sarà inviata "
                "conferma via email.",
                when("fase", "equals", "avvio"),
                when("dominio", "ends_with", ".it"),
            ),
            text(
                "Entro 7 giorni il dominio sarà attivo a tutti gli effetti presso Opiquad SPA. Le sarà inviata "
                "conferma via email.",
                when("fase", "equals", "avvio"),
                when("dominio", "not_ends_with", ".it"),
            ),
            text(
                "con la presente Ti confermiamo che il trasferimento del dominio in oggetto è avvenuto con successo. "
                "Consegue l’attivazione dei servizi DNS ad esso connessi.\n\nPer la gestione dei DNS e il codice "
                "auth-info accedere a https://my.opiquad.it oppure inviare email a support-csi@opiquad.it.",
                when("fase", "equals", "conclusione"),
            ),
        ],
    },
    {
        "id": "e-3",
        "kind": "exclusive",
        "name": "Operazione su SSL",
        "heading": "CERTIFICATO SSL",
        "greeting": GREETING,
        "subject": "Rinnovo certificato SSL - {{dominio}}",
        "subject_rules": [
            {"when": [when("operazione", "equals", "rilascio")], "text": "Rilascio certificato SSL - {{dominio}}"}
        ],
        "fields": [
            field(
                "operazione",
                "Operazione",
                "select",
                "half",
                required=True,
                options=[{"value": "rilascio", "label": "Rilascio SSL"}, {"value": "rinnovo", "label": "Rinnovo SSL"}],
            ),
            field("dominio", "Dominio", width="half", required=True, placeholder="www.example.com"),
            field(
                "data", "Scadenza SSL", "date", "third", required=True, show_if=when("operazione", "equals", "rinnovo")
            ),
            field(
                "dcv",
                "DCV fornito dal provider SSL",
                "textarea",
                "full",
                required=True,
                placeholder="CNAME / CONTACT EMAIL / FILE PATH",
                show_if=when("operazione", "equals", "rinnovo"),
            ),
            allegati(show_if=when("operazione", "equals", "rilascio")),
        ],
        "blocks": [
            text(
                "Il certificato SSL relativo a https://{{dominio}}/ è stato rilasciato ed è disponibile al link "
                "riportato in questa email.\n\n**NB: Il certificato SSL è un dato sensibile, assicurati di "
                "condividerlo solamente con le persone che devono operare con esso.**",
                when("operazione", "equals", "rilascio"),
            ),
            text(
                "In previsione della scadenza del certificato SSL per il dominio {{dominio}}, vi chiediamo di "
                "inserire il seguente record all’interno della corrispondente zona DNS, in questo modo sarà "
                "possibile rilasciare il nuovo certificato.\nSe dovesse ignorare questo passaggio, dal giorno "
                "{{data}} il sito risulterà non sicuro.",
                when("operazione", "equals", "rinnovo"),
            ),
            row("dcv", "", "hide_empty", show_label=False),
        ],
    },
    {
        "id": "e-4",
        "kind": "exclusive",
        "name": "Invio nuova password",
        "heading": "NUOVA PASSWORD",
        "greeting": GREETING,
        "commerciale_cc": False,
        "subject": "Comunicazione nuova password",
        "fields": [field("password", "Nuova password", "password", "half", required=True)],
        "blocks": [
            text(
                "Come richiesto, di seguito è riportata la nuova password del servizio da te indicato. Per motivi di "
                "sicurezza ti consigliamo di salvare la password ed eliminare questa email."
            ),
            row("password", "Password"),
        ],
    },
    {
        "id": "e-5",
        "kind": "exclusive",
        "name": "Invio report MSP",
        "greeting": GREETING,
        "commerciale_cc": False,
        "subject": "{{oggetto}}",
        "fields": [
            field(
                "oggetto",
                "Oggetto dell'email",
                width="half",
                required=True,
                default="Report MSP {{sys.mese_precedente}} {{sys.anno_mese_precedente}} - analisi e aggiornamenti",
            ),
            allegati(),
        ],
        "blocks": [
            text(
                "È disponibile il Report MSP di {{sys.mese_precedente}} {{sys.anno_mese_precedente}}, che include "
                "l’analisi dettagliata sullo stato dei dispositivi monitorati, eventuali minacce rilevate e gli "
                "interventi eseguiti nel mese.\n\nIl nostro team effettua un monitoraggio continuo per garantire la "
                "sicurezza e la continuità operativa dei tuoi sistemi."
            )
        ],
    },
    {
        "id": "e-6",
        "kind": "exclusive",
        "name": "Opicare patching",
        "heading": "OPICARE PATCHING",
        "greeting": GREETING,
        "commerciale_cc": False,
        "subject": "Comunicazione intervento patching VM",
        "fields": [
            field(
                "assistenza",
                "Tipo di assistenza",
                "select",
                "third",
                required=True,
                default="standard",
                options=[{"value": "standard", "label": "Standard"}, {"value": "h24", "label": "H24"}],
            ),
            field("data", "Data dell'intervento", "date", "third", required=True),
            field(
                "vm",
                "Macchine virtuali da aggiornare",
                "textarea",
                "full",
                required=True,
                placeholder="Una VM per riga",
            ),
        ],
        "blocks": [
            text(
                "Servizio di aggiornamento trimestrale delle macchine virtuali (VM) volto a garantire sicurezza e "
                "stabilità dell’infrastruttura.\n\nL’aggiornamento è previsto in data {{data}}.\nPer procedere, è "
                "richiesta conferma scritta rispondendo direttamente a questa email."
            ),
            text(
                "L’intervento potrà essere eseguito, a vostra scelta, nella fascia oraria 07:30–22:30, dal lunedì "
                "alla domenica. Si segnala che durante l’attività è previsto lo spegnimento del server.",
                when("assistenza", "equals", "h24"),
            ),
            text(
                "L’intervento potrà essere eseguito a vostra scelta nelle seguenti fasce orarie: lunedì–venerdì "
                "08:30–19:00 oppure sabato 09:00–12:30. Si segnala che durante l’attività è previsto lo spegnimento "
                "del server.",
                when("assistenza", "not_equals", "h24"),
            ),
            text(
                "Il servizio prevede esclusivamente l’esecuzione degli aggiornamenti e l’eventuale riavvio delle "
                "macchine. Le verifiche applicative e funzionali successive all’intervento rimangono a vostro carico."
            ),
            row("vm", "Di seguito le macchine che saranno soggette all’aggiornamento", layout="multiline"),
        ],
    },
]


def builtin_definition(spec: dict[str, Any]) -> dict[str, Any]:
    """Definizione validata di un servizio predefinito, con ID dei blocchi stabili."""
    data = {k: v for k, v in spec.items() if k not in ("id", "name", "kind")}
    data["blocks"] = [{"id": f"b{i}", **block} for i, block in enumerate(spec.get("blocks", []), 1)]
    return Definition.model_validate(data).model_dump()


def empty_definition(name: str) -> dict[str, Any]:
    return Definition(heading=name.upper()).model_dump()


async def seed_services(db: AsyncSession) -> int:
    """Crea i predefiniti mancanti e completa quelli senza definizione. Restituisce quanti ne ha toccati."""
    existing = {s.id: s for s in (await db.scalars(select(Service))).all()}
    changed = 0
    for order, spec in enumerate(SERVICES):
        service = existing.get(spec["id"])
        kind = spec.get("kind", "standard")
        if service is None:
            sort_order = order + (100 if kind == "exclusive" else 0)
            service = Service(id=spec["id"], name=spec["name"], kind=kind, sort_order=sort_order, disabled=False)
            db.add(service)
        elif service.definition:
            continue
        service.kind = kind
        service.builtin = True
        service.definition = builtin_definition(spec)
        service.version = (service.version or 0) + 1
        changed += 1
    for service in existing.values():
        if not service.definition and service.id not in {s["id"] for s in SERVICES}:
            service.definition = empty_definition(service.name)
            service.version = (service.version or 0) + 1
            changed += 1
    if changed:
        await db.commit()
    return changed
